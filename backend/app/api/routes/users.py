from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core import config
from app.core.security import get_password_hash
from app.model.models import User
from app.schemas.schemas import UserCreate, UserResponse
from app.repository.employee_repo import EmployeeRepository
from app.api.deps.dependencies import get_db, get_employee_db, get_current_user

router = APIRouter()


@router.post("/users/", response_model=UserResponse)
def create_user(user: UserCreate, db: Session = Depends(get_db), current_user: Any = Depends(get_current_user)):
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = get_password_hash(user.password)
    db_user = User(username=user.username, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.get("/api/get-user-details/{pfId}")
def read_employees(
    pfId: str,
    db: Session = Depends(get_employee_db),
    primary_db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user),
):
    clean_pf_id = str(pfId).strip()
    repo = EmployeeRepository(db) if db else EmployeeRepository(primary_db)
    employee = repo.get_by_id(clean_pf_id)
    if not employee and primary_db:
        employee = EmployeeRepository(primary_db).get_by_id(clean_pf_id)

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee ID '{clean_pf_id}' not found in employee directory."
        )

    if employee.Active != 'Y':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Employee ID '{clean_pf_id}' is marked inactive in the system."
        )

    co_dept = getattr(config, "CENTRAL_OFFICE_DEPARTMENT_CODE", "CO08646")
    if str(employee.deptCd).strip() == co_dept:
        role = 'CO'
    else:
        role = employee.LocationType or 'CO'

    if role == 'DO':
        role = 'CO'

    emp_id_str = str(employee.EmployeeId).strip()
    is_admin = emp_id_str in config.ADMIN_USERS or role in ("ADMIN", "CO")
    can_switch_role = emp_id_str in getattr(config, "ROLE_SWITCHER_USERS", [])

    response_dict = {
        "employeeName": employee.Name,
        "pfId": employee.EmployeeId,
        "employeeId": employee.EmployeeId,
        "role": role,
        "branchId": employee.Locationid,
        "branchName": employee.Branch_Name,
        "regionId": employee.RegionId,
        "regionName": employee.Region_Name,
        "zoneId": employee.ZoneId,
        "zoneName": employee.Zone_Name,
        "email": employee.email_addr,
        "mobileNo": employee.phone,
        "department": employee.deptDescription,
        "scale": employee.GRADE,
        "grade": employee.GRADE,
        "designation": employee.Designation,
        "deptCd": employee.deptCd,
        "isAdmin": is_admin,
        "canSwitchRole": can_switch_role,
        "adminUsers": config.ADMIN_USERS,
        "roleSwitcherUsers": getattr(config, "ROLE_SWITCHER_USERS", []),
    }
    return response_dict
