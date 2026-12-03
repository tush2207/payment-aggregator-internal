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


def _acquire_employee_session(session_factory):
    """Attempt to open an employee directory session and verify connectivity before yielding."""
    db = None
    try:
        db = session_factory()
        db.execute(text("SELECT 1"))
        return db
    except Exception:
        _record_db_failure()
        if db is not None:
            try:
                db.close()
            except Exception:
                pass
        return None


def get_employee_db():
    """
    Yields a database session configured for Employee Directory queries.
    Priority:
      1. MySQL (if MYSQL_CONNECTION_STRING is provided and active)
      2. MSSQL (if MSSQL_CONNECTION_STRING is provided and active)
      3. Primary DB (Oracle or local SQLite where employees table resides)

    Connection fallback completes before the single `yield db` so downstream
    HTTPException/application errors never hit a second yield or trip the DB breaker.
    """
    now = time.time()
    skip_mysql = _DB_BREAKER["tripped"] and (now - _DB_BREAKER["last_failed"] < _DB_BREAKER["cooldown_seconds"])

    db = None
    # 1. Try MySQL session if active and not in cooldown
    if MySQLSessionLocal is not None and not skip_mysql:
        db = _acquire_employee_session(MySQLSessionLocal)

    # 2. Try MSSQL session if configured
    if db is None and MSSQLSessionLocal is not None and not getattr(config, "DEV_MODE", False):
        db = _acquire_employee_session(MSSQLSessionLocal)

    # 3. Fallback to Primary DB session (SQLite paws.db in DEV / Oracle in PROD)
    if db is None and SessionLocal is not None:
        db = SessionLocal()

    try:
        yield db
    finally:
        if db is not None:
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


def _resolve_effective_role(user: Any, override_role: Optional[str] = None) -> str:
    """Resolve canonical portal role matching auth_service and users routes."""
    if override_role:
        normalized = str(override_role).upper().strip()
        if normalized:
            return "CO" if normalized == "DO" else normalized

    raw_role = str(
        getattr(user, "LocationType", "")
        or getattr(user, "location_type", "")
        or getattr(user, "role", "")
        or ""
    ).upper().strip()
    dept_cd = str(getattr(user, "deptCd", "") or getattr(user, "dept_cd", "") or "").strip()
    co_dept = str(getattr(config, "CENTRAL_OFFICE_DEPARTMENT_CODE", "CO08646")).strip()

    if co_dept and dept_cd == co_dept:
        return "CO"
    if raw_role == "DO":
        return "CO"
    return raw_role or "CO"


def _build_user_principal(user: Any, override_role: Optional[str] = None):
    """Build a session-independent user snapshot for caching and route dependencies."""
    from types import SimpleNamespace

    emp_id = getattr(user, "EmployeeId", None)
    if emp_id is None:
        emp_id = getattr(user, "id", None)
    if emp_id is None:
        emp_id = getattr(user, "username", "")
    emp_id_str = str(emp_id).strip()

    resolved_role = _resolve_effective_role(user, override_role=override_role)
    is_admin = (
        getattr(user, "isAdmin", False) is True
        or emp_id_str in config.ADMIN_USERS
        or resolved_role in ("ADMIN", "CO")
    )

    branch_id = getattr(user, "Locationid", None) or getattr(user, "branch_id", None)
    region_id = getattr(user, "RegionId", None) or getattr(user, "region_id", None)
    zone_id = getattr(user, "ZoneId", None) or getattr(user, "zone_id", None)
    dept_cd = getattr(user, "deptCd", None) or getattr(user, "dept_cd", None) or ""
    email = getattr(user, "email_addr", None) or getattr(user, "email", None) or ""

    return SimpleNamespace(
        id=emp_id,
        EmployeeId=emp_id,
        username=emp_id_str,
        Name=getattr(user, "Name", None) or getattr(user, "name", None) or f"Officer ({emp_id_str})",
        LocationType=resolved_role,
        location_type=resolved_role,
        role=resolved_role,
        Locationid=branch_id,
        branchId=branch_id,
        Branch_Name=getattr(user, "Branch_Name", None) or getattr(user, "branch_name", None),
        RegionId=region_id,
        regionId=region_id,
        Region_Name=getattr(user, "Region_Name", None) or getattr(user, "region_name", None),
        ZoneId=zone_id,
        zoneId=zone_id,
        Zone_Name=getattr(user, "Zone_Name", None) or getattr(user, "zone_name", None),
        deptCd=dept_cd,
        dept_cd=dept_cd,
        email_addr=email,
        email=email,
        phone=getattr(user, "phone", None) or "",
        Designation=getattr(user, "Designation", None) or getattr(user, "designation", None) or "",
        GRADE=getattr(user, "GRADE", None) or getattr(user, "grade", None) or "",
        Active=getattr(user, "Active", None) or getattr(user, "is_active", None) or "Y",
        isAdmin=is_admin,
    )


async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_employee_db)):
    from types import SimpleNamespace
    from app.core.uat_config import get_uat_user, is_uat_enabled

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
        token_role = str(payload.get("role") or "").upper().strip() or None
    except JWTError:
        raise credentials_exception

    uat_mode = is_uat_enabled()
    override_role = token_role if uat_mode and token_role else None

    now = time.time()
    cache_key = f"{token_data.username}:{override_role or 'DB'}"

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
        except Exception:
            _record_db_failure()
            user = None

    # If still not found, check primary DB session
    if user is None and SessionLocal is not None:
        try:
            primary_db = SessionLocal()
            try:
                repo = EmployeeRepository(primary_db)
                user = repo.get_by_id(token_data.username)
            finally:
                primary_db.close()
        except Exception:
            pass

    # In UAT/DEV mode, fall back to configured uat_users.json profile if absent in read-only directory DB
    if user is None and uat_mode:
        uat_entry = get_uat_user(identifier=token_data.username, role=override_role)
        if uat_entry:
            user = SimpleNamespace(
                id=uat_entry.get("pfId", token_data.username),
                EmployeeId=uat_entry.get("pfId", token_data.username),
                Name=uat_entry.get("name") or uat_entry.get("title") or f"Officer ({token_data.username})",
                LocationType=override_role or str(uat_entry.get("role", "CO")).upper(),
                Locationid=uat_entry.get("branch_id") or 0,
                Branch_Name=uat_entry.get("branch_name") or "",
                RegionId=uat_entry.get("region_id") or 0,
                Region_Name=uat_entry.get("region_name") or "",
                ZoneId=uat_entry.get("zone_id") or 0,
                Zone_Name=uat_entry.get("zone_name") or "",
                deptCd=uat_entry.get("dept_cd") or "",
                email_addr=uat_entry.get("email") or "",
                phone=uat_entry.get("phone") or "",
                Designation=uat_entry.get("designation") or "",
                GRADE=uat_entry.get("grade") or "",
                Active="Y",
            )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Employee ID '{token_data.username}' not found in employee directory.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    principal = _build_user_principal(user, override_role=override_role)

    # Cache detached user principal
    _USER_CACHE[cache_key] = {
        "user": principal,
        "timestamp": now,
    }

    return principal


READ_ONLY_USERS = set(getattr(config, "READ_ONLY_USERS", []))


def is_admin_user(user: Any) -> bool:
    """Checks if a user is in the configured ADMIN_USERS list or has CO/ADMIN role."""
    if not user:
        return False
    user_id = str(getattr(user, "EmployeeId", "") or getattr(user, "id", "") or getattr(user, "username", "")).strip()

    if getattr(user, "isAdmin", False) is True:
        return True
    if user_id in config.ADMIN_USERS:
        return True
    if _resolve_effective_role(user) in ("ADMIN", "CO"):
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
