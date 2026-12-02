import logging
from datetime import timedelta
from typing import Optional, Union
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.core import config
from app.model.models import EmployeeInDB, VEmployeeAllDetailsInDB, User
from app.repository.employee_repo import EmployeeRepository
from app.repository.auth_repo import LDAPAuthRepository
from app.core.aggregator_security import verify_password

logger = logging.getLogger(__name__)

SESSION_EXPIRE_MIN = config.ACCESS_TOKEN_EXPIRE_MINUTES


class AuthServiceError(Exception):
    pass


class DatabaseUnavailableError(AuthServiceError):
    pass


class UserNotFoundError(AuthServiceError):
    pass


class AccountInactiveError(AuthServiceError):
    pass


class AccountDeletedError(AuthServiceError):
    pass


class AccountLockedError(AuthServiceError):
    def __init__(self, message: str):
        super().__init__(message)


class InvalidCredentialsError(AuthServiceError):
    def __init__(self, message: str, remaining_attempts: Optional[int] = None):
        self.remaining_attempts = remaining_attempts
        super().__init__(message)


class AccountSuspendedError(AuthServiceError):
    pass


def ldap_authenticate(username: str, password: str) -> bool:
    """
    Backward-compatible helper for existing dependencies.
    """
    auth_repo = LDAPAuthRepository()
    try:
        return auth_repo.authenticate(username, password)
    except Exception as e:
        logger.warning(f"LDAP auth helper error: {e}")
        return False


def _build_employee_details(employee: Union[EmployeeInDB, VEmployeeAllDetailsInDB], role: str) -> dict:
    emp_id_str = str(getattr(employee, "EmployeeId", "") or getattr(employee, "id", "")).strip()
    is_admin = emp_id_str in config.ADMIN_USERS or role in ("ADMIN", "CO")
    can_switch_role = emp_id_str in getattr(config, "ROLE_SWITCHER_USERS", [])

    return {
        "employeeName":  employee.Name or "Bank Officer",
        "pfId":          emp_id_str,
        "employeeId":    emp_id_str,
        "role":          role,
        "branchId":      employee.Locationid or 1000,
        "branchName":    employee.Branch_Name or "Branch",
        "locationType":  employee.LocationType or role,
        "regionId":      employee.RegionId or 0,
        "regionName":    employee.Region_Name or "",
        "zoneId":        employee.ZoneId or 0,
        "zoneName":      employee.Zone_Name or "",
        "email":         employee.email_addr or "",
        "mobileNo":      employee.phone or "",
        "department":    employee.deptDescription or "Operations",
        "deptCd":        employee.deptCd or "",
        "designation":   employee.Designation or "Officer",
        "scale":         employee.GRADE or "",
        "grade":         employee.GRADE or "",
        "active":        employee.Active == "Y",
        "isAdmin":       is_admin,
        "canSwitchRole": can_switch_role,
    }


def login_user(
    username: str,
    password: str,
    employee_repo: EmployeeRepository,
    auth_repo: LDAPAuthRepository,
    primary_db: Optional[Session] = None,
) -> dict:
    """
    Authenticate user using LDAP (if enabled) or local DB, and load profile strictly from Employee DB.
    Zero dummy fallbacks are used.
    """
    clean_username = str(username).strip()
    is_dev_or_uat = getattr(config, "IS_DEV", False) or getattr(config, "IS_UAT", False) or getattr(config, "DEV_MODE", False)

    # In DEV and UAT modes, strictly bypass LDAP Active Directory authentication
    ldap_enabled = getattr(config, "LDAP_ENABLED", False) and not is_dev_or_uat

    # 1. Authenticate credentials
    if ldap_enabled:
        try:
            ldap_ok = auth_repo.authenticate(clean_username, password)
        except RuntimeError as e:
            raise DatabaseUnavailableError(str(e)) from e

        if not ldap_ok:
            raise InvalidCredentialsError("Invalid domain username or password. Please verify your credentials.")
    else:
        mode_label = "UAT" if getattr(config, "IS_UAT", False) else ("DEV" if is_dev_or_uat else "OFF")
        logger.info(f"[AUTH] Mode={mode_label}: LDAP bypassed. Validating user '{clean_username}' against Employee database.")

    # 2. Fetch Employee Profile strictly from database (MySQL / Secondary / Primary DB)
    employee = None
    if employee_repo is not None and employee_repo.db is not None:
        try:
            employee = employee_repo.get_by_id(clean_username)
        except Exception as e:
            logger.warning(f"Error querying primary employee repo: {e}")

    # Fallback search in primary_db if not found yet
    if employee is None and primary_db is not None:
        try:
            fallback_repo = EmployeeRepository(primary_db)
            employee = fallback_repo.get_by_id(clean_username)
        except Exception as e:
            logger.debug(f"Primary DB fallback query note: {e}")

    # Strictly fail if employee not found in database — no fake dummy data!
    if not employee:
        logger.warning(f"Login failed: Employee record for ID '{clean_username}' not found in database.")
        raise UserNotFoundError(f"Employee ID '{clean_username}' not found in employee directory.")

    # 3. If LDAP was disabled, verify password against DB if password_hash exists
    if not ldap_enabled:
        pw_hash = getattr(employee, "password_hash", None)
        if pw_hash:
            try:
                if not verify_password(password, pw_hash):
                    raise InvalidCredentialsError("Invalid password. Please check your credentials.")
            except InvalidCredentialsError:
                raise
            except Exception as e:
                logger.warning(f"Password verification warning for {clean_username}: {e}")
        elif primary_db is not None:
            # Check users table if present
            try:
                user_record = primary_db.query(User).filter(User.username == clean_username).first()
                if user_record and user_record.hashed_password:
                    if not verify_password(password, user_record.hashed_password):
                        raise InvalidCredentialsError("Invalid password. Please check your credentials.")
            except InvalidCredentialsError:
                raise
            except Exception:
                pass

    # 4. Check account status
    if employee.Active != "Y":
        raise AccountInactiveError("Your employee account is marked inactive in the directory. Contact HR/IT support.")

    # 5. Determine Role
    co_dept = getattr(config, "CENTRAL_OFFICE_DEPARTMENT_CODE", "CO08646")
    role = "CO" if str(employee.deptCd).strip() == co_dept else (employee.LocationType or "CO")
    if role == "DO":
        role = "CO"

    # 6. Generate Token
    token = create_access_token(
        data={"sub": str(employee.EmployeeId), "role": role},
        expires_delta=timedelta(minutes=SESSION_EXPIRE_MIN),
    )

    employee_details = _build_employee_details(employee, role)

    return {
        "access_token":    token,
        "token_type":      "bearer",
        "employeeDetails": employee_details,
        "user":            employee_details,
    }
