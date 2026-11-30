import logging
from datetime import datetime, timezone, timedelta
from app.core.aggregator_security import hash_password

logger = logging.getLogger(__name__)

def seed_default_data(db):
    """
    Seeds initial reference data for development & testing
    if database tables are currently empty.
    """
    try:
        from app.model.models import (
            User,
            ManageAggregatorInDB,
            ApplicationsInDB,
            PaymentAggregatorInDB,
            ProjectionDetailsInDB,
            EmployeeInDB
        )
        # 0. Seed Authentic Central Bank of India Staff Profiles
        try:
            if db.query(EmployeeInDB).count() == 0:
                staff_members = [
                    EmployeeInDB(
                        id=145538,
                        name="Central Office Administrator",
                        email="admin.co@cbi.co.in",
                        phone="9820011223",
                        designation="Chief Manager",
                        grade="Scale-IV",
                        department="Information Technology",
                        dept_cd="CO08646",
                        location_type="CO",
                        branch_id=1000,
                        branch_name="Central Office Mumbai",
                        region_id=100,
                        region_name="Corporate Office",
                        zone_id=0,
                        zone_name="Central Office",
                        is_active="Y",
                    ),
                    EmployeeInDB(
                        id=145539,
                        name="West Zonal Head",
                        email="zm.west@cbi.co.in",
                        phone="9820022334",
                        designation="Zonal Manager",
                        grade="Scale-V",
                        department="Zonal Management",
                        dept_cd="ZO001",
                        location_type="ZO",
                        branch_id=1002,
                        branch_name="West Zonal Office",
                        region_id=10,
                        region_name="Mumbai Metropolitan Region",
                        zone_id=1,
                        zone_name="West Zone",
                        is_active="Y",
                    ),
                    EmployeeInDB(
                        id=145540,
                        name="Mumbai South Regional Head",
                        email="rm.south@cbi.co.in",
                        phone="9820033445",
                        designation="Regional Manager",
                        grade="Scale-IV",
                        department="Regional Operations",
                        dept_cd="RO001",
                        location_type="RO",
                        branch_id=1003,
                        branch_name="Mumbai South Regional Office",
                        region_id=10,
                        region_name="Mumbai Region",
                        zone_id=1,
                        zone_name="West Zone",
                        is_active="Y",
                    ),
                    EmployeeInDB(
                        id=145541,
                        name="Mumbai Main Branch Officer",
                        email="bm.main@cbi.co.in",
                        phone="9820044556",
                        designation="Branch Manager",
                        grade="Scale-III",
                        department="Retail Digital Banking",
                        dept_cd="BO001",
                        location_type="BO",
                        branch_id=1001,
                        branch_name="Mumbai Main Branch",
                        region_id=10,
                        region_name="Mumbai Region",
                        zone_id=1,
                        zone_name="West Zone",
                        is_active="Y",
                    )
                ]
                for emp in staff_members:
                    db.add(emp)
                db.commit()
                print("[SEED] Seeded authentic Central Bank of India staff members (145538, 145539, 145540, 145541).")
        except Exception as e_emp:
            db.rollback()
            logger.debug(f"Employee seed notice: {e_emp}")

        # 1. Seed Default Admin User
        if db.query(User).count() == 0:
            default_user = User(
                username="12345",
                hashed_password=hash_password("Admin@12345")
            )
            db.add(default_user)

        # 2. Seed Standard Payment Aggregators
        if db.query(ManageAggregatorInDB).count() == 0:
            sample_aggregators = [
                {
                    "aggregatorId": 1,
                    "aggregatorName": "Razorpay Software Pvt Ltd",
                    "contactPersonName": "Aakash Verma",
                    "email": "aakash.verma@razorpay.com",
                    "alternateEmail": "cbi.rfq@razorpay.com",
                    "mobileNo": 9820112233,
                    "location": "Bengaluru, Karnataka",
                    "services": "Credit Cards|Debit Cards|Net Banking|UPI|Auto-Debit",
                    "status": "active",
                    "hashed_password": hash_password("Partner@12345!"),
                    "must_reset_password": False,
                    "failed_login_attempts": 0
                },
                {
                    "aggregatorId": 2,
                    "aggregatorName": "PayU Payments India",
                    "contactPersonName": "Pooja Sharma",
                    "email": "pooja.sharma@payu.in",
                    "alternateEmail": "cbi.quotes@payu.in",
                    "mobileNo": 9811223344,
                    "location": "Gurugram, Haryana",
                    "services": "Credit Cards|Debit Cards|Net Banking|UPI",
                    "status": "active",
                    "hashed_password": hash_password("Partner@12345!"),
                    "must_reset_password": False,
                    "failed_login_attempts": 0
                },
                {
                    "aggregatorId": 3,
                    "aggregatorName": "BillDesk (IndiaIdeas.com)",
                    "contactPersonName": "Rohan Deshmukh",
                    "email": "rohan.deshmukh@billdesk.com",
                    "alternateEmail": "banking.rfq@billdesk.com",
                    "mobileNo": 9833445566,
                    "location": "Mumbai, Maharashtra",
                    "services": "Net Banking|Credit Cards|Debit Cards|UPI|Bharat QR",
                    "status": "active",
                    "hashed_password": hash_password("Partner@12345!"),
                    "must_reset_password": False,
                    "failed_login_attempts": 0
                }
            ]
            for agg in sample_aggregators:
                db.add(ManageAggregatorInDB(**agg))

        # 3. Seed Sample Applications for RFQ Workflow
        if db.query(ApplicationsInDB).count() == 0:
            sample_apps = [
                {
                    "applicationId": 1001,
                    "customerName": "Tata Memorial Cancer Research Hospital",
                    "category": "Private",
                    "businessCategory": "Healthcare & Trust",
                    "avgTransactionSize": 4500.0,
                    "avgTransactionYearly": 2500000.0,
                    "integrateWith": "Credit cards/Debit cards/ Netbanking/ UPI",
                    "status": "quoterequested",
                    "isAggregatorAdded": True,
                    "customerAcceptanceRequired": True,
                    "branchName": "Mumbai Main Branch",
                    "regionName": "Mumbai Metro",
                    "zoneName": "West Zone",
                    "currentQuoteVersion": 1,
                    "isDeleted": False
                },
                {
                    "applicationId": 1002,
                    "customerName": "National Highways Authority of India (FASTag)",
                    "category": "Government",
                    "businessCategory": "Toll & Transportation",
                    "avgTransactionSize": 750.0,
                    "avgTransactionYearly": 12000000.0,
                    "integrateWith": "UPI/Netbanking/Credit cards",
                    "status": "quoterequested",
                    "isAggregatorAdded": True,
                    "customerAcceptanceRequired": True,
                    "branchName": "New Delhi Corporate Branch",
                    "regionName": "Delhi Metro",
                    "zoneName": "North Zone",
                    "currentQuoteVersion": 1,
                    "isDeleted": False
                }
            ]
            for app_data in sample_apps:
                db.add(ApplicationsInDB(**app_data))

            # Link Sample Aggregators to Applications
            sample_pas = [
                # App 1001 -> Razorpay & PayU
                {
                    "applicationId": 1001,
                    "aggregatorId": 1,
                    "aggregatorName": "Razorpay Software Pvt Ltd",
                    "status": "quoterequested",
                    "quoteStatus": "quoterequested",
                    "isDeleted": False
                },
                {
                    "applicationId": 1001,
                    "aggregatorId": 2,
                    "aggregatorName": "PayU Payments India",
                    "status": "quoterequested",
                    "quoteStatus": "quoterequested",
                    "isDeleted": False
                },
                # App 1002 -> Razorpay & BillDesk
                {
                    "applicationId": 1002,
                    "aggregatorId": 1,
                    "aggregatorName": "Razorpay Software Pvt Ltd",
                    "status": "quoterequested",
                    "quoteStatus": "quoterequested",
                    "isDeleted": False
                },
                {
                    "applicationId": 1002,
                    "aggregatorId": 3,
                    "aggregatorName": "BillDesk (IndiaIdeas.com)",
                    "status": "quoterequested",
                    "quoteStatus": "quoterequested",
                    "isDeleted": False
                }
            ]
            for pa_data in sample_pas:
                db.add(PaymentAggregatorInDB(**pa_data))

            # Initial Projection Templates for commercial rate bidding
            instruments = ["Credit Card (Domestic)", "Debit Card (Visa/Mastercard)", "Net Banking (SBI/HDFC/ICICI)", "UPI / QR Code"]
            for app_id in (1001, 1002):
                for agg_id in (1, 2, 3):
                    for inst in instruments:
                        db.add(ProjectionDetailsInDB(
                            applicationId=app_id,
                            aggregatorId=agg_id,
                            transactionType=inst,
                            rate=0.0,
                            unit="%",
                            chargesProposed=0.0,
                            vendorShare=0.0,
                            expectedRevenue=0.0,
                            quoteVersion=1,
                            isDeleted=False
                        ))

        db.commit()
        _sync_oracle_sequences(db)
        logger.info("Default seed data initialized successfully.")
    except Exception as e:
        logger.warning(f"Seed data note: {e}")
        db.rollback()


def _sync_oracle_sequences(db):
    """Advance Oracle sequences past any explicitly seeded primary keys."""
    if db.bind is None or db.bind.dialect.name != "oracle":
        return
    from sqlalchemy import func, text
    from app.model.models import ManageAggregatorInDB, ApplicationsInDB

    seq_models = [
        ("manage_aggregator_id_seq", ManageAggregatorInDB.aggregatorId),
        ("applications_id_seq", ApplicationsInDB.applicationId),
    ]
    for seq_name, pk_col in seq_models:
        try:
            max_id = db.query(func.coalesce(func.max(pk_col), 0)).scalar() or 0
            if max_id <= 0:
                continue
            next_val = db.execute(text(f"SELECT {seq_name}.NEXTVAL FROM DUAL")).scalar()
            if next_val is not None and next_val < max_id:
                step = max_id - next_val
                db.execute(text(f"ALTER SEQUENCE {seq_name} INCREMENT BY {step}"))
                try:
                    db.execute(text(f"SELECT {seq_name}.NEXTVAL FROM DUAL")).scalar()
                finally:
                    db.execute(text(f"ALTER SEQUENCE {seq_name} INCREMENT BY 1"))
            db.commit()
        except Exception as e:
            db.rollback()
            logger.debug(f"Oracle sequence sync note for {seq_name}: {e}")

