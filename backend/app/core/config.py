"""
Central Bank of India - Payment Aggregator & RFQ Portal (PAPG)
Core System Configuration Module

This module dynamically loads environment variables from backend/.env
and exposes strongly-typed configuration settings for all backend services.
"""

import os
from pathlib import Path

# Base backend directory: d:/Projects/PAPG-INTERNAL/backend
BASE_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent

# Load variables from backend/.env file dynamically
env_path = BASE_BACKEND_DIR / ".env"
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                try:
                    key, value = line.split("=", 1)
                    os.environ[key.strip()] = value.strip(' "\'')
                except ValueError:
                    pass

# ─────────────────────────────────────────────────────────────────────────────
# 1. ENVIRONMENT & OPERATION MODES: "DEV", "UAT", "PROD"
# ─────────────────────────────────────────────────────────────────────────────
# MODE:
#   - "DEV"  : Standalone local development; LDAP bypassed, encryption disabled.
#   - "UAT"  : User Acceptance Testing; LDAP bypassed, encryption disabled, MySQL/DB connected.
#   - "PROD" : Production banking mode; LDAP enabled, AES-256 encryption enabled.
MODE: str = os.getenv("MODE", "DEV").strip().upper()
_dev_mode_env = os.getenv("DEV_MODE")
if _dev_mode_env is not None and _dev_mode_env.strip() != "":
    DEV_MODE: bool = _dev_mode_env.strip().lower() in ("true", "1", "t", "yes", "y")
else:
    DEV_MODE: bool = MODE == "DEV"
IS_UAT: bool = MODE == "UAT"
IS_DEV: bool = MODE == "DEV" or DEV_MODE
IS_PROD: bool = MODE == "PROD" and not DEV_MODE and not IS_UAT

# Oracle Database connection string (e.g. oracle+oracledb://PAWS_USER:Password1234@localhost:1521/?service_name=FREEPDB1)
ORACLE_CONNECTION_STRING: str = os.getenv("ORACLE_CONNECTION_STRING", "")

# SQLite Database path & connection URI (used when DEV_MODE = True)
SQL_LITE_DB_PATH: Path = BASE_BACKEND_DIR / "paws.db"
SQL_LITE_CONNECTION_STRING: str = os.getenv("SQL_LITE_CONNECTION_STRING") or f"sqlite:///{SQL_LITE_DB_PATH.as_posix()}"
if SQL_LITE_CONNECTION_STRING.startswith("sqlite:///./") or SQL_LITE_CONNECTION_STRING == "sqlite:///./paws.db":
    SQL_LITE_CONNECTION_STRING = f"sqlite:///{SQL_LITE_DB_PATH.as_posix()}"

# ─────────────────────────────────────────────────────────────────────────────
# 2. SECONDARY MASTER DATABASE (MySQL / MSSQL Employee Directory)
# ─────────────────────────────────────────────────────────────────────────────
EMPLOYEE_DB_TYPE: str = os.getenv("EMPLOYEE_DB_TYPE", "mysql").strip().lower()
MYSQL_CONNECTION_STRING: str = os.getenv("MYSQL_CONNECTION_STRING", "")
MSSQL_CONNECTION_STRING: str = os.getenv("MSSQL_CONNECTION_STRING", "")

# ─────────────────────────────────────────────────────────────────────────────
# 3. BANK ACTIVE DIRECTORY & LDAP AUTHENTICATION
# ─────────────────────────────────────────────────────────────────────────────
LDAP_SERVER: str = os.getenv("LDAP_SERVER", "ldaps://CBI.CO.IN")
LDAP_PORT: int = int(os.getenv("LDAP_PORT", "636"))
LDAP_BASE_DN: str = os.getenv("LDAP_BASE_DN", "DC=CBI,DC=CO,DC=IN")
LDAP_USER_DN: str = f"CN=Users,{LDAP_BASE_DN}" if LDAP_BASE_DN else ""
DOMAIN: str = os.getenv("DOMAIN", "CBI")

# In DEV and UAT modes, LDAP is strictly bypassed unless explicitly forced via LDAP_ENABLED="True"
_ldap_env = os.getenv("LDAP_ENABLED")
if _ldap_env is not None and _ldap_env.strip() != "":
    LDAP_ENABLED: bool = _ldap_env.lower() in ("true", "1", "t", "yes", "y")
else:
    LDAP_ENABLED: bool = False if (IS_DEV or IS_UAT) else True

ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))

# Department code representing Central Office (CO) administrators
CENTRAL_OFFICE_DEPARTMENT_CODE: str = os.getenv("CENTRAL_OFFICE_DEPARTMENT_CODE", "CO08646")

# Admin Users, Role Switcher Users & Read-Only Users loaded strictly from .env
_raw_admin_users = os.getenv("ADMIN_USERS", "")
ADMIN_USERS: list = [u.strip() for u in _raw_admin_users.split(",") if u.strip()]

_raw_role_switcher_users = os.getenv("ROLE_SWITCHER_USERS", "")
ROLE_SWITCHER_USERS: list = [u.strip() for u in _raw_role_switcher_users.split(",") if u.strip()]

_raw_read_only_users = os.getenv("READ_ONLY_USERS", "")
READ_ONLY_USERS: list = [u.strip() for u in _raw_read_only_users.split(",") if u.strip()]

def _env_bool(name: str, default: str = "True") -> bool:
    return os.getenv(name, default).strip().lower() in ("true", "1", "t", "yes", "y")


# ─────────────────────────────────────────────────────────────────────────────
# 4. EMAIL & SMTP NOTIFICATION DISPATCH SERVICE (Passwordless Bank SMTP Relay)
# ─────────────────────────────────────────────────────────────────────────────
# Master toggle: set to False to capture local preview without sending via SMTP
ENABLE_MAIL: bool = _env_bool("ENABLE_MAIL", os.getenv("EMAIL_ENABLED", "True"))
EMAIL_ENABLED: bool = ENABLE_MAIL

SMTP_HOST: str = os.getenv("SMTP_HOST", "email.centralbankofindia.org.in").strip()
SMTP_FALLBACK_HOST: str = os.getenv("SMTP_FALLBACK_HOST", "10.16.33.177").strip()
SMTP_PORT: int = int(os.getenv("SMTP_PORT", "25"))
SMTP_USE_TLS: bool = _env_bool("SMTP_USE_TLS", "False")
SMTP_TLS_VERIFY: bool = _env_bool("SMTP_TLS_VERIFY", "False")
SMTP_TIMEOUT: int = max(3, int(os.getenv("SMTP_TIMEOUT", "15")))

# Default global fallback sender
SMTP_FROM_EMAIL: str = os.getenv("SMTP_FROM_EMAIL", "paws_notifiy@centralbankofindia.org.in").strip()
SMTP_FROM_NAME: str = os.getenv("SMTP_FROM_NAME", "Central Bank of India - Payment Aggregator Portal").strip()

# Dedicated per-mail-type sender email & display name (each falls back to SMTP_FROM_EMAIL/NAME)
MAIL_ONBOARDING_FROM_EMAIL: str = os.getenv("MAIL_ONBOARDING_FROM_EMAIL", "").strip() or SMTP_FROM_EMAIL
MAIL_ONBOARDING_FROM_NAME: str = os.getenv("MAIL_ONBOARDING_FROM_NAME", "").strip() or "Central Bank of India - Aggregator Onboarding"

MAIL_RFQ_FROM_EMAIL: str = os.getenv("MAIL_RFQ_FROM_EMAIL", "").strip() or SMTP_FROM_EMAIL
MAIL_RFQ_FROM_NAME: str = os.getenv("MAIL_RFQ_FROM_NAME", "").strip() or "Central Bank of India - RFQ & Commercial Desk"

MAIL_OUTCOME_FROM_EMAIL: str = os.getenv("MAIL_OUTCOME_FROM_EMAIL", "").strip() or SMTP_FROM_EMAIL
MAIL_OUTCOME_FROM_NAME: str = os.getenv("MAIL_OUTCOME_FROM_NAME", "").strip() or "Central Bank of India - Quote & PO Desk"

MAIL_ALERT_FROM_EMAIL: str = os.getenv("MAIL_ALERT_FROM_EMAIL", "").strip() or SMTP_FROM_EMAIL
MAIL_ALERT_FROM_NAME: str = os.getenv("MAIL_ALERT_FROM_NAME", "").strip() or "Central Bank of India - PAPG System Monitor"

# Granular per-mail & application-flow enable / disable flags
ENABLE_AGGREGATOR_ONBOARDING_MAIL: bool = _env_bool("ENABLE_AGGREGATOR_ONBOARDING_MAIL", "True")
ENABLE_AGGREGATOR_RESET_CREDENTIALS_MAIL: bool = _env_bool("ENABLE_AGGREGATOR_RESET_CREDENTIALS_MAIL", "True")
ENABLE_AGGREGATOR_PASSWORD_CHANGED_MAIL: bool = _env_bool("ENABLE_AGGREGATOR_PASSWORD_CHANGED_MAIL", "True")

ENABLE_RFQ_MAIL: bool = _env_bool("ENABLE_RFQ_MAIL", "True")
ENABLE_RFQ_RESEND_MAIL: bool = _env_bool("ENABLE_RFQ_RESEND_MAIL", "True")
ENABLE_QUOTE_SUBMITTED_ACK_MAIL: bool = _env_bool("ENABLE_QUOTE_SUBMITTED_ACK_MAIL", "True")
ENABLE_QUOTE_ACCEPTED_MAIL: bool = _env_bool("ENABLE_QUOTE_ACCEPTED_MAIL", "True")
ENABLE_QUOTE_REJECTED_MAIL: bool = _env_bool("ENABLE_QUOTE_REJECTED_MAIL", "True")

# DEV Test Email Routing (Safely redirects outbound emails to test email for dev & staging QA)
DEV_EMAIL_OVERRIDE: bool = _env_bool("DEV_EMAIL_OVERRIDE", "False")
DEV_TEST_EMAIL: str = os.getenv("DEV_TEST_EMAIL", "").strip()

# ─────────────────────────────────────────────────────────────────────────────
# 5. FRONTEND PORTAL URLS
# ─────────────────────────────────────────────────────────────────────────────
# Admin Portal Base URL (Used in links sent to Bank Approvers)
PORTAL_BASE_URL: str = os.getenv("PORTAL_BASE_URL", "http://localhost:5173")

# Vendor RFQ Portal Base URL (Used in quotation request emails sent to Payment Aggregators)
AGGREGATOR_PORTAL_URL: str = os.getenv("AGGREGATOR_PORTAL_URL", "http://localhost:5174")

# ─────────────────────────────────────────────────────────────────────────────
# 6. AES-256 DATA & PAYLOAD ENCRYPTION
# ─────────────────────────────────────────────────────────────────────────────
# Secret key / passphrase loaded strictly from .env (no hardcoded fallback)
ENCRYPTION_KEY: str = os.getenv("ENCRYPTION_KEY", "").strip()

# In UAT and PROD modes, E2E payload encryption defaults to True (same behavior),
# and can also be explicitly toggled via E2E_PAYLOAD_ENCRYPTION_ENABLED in .env.
_enc_env = os.getenv("E2E_PAYLOAD_ENCRYPTION_ENABLED")
if _enc_env is not None and _enc_env.strip() != "":
    E2E_PAYLOAD_ENCRYPTION_ENABLED: bool = _enc_env.lower() in ("true", "1", "t", "yes", "y")
else:
    E2E_PAYLOAD_ENCRYPTION_ENABLED: bool = True if (IS_UAT or IS_PROD) else False

DATA_ENCRYPTION_ENABLED: bool = os.getenv("DATA_ENCRYPTION_ENABLED", "True").lower() in ("true", "1", "t", "yes", "y")

# Force strict encrypted payloads whenever enabled and configured in .env (UAT & PROD parity)
if not E2E_PAYLOAD_ENCRYPTION_ENABLED:
    E2E_PAYLOAD_ENCRYPTION_FORCE: bool = False
else:
    E2E_PAYLOAD_ENCRYPTION_FORCE: bool = os.getenv(
        "E2E_PAYLOAD_ENCRYPTION_FORCE",
        "True" if IS_PROD else "False",
    ).lower() in ("true", "1", "t", "yes", "y")

if (E2E_PAYLOAD_ENCRYPTION_ENABLED or DATA_ENCRYPTION_ENABLED) and not ENCRYPTION_KEY:
    raise RuntimeError("ENCRYPTION_KEY must be set in backend/.env when encryption is enabled.")

# ─────────────────────────────────────────────────────────────────────────────
# 7. SYSTEM HEALTH, DB OUTAGE & APPLICATION CRASH ALERTING (DEV, UAT & PROD)
# ─────────────────────────────────────────────────────────────────────────────
SYSTEM_ALERTS_ENABLED: bool = _env_bool("SYSTEM_ALERTS_ENABLED", "True")
ENABLE_SYSTEM_DOWN_ALERT_MAIL: bool = _env_bool("ENABLE_SYSTEM_DOWN_ALERT_MAIL", "True")

_raw_alert_recipients = os.getenv("ALERT_RECIPIENT_EMAILS", "").strip()
ALERT_RECIPIENT_EMAILS: list = [e.strip() for e in _raw_alert_recipients.split(",") if e.strip()]
if not ALERT_RECIPIENT_EMAILS and DEV_TEST_EMAIL:
    ALERT_RECIPIENT_EMAILS = [e.strip() for e in DEV_TEST_EMAIL.split(",") if e.strip()]

_raw_alert_cc = os.getenv("ALERT_CC_EMAILS", "").strip()
ALERT_CC_EMAILS: list = [e.strip() for e in _raw_alert_cc.split(",") if e.strip()]

ALERT_COOLDOWN_SECONDS: int = max(0, int(os.getenv("ALERT_COOLDOWN_SECONDS", "300")))
ALERT_DB_POLL_INTERVAL_SECONDS: int = max(5, int(os.getenv("ALERT_DB_POLL_INTERVAL_SECONDS", "60")))
ALERT_MONITOR_EMPLOYEE_DB: bool = os.getenv("ALERT_MONITOR_EMPLOYEE_DB", "False").lower() in ("true", "1", "t", "yes", "y")
ALERT_SEND_RECOVERY_EMAIL: bool = os.getenv("ALERT_SEND_RECOVERY_EMAIL", "True").lower() in ("true", "1", "t", "yes", "y")




