import time
from typing import Any, Dict, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasicCredentials
from sqlalchemy.orm import Session
from sqlalchemy import text
from jose import JWTError, jwt
from app.database.engine import SessionLocal, MySQLSessionLocal, MSSQLSessionLocal
from app.model.models import EmployeeInDB, VEmployeeAllDetailsInDB
from app.repository.employee_repo import EmployeeRepository
from app.schemas.schemas import TokenData
from app.core.security import oauth2_scheme, ALGORITHM, public_key, security
from app.core import config
from app.services.auth_service import ldap_authenticate

# ── High-Performance In-Memory User Profile Cache & Circuit Breaker ──────────
_USER_CACHE: Dict[str, Dict[str, Any]] = {}
_CACHE_TTL_SECONDS = 300  # Cache user details for 5 minutes

_DB_BREAKER = {
    "tripped": False,
    "last_failed": 0.0,
    "cooldown_seconds": 60.0,
}

def _record_db_failure():
    _DB_BREAKER["tripped"] = True
    _DB_BREAKER["last_failed"] = time.time()


def get_employee_db():
    """
    Yields a database session configured for Employee Directory queries.
    Priority:
      1. MySQL (if MYSQL_CONNECTION_STRING is provided and active)
      2. MSSQL (if MSSQL_CONNECTION_STRING is provided and active)
      3. Primary DB (Oracle or local SQLite where employees table resides)
    """
    now = time.time()
    skip_mysql = _DB_BREAKER["tripped"] and (now - _DB_BREAKER["last_failed"] < _DB_BREAKER["cooldown_seconds"])

    # 1. Try MySQL session if active and not in cooldown
    if MySQLSessionLocal is not None and not skip_mysql:
        db = None
        try:
            db = MySQLSessionLocal()
            db.execute(text("SELECT 1"))
            yield db
            return
        except Exception as e:
            _record_db_failure()
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass

    # 2. Try MSSQL session if configured
    if MSSQLSessionLocal is not None and not getattr(config, "DEV_MODE", False):
        db = None
        try:
            db = MSSQLSessionLocal()
            db.execute(text("SELECT 1"))
            yield db
            return
        except Exception as e:
            _record_db_failure()
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass

    # 3. Fallback to Primary DB session (SQLite paws.db in DEV / Oracle in PROD)
    db = SessionLocal()
    try:
        yield db
    finally:
        try:
            db.close()
        except Exception:
            pass


# Backward compatibility alias
get_mssql_db = get_employee_db


def get_db():
    """
    Yields a primary SQLAlchemy session (Oracle or SQLite in DEV).
    Automatically dispatches a throttled DB_DOWN incident alert if the engine is uninitialized
    or an active request fails due to a database connectivity loss.
    """
    if SessionLocal is None:
        from app.services.alert_service import notify_db_down
        notify_db_down(
            component="Primary Database",
            error="SessionLocal is not initialized (primary database engine unavailable).",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "statusCode": 503,
                "status": "error",
                "error_code": "DATABASE_UNAVAILABLE",
                "message": "Primary database connection is currently unavailable.",
                "data": None,
            },
        )

    db = SessionLocal()
    try:
        yield db
    except Exception as exc:
        from app.services.alert_service import is_database_exception, notify_db_down
        if is_database_exception(exc):
            notify_db_down(
                component="Primary Database",
                error=exc,
            )
        raise
    finally:
        try:
            db.close()
        except Exception:
            pass


def authenticate_user(credentials: HTTPBasicCredentials = Depends(security)):
    if not ldap_authenticate(credentials.username, credentials.password):
        raise HTTPException(status_code=401, detail="Invalid LDAP credentials")
    return credentials.username


async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_employee_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, public_key, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception

    now = time.time()
    cache_key = str(token_data.username)

    # 1. Check in-memory cache for instant resolution
    if cache_key in _USER_CACHE:
        entry = _USER_CACHE[cache_key]
        if now - entry["timestamp"] < _CACHE_TTL_SECONDS:
            return entry["user"]

    # 2. Query employee from database
    user = None
    if db is not None:
        try:
            repo = EmployeeRepository(db)
            user = repo.get_by_id(token_data.username)
        except Exception as err:
            _record_db_failure()
            user = None

    # If still not found, check primary DB session
    if user is None:
        try:
            primary_db = SessionLocal()
            try:
                repo = EmployeeRepository(primary_db)
                user = repo.get_by_id(token_data.username)
            finally:
                primary_db.close()
        except Exception:
            pass

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Employee ID '{token_data.username}' not found in employee directory.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Cache resolved user profile
    _USER_CACHE[cache_key] = {
        "user": user,
        "timestamp": now,
    }

    return user


READ_ONLY_USERS = set(getattr(config, "READ_ONLY_USERS", []))


def is_admin_user(user: Any) -> bool:
    """Checks if a user is in the configured ADMIN_USERS list or has CO/ADMIN role."""
    if not user:
        return False
    user_id = str(getattr(user, "EmployeeId", "") or getattr(user, "id", "") or getattr(user, "username", "")).strip()
    role = str(getattr(user, "LocationType", "") or getattr(user, "location_type", "") or getattr(user, "role", "")).upper().strip()

    if getattr(user, "isAdmin", False) is True:
        return True
    if user_id in config.ADMIN_USERS:
        return True
    if role in ("ADMIN", "CO"):
        return True
    return False


def verify_write_permission(current_user: Any = Depends(get_current_user)):
    user_id = str(getattr(current_user, "EmployeeId", "") or getattr(current_user, "id", "") or getattr(current_user, "username", "")).strip()
    if user_id in READ_ONLY_USERS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User {user_id} has STRICT VIEW-ONLY access. Creation, modification, approval, or deletion of data is strictly not permitted."
        )
    return current_user


def verify_admin_permission(current_user: Any = Depends(verify_write_permission)):
    """Ensures only configured Admin users or Central Office administrators can perform administrative mutations."""
    if not is_admin_user(current_user):
        user_id = str(getattr(current_user, "EmployeeId", "") or getattr(current_user, "id", "") or getattr(current_user, "username", "Unknown"))
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. User {user_id} does not have administrator privileges."
        )
    return current_user
