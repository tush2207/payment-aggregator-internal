import logging
from typing import Optional, Union
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.model.models import EmployeeInDB, VEmployeeAllDetailsInDB

logger = logging.getLogger(__name__)


class EmployeeRepository:
    def __init__(self, db: Optional[Session]):
        self.db = db

    def get_by_id(self, employee_id: str) -> Optional[Union[EmployeeInDB, VEmployeeAllDetailsInDB]]:
        if self.db is None:
            return None
        try:
            clean_id = str(employee_id).strip()
            emp_id_int = int(clean_id) if clean_id.isdigit() else None

            # 1. Query standard employees table (MySQL / Primary DB)
            try:
                query = self.db.query(EmployeeInDB)
                if emp_id_int is not None:
                    employee = query.filter(
                        or_(
                            EmployeeInDB.id == emp_id_int,
                            EmployeeInDB.email == clean_id
                        )
                    ).first()
                else:
                    employee = query.filter(EmployeeInDB.email == clean_id).first()
                if employee:
                    return employee
            except Exception as e_mysql:
                logger.debug(f"EmployeeInDB query note: {e_mysql}")

            # 2. Query legacy VEmployeeAllDetails view (if connected to MSSQL)
            if emp_id_int is not None:
                try:
                    employee = (
                        self.db.query(VEmployeeAllDetailsInDB)
                        .filter(VEmployeeAllDetailsInDB.EmployeeId == emp_id_int)
                        .first()
                    )
                    if employee:
                        return employee
                except Exception as e_mssql:
                    logger.debug(f"VEmployeeAllDetailsInDB query note: {e_mssql}")

            return None
        except Exception as e:
            logger.warning(f"Error querying employee details for {employee_id}: {e}")
            return None
