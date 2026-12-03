import logging
import os
import sys
import traceback
from pathlib import Path
from contextlib import asynccontextmanager

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core import config
from app.database.engine import (
    init_db,
    check_oracle_health,
    check_mssql_health,
    oracle_engine,
    mssql_engine,
    connection_url,
    _mask_connection_url,
)
from app.api.deps.dependencies import verify_admin_permission
from app.api.routes import auth, users, aggregators, applications, helpdesk, audit, annexures, notifications, aggregator_portal, crypto_routes, location
from app.middleware.audit_middleware import GlobalAuditMiddleware
from app.middleware.crypto_middleware import EndToEndCryptoMiddleware
from app.middleware.security_headers_middleware import BankingSecurityHeadersMiddleware
from app.services.alert_service import (
    AlertService,
    db_health_monitor,
    install_process_crash_hooks,
    is_database_exception,
    notify_app_crash,
    notify_db_down,
    notify_db_recovered,
)

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# DIRECTORY PATHS & STATIC FILE CONFIGURATION (App / dist)
# ─────────────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent          # backend/app
BACKEND_DIR = BASE_DIR.parent                      # backend

# Support both backend/app/dist and backend/dist
STATIC_DIR = BASE_DIR / "dist"
if not STATIC_DIR.is_dir() and (BACKEND_DIR / "dist").is_dir():
    STATIC_DIR = BACKEND_DIR / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes DB tables, registers crash hooks, and runs the periodic DB health watchdog."""
    install_process_crash_hooks()
    init_db()
    db_health_monitor._primary_was_healthy = check_oracle_health()
    db_health_monitor.start()
    try:
        yield
    finally:
        db_health_monitor.stop()


app = FastAPI(
    title="PAPG API - Central Bank of India",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

origins = [
    "*",
    "http://localhost:5173",      # React local dev
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "http://yourserverip:5173",
    "https://yourdomain.com",
]

app.add_middleware(GlobalAuditMiddleware)
app.add_middleware(EndToEndCryptoMiddleware)
app.add_middleware(BankingSecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Encrypted-Payload", "Content-Disposition"],
)


# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL EXCEPTION HANDLER (Catches DB Outages & Unhandled App Crashes)
# ─────────────────────────────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """
    Catches unhandled route exceptions, classifies DB connectivity failures vs application crashes,
    dispatches throttled diagnostic email alerts, and returns sanitized JSON error responses.
    """
    if isinstance(exc, StarletteHTTPException):
        from fastapi.exception_handlers import http_exception_handler
        return await http_exception_handler(request, exc)

    tb_str = traceback.format_exc()
    endpoint_label = f"{request.method} {request.url.path}"
    logger.error(f"Unhandled server exception on {endpoint_label}: {exc}", exc_info=True)

    if is_database_exception(exc):
        notify_db_down(
            component="Primary Database",
            error=exc,
            db_target=_mask_connection_url(connection_url),
            endpoint=endpoint_label,
            traceback_text=tb_str,
        )
        return JSONResponse(
            status_code=503,
            content={
                "statusCode": 503,
                "status": "error",
                "error_code": "DATABASE_UNAVAILABLE",
                "message": "Database connection unavailable. Incident alert has been dispatched to operations.",
                "data": None,
            },
        )

    notify_app_crash(
        exc=exc,
        component="FastAPI Application",
        endpoint=endpoint_label,
        traceback_text=tb_str,
    )
    return JSONResponse(
        status_code=500,
        content={
            "statusCode": 500,
            "status": "error",
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred on the server. Please try again shortly.",
            "data": None,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# MOUNT STATIC ASSETS
# ─────────────────────────────────────────────────────────────────────────────
if STATIC_DIR.is_dir():
    if (STATIC_DIR / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=str(STATIC_DIR / "assets")), name="assets")
    if (STATIC_DIR / "fonts").is_dir():
        app.mount("/fonts", StaticFiles(directory=str(STATIC_DIR / "fonts")), name="fonts")

static_folder = BASE_DIR / "static"
if static_folder.is_dir():
    app.mount("/static", StaticFiles(directory=str(static_folder)), name="static")


# ─────────────────────────────────────────────────────────────────────────────
# HEALTH CHECK ENDPOINTS (Ensures service status verification)
# ─────────────────────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
async def health_check():
    oracle_ok = check_oracle_health()
    mssql_ok = check_mssql_health()
    return {
        "status": "up",
        "api": "operational",
        "oracleDb": "up" if oracle_ok else "degraded",
        "mssqlDb": "up" if mssql_ok else "degraded",
        "staticDistMounted": STATIC_DIR.is_dir(),
    }


@app.get("/health/db", tags=["Health"])
async def health_db():
    oracle_ok = check_oracle_health()
    mssql_ok = check_mssql_health()
    return {
        "oracle": "connected" if oracle_ok else "disconnected",
        "mssql": "connected" if mssql_ok else "disconnected",
    }


@app.get("/api/system/db-status", tags=["Health"])
async def system_db_status():
    from sqlalchemy import inspect
    from app.core import config
    from app.database.engine import SessionLocal
    from app.model.models import (
        ManageAggregatorInDB,
        ApplicationsInDB,
        PaymentAggregatorInDB,
        ProjectionDetailsInDB,
        AggregatorAuditLogInDB,
        ApplicationAuditLogInDB,
        NotificationInDB,
        User,
        FileStoreInDB,
        HelpDesk
    )
    
    oracle_ok = check_oracle_health()
    tables_status = {}
    
    if oracle_engine:
        try:
            inspector = inspect(oracle_engine)
            existing_tables = inspector.get_table_names()
            db = SessionLocal() if SessionLocal else None
            
            models = {
                'manage_aggregators': ManageAggregatorInDB,
                'applications': ApplicationsInDB,
                'payment_aggregators': PaymentAggregatorInDB,
                'projection_details': ProjectionDetailsInDB,
                'aggregator_audit_logs': AggregatorAuditLogInDB,
                'application_audit_logs': ApplicationAuditLogInDB,
                'app_notifications': NotificationInDB,
                'users': User,
                'files': FileStoreInDB,
                'helpdesk': HelpDesk,
            }
            
            for t_name, m_cls in models.items():
                if t_name in existing_tables:
                    cnt = db.query(m_cls).count() if db else 0
                    tables_status[t_name] = {"status": "active", "rows": cnt}
                else:
                    tables_status[t_name] = {"status": "missing", "rows": 0}
            
            if db:
                db.close()
        except Exception as e:
            tables_status["error"] = str(e)

    return {
        "status": "online" if oracle_ok else "degraded",
        "devMode": config.DEV_MODE,
        "databaseType": "SQLite" if config.DEV_MODE else "Oracle",
        "primaryEngineConnected": oracle_ok,
        "tablesCount": len([t for t in tables_status.values() if isinstance(t, dict) and t.get("status") == "active"]),
        "tables": tables_status
    }


class AlertTestRequest(BaseModel):
    """Request payload for triggering diagnostic DB outage, crash, or recovery email tests."""
    type: str = "db_down"
    bypassCooldown: bool = True
    asyncDispatch: bool = False


@app.get("/api/system/alerts/status", tags=["Health"])
def system_alerts_status(current_user=Depends(verify_admin_permission)):
    """Returns active DB/crash alerting configuration and health watchdog state."""
    return {
        "enabled": getattr(config, "SYSTEM_ALERTS_ENABLED", False),
        "mode": getattr(config, "MODE", "PROD"),
        "recipients": getattr(config, "ALERT_RECIPIENT_EMAILS", []),
        "cooldownSeconds": getattr(config, "ALERT_COOLDOWN_SECONDS", 300),
        "pollIntervalSeconds": getattr(config, "ALERT_DB_POLL_INTERVAL_SECONDS", 60),
        "monitorEmployeeDb": getattr(config, "ALERT_MONITOR_EMPLOYEE_DB", False),
        "sendRecoveryEmail": getattr(config, "ALERT_SEND_RECOVERY_EMAIL", True),
        "primaryHealthy": check_oracle_health(),
    }


@app.post("/api/system/alerts/test", tags=["Health"])
def trigger_test_system_alert(
    req: AlertTestRequest,
    current_user=Depends(verify_admin_permission),
):
    """
    Triggers a controlled test alert (`db_down`, `app_crash`, or `db_recovered`) to verify
    email templates, masking, and SMTP delivery cleanly without disrupting production traffic.
    """
    kind = (req.type or "db_down").strip().lower()
    if kind == "db_down":
        result = notify_db_down(
            component="Oracle Database (Diagnostic Test)",
            error="Simulated ORA-12541: TNS listener could not be reached during alert test.",
            db_target=_mask_connection_url(connection_url),
            endpoint="POST /api/system/alerts/test",
            async_dispatch=req.asyncDispatch,
            bypass_cooldown=req.bypassCooldown,
        )
    elif kind == "db_recovered":
        result = notify_db_recovered(
            component="Oracle Database (Diagnostic Test)",
            db_target=_mask_connection_url(connection_url),
            async_dispatch=req.asyncDispatch,
            bypass_cooldown=req.bypassCooldown,
        )
    elif kind == "app_crash":
        try:
            raise RuntimeError("Simulated unhandled application crash for alert verification.")
        except RuntimeError as sim_exc:
            result = notify_app_crash(
                exc=sim_exc,
                component="FastAPI Application (Diagnostic Test)",
                endpoint="POST /api/system/alerts/test",
                async_dispatch=req.asyncDispatch,
                bypass_cooldown=req.bypassCooldown,
            )
    else:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid test alert type. Use 'db_down', 'app_crash', or 'db_recovered'."},
        )

    return {
        "status": "success" if result.get("sent") else "skipped",
        "type": kind,
        "result": result,
    }


# ─────────────────────────────────────────────────────────────────────────────
# EMAIL PREVIEW & TESTING VIEWER ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────
from fastapi.responses import HTMLResponse

@app.get("/api/latest-email-preview", response_class=HTMLResponse, include_in_schema=False)
@app.get("/latest-email-preview", response_class=HTMLResponse, include_in_schema=False)
def get_latest_email_preview():
    preview_file = BACKEND_DIR / "sent_emails" / "latest_email_preview.html"
    if preview_file.is_file():
        content = preview_file.read_text(encoding="utf-8")
        return HTMLResponse(content=content)
    return HTMLResponse(
        content="""
        <html><body style="font-family: Arial; padding: 40px; text-align: center; color: #334155;">
            <h2 style="color: #0E4F8D;">No Email Dispatched Yet</h2>
            <p>Trigger a quotation request, credentials reset, or test email from the portal to view live preview here.</p>
        </body></html>
        """,
        status_code=200
    )


@app.get("/api/email-preview/{mail_type}", response_class=HTMLResponse, include_in_schema=False)
@app.get("/email-preview/{mail_type}", response_class=HTMLResponse, include_in_schema=False)
def get_email_template_preview(mail_type: str):
    """
    Browser-renderable preview for each email type:
    'onboarding', 'rfq', 'accepted', 'rejected', 'alert', 'quote_ack', 'password_reset'.
    """
    from app.services.email_templates import render_email_preview_by_type
    try:
        rendered = render_email_preview_by_type(mail_type, browser_safe=True)
        return HTMLResponse(content=rendered["html_content"], status_code=200)
    except ValueError as ve:
        return HTMLResponse(
            content=f"<html><body style='font-family:Arial;padding:32px;'><h3>{ve}</h3><p>Supported types: onboarding, rfq, accepted, rejected, alert, quote_ack, password_reset</p></body></html>",
            status_code=400,
        )


@app.get("/api/system/email-config", tags=["Health"])
def get_system_email_config(current_user=Depends(verify_admin_permission)):
    """Returns non-sensitive Bank SMTP relay configuration, 5 sender IDs, and per-flow toggle status."""
    return {
        "enableMail": config.ENABLE_MAIL,
        "smtpHost": config.SMTP_HOST,
        "smtpFallbackHost": config.SMTP_FALLBACK_HOST,
        "smtpPort": config.SMTP_PORT,
        "smtpUseTls": config.SMTP_USE_TLS,
        "smtpTlsVerify": config.SMTP_TLS_VERIFY,
        "devEmailOverride": config.DEV_EMAIL_OVERRIDE,
        "senders": {
            "default": {"email": config.SMTP_FROM_EMAIL, "name": config.SMTP_FROM_NAME},
            "onboarding": {"email": config.MAIL_ONBOARDING_FROM_EMAIL, "name": config.MAIL_ONBOARDING_FROM_NAME},
            "rfq": {"email": config.MAIL_RFQ_FROM_EMAIL, "name": config.MAIL_RFQ_FROM_NAME},
            "outcome": {"email": config.MAIL_OUTCOME_FROM_EMAIL, "name": config.MAIL_OUTCOME_FROM_NAME},
            "alert": {"email": config.MAIL_ALERT_FROM_EMAIL, "name": config.MAIL_ALERT_FROM_NAME},
        },
        "toggles": {
            "ENABLE_MAIL": config.ENABLE_MAIL,
            "ENABLE_AGGREGATOR_ONBOARDING_MAIL": config.ENABLE_AGGREGATOR_ONBOARDING_MAIL,
            "ENABLE_AGGREGATOR_RESET_CREDENTIALS_MAIL": config.ENABLE_AGGREGATOR_RESET_CREDENTIALS_MAIL,
            "ENABLE_AGGREGATOR_PASSWORD_CHANGED_MAIL": config.ENABLE_AGGREGATOR_PASSWORD_CHANGED_MAIL,
            "ENABLE_RFQ_MAIL": config.ENABLE_RFQ_MAIL,
            "ENABLE_RFQ_RESEND_MAIL": config.ENABLE_RFQ_RESEND_MAIL,
            "ENABLE_QUOTE_SUBMITTED_ACK_MAIL": config.ENABLE_QUOTE_SUBMITTED_ACK_MAIL,
            "ENABLE_QUOTE_ACCEPTED_MAIL": config.ENABLE_QUOTE_ACCEPTED_MAIL,
            "ENABLE_QUOTE_REJECTED_MAIL": config.ENABLE_QUOTE_REJECTED_MAIL,
            "SYSTEM_ALERTS_ENABLED": config.SYSTEM_ALERTS_ENABLED,
            "ENABLE_SYSTEM_DOWN_ALERT_MAIL": config.ENABLE_SYSTEM_DOWN_ALERT_MAIL,
            "ALERT_SEND_RECOVERY_EMAIL": config.ALERT_SEND_RECOVERY_EMAIL,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# INCLUDE API ROUTERS
# ─────────────────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(aggregators.router)
app.include_router(applications.router)
app.include_router(helpdesk.router)
app.include_router(audit.router)
app.include_router(annexures.router)
app.include_router(notifications.router)
app.include_router(aggregator_portal.router)
app.include_router(crypto_routes.router)
app.include_router(location.router)


# ─────────────────────────────────────────────────────────────────────────────
# SPA SERVE & CATCH-ALL ROUTING (Matches DAP architecture)
# ─────────────────────────────────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
async def serve_index():
    try:
        index_file = STATIC_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(str(index_file))
    except Exception as e:
        logger.warning(f"Failed to serve index.html: {e}")
    return JSONResponse(
        {"message": "Frontend build not detected. API is running. Check /docs for API documentation."},
        status_code=200,
    )


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_catch_all(full_path: str):
    # Never intercept API / docs / health / openapi routes
    NON_SPA_PREFIXES = (
        "api", "v1", "health", "docs", "redoc", "openapi.json",
        "secure-data", "ldaplogin", "users",
        "favicon.ico", "robots.txt",
    )
    if any(full_path == p or full_path.startswith(p + "/") for p in NON_SPA_PREFIXES):
        return JSONResponse({"message": f"Endpoint '{full_path}' not found"}, status_code=404)

    try:
        # Try to serve an exact static file first (favicon, manifest, images, etc.)
        file_path = STATIC_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
    except Exception:
        pass

    try:
        # For any SPA route (e.g. /login, /dashboard, /service-down) fall back to index.html
        index_file = STATIC_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(str(index_file))
    except Exception:
        pass

    return JSONResponse({"message": f"Resource '/{full_path}' not found"}, status_code=404)
