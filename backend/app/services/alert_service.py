"""
Central Bank of India - Payment Aggregator Portal (PAPG)
System Health, Database Outage & Application Crash Alert Service

Detects and dispatches sanitized diagnostic emails whenever:
1. The primary database (Oracle / SQLite) or monitored secondary DB becomes unreachable.
2. A previously down database recovers back to online status.
3. An unhandled exception / application crash occurs in an API route or background thread.
"""

import logging
import re
import sys
import threading
import time
import traceback
from datetime import datetime
from typing import Any, Callable, Dict, Optional

from sqlalchemy.exc import DisconnectionError, InterfaceError, OperationalError

from app.core import config
from app.services.email_service import EmailService
from app.services.email_templates import render_system_incident_email

logger = logging.getLogger("alert_service")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] [AlertService] %(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

_SENSITIVE_URI_RE = re.compile(r"([a-zA-Z0-9_+.-]+://[^:/@\s]+):([^@\s]+)@")
_BEARER_TOKEN_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


def mask_sensitive_text(raw: Optional[str]) -> str:
    """
    Redacts embedded database passwords and Bearer tokens from diagnostic strings
    before logging or emailing incident reports.
    """
    if not raw:
        return ""
    masked = _SENSITIVE_URI_RE.sub(r"\1:******@", str(raw))
    masked = _BEARER_TOKEN_RE.sub(r"\1******", masked)
    return masked


def is_database_exception(exc: Optional[BaseException]) -> bool:
    """
    Inspects an exception and its cause chain to determine whether it represents
    a database connectivity / outage error (Oracle, SQLite, MySQL, MSSQL, or pool failure).
    """
    visited = set()
    cur: Optional[BaseException] = exc
    db_markers = (
        "ora-",
        "dpy-",
        "tns:",
        "connection refused",
        "can't connect",
        "lost connection",
        "server has gone away",
        "database is locked",
        "unable to open database file",
        "queuepool limit",
        "sessionlocal is not initialized",
    )
    while cur is not None and id(cur) not in visited:
        visited.add(id(cur))
        if isinstance(cur, (OperationalError, InterfaceError, DisconnectionError)):
            return True
        msg_lower = str(cur).lower()
        if any(marker in msg_lower for marker in db_markers):
            return True
        cur = getattr(cur, "__cause__", None) or getattr(cur, "__context__", None)
    return False


class AlertService:
    """
    Thread-safe system incident alert dispatcher with per-incident cooldown throttling
    to protect SMTP servers and operator inboxes during sustained outages.
    """

    _cooldown_lock = threading.Lock()
    _last_sent: Dict[str, float] = {}

    @classmethod
    def clear_cooldown(cls, incident_key: Optional[str] = None) -> None:
        """Clears cached cooldown timestamps (primarily for testing or manual reset)."""
        with cls._cooldown_lock:
            if incident_key is None:
                cls._last_sent.clear()
            else:
                cls._last_sent.pop(incident_key, None)

    @classmethod
    def _should_dispatch(cls, incident_key: str, bypass_cooldown: bool = False) -> bool:
        """Checks and updates per-incident cooldown state atomically."""
        if bypass_cooldown:
            return True
        cooldown = max(0, int(getattr(config, "ALERT_COOLDOWN_SECONDS", 300)))
        if cooldown == 0:
            return True

        now = time.time()
        with cls._cooldown_lock:
            last = cls._last_sent.get(incident_key)
            if last is not None and (now - last) < cooldown:
                return False
            cls._last_sent[incident_key] = now
            return True

    @classmethod
    def send_incident_alert(
        cls,
        incident_type: str,
        component: str,
        error_summary: str,
        traceback_text: Optional[str] = None,
        endpoint: Optional[str] = None,
        db_target: Optional[str] = None,
        async_dispatch: bool = True,
        bypass_cooldown: bool = False,
    ) -> Dict[str, Any]:
        """
        Formats and dispatches a system health or crash incident alert email.
        Works uniformly across DEV, UAT, and PROD when SYSTEM_ALERTS_ENABLED=True.
        """
        if not getattr(config, "SYSTEM_ALERTS_ENABLED", False):
            return {"sent": False, "reason": "SYSTEM_ALERTS_DISABLED"}

        norm_type = (incident_type or "APP_CRASH").upper().strip()
        if norm_type != "DB_RECOVERED" and not getattr(config, "ENABLE_SYSTEM_DOWN_ALERT_MAIL", True):
            return {"sent": False, "reason": "SYSTEM_DOWN_ALERT_MAIL_DISABLED"}

        recipients = list(getattr(config, "ALERT_RECIPIENT_EMAILS", []) or [])
        cc_list = list(getattr(config, "ALERT_CC_EMAILS", []) or [])
        if not recipients:
            logger.warning("Alert skipped: ALERT_RECIPIENT_EMAILS is empty in configuration.")
            return {"sent": False, "reason": "NO_RECIPIENTS"}

        incident_key = f"{norm_type}:{component}"

        if not cls._should_dispatch(incident_key, bypass_cooldown=bypass_cooldown):
            logger.info(f"Alert suppressed by cooldown ({incident_key}).")
            return {"sent": False, "reason": "COOLDOWN_ACTIVE", "incidentKey": incident_key}

        rendered = render_system_incident_email(
            incident_type=norm_type,
            component=component,
            error_summary=mask_sensitive_text(error_summary),
            environment=getattr(config, "MODE", "PROD"),
            timestamp_str=datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
            endpoint=mask_sensitive_text(endpoint) if endpoint else None,
            db_target=mask_sensitive_text(db_target) if db_target else None,
            traceback_text=mask_sensitive_text(traceback_text) if traceback_text else None,
            portal_url=getattr(config, "PORTAL_BASE_URL", "http://localhost:5173"),
        )

        alert_from_email = getattr(config, "MAIL_ALERT_FROM_EMAIL", config.SMTP_FROM_EMAIL)
        alert_from_name = getattr(config, "MAIL_ALERT_FROM_NAME", config.SMTP_FROM_NAME)

        def _dispatch() -> bool:
            try:
                ok = EmailService.send_email(
                    to_emails=recipients,
                    cc_emails=cc_list,
                    subject=rendered["subject"],
                    html_content=rendered["html_content"],
                    text_content=rendered["text_content"],
                    from_email=alert_from_email,
                    from_name=alert_from_name,
                )
                if ok:
                    logger.info(f"Incident alert dispatched cleanly [{incident_key}] -> {recipients}")
                else:
                    logger.warning(f"Incident alert email dispatch returned False [{incident_key}]")
                return bool(ok)
            except Exception as mail_exc:
                logger.error(f"Alert email dispatch error [{incident_key}]: {mail_exc}")
                return False

        if async_dispatch:
            t = threading.Thread(target=_dispatch, name=f"alert-{norm_type.lower()}", daemon=True)
            t.start()
            return {"sent": True, "queued": True, "incidentKey": incident_key, "subject": rendered["subject"]}

        sent_ok = _dispatch()
        return {"sent": sent_ok, "queued": False, "incidentKey": incident_key, "subject": rendered["subject"]}


def notify_db_down(
    component: str,
    error: Any,
    db_target: Optional[str] = None,
    endpoint: Optional[str] = None,
    traceback_text: Optional[str] = None,
    async_dispatch: bool = True,
    bypass_cooldown: bool = False,
) -> Dict[str, Any]:
    """Convenience helper to report primary or employee DB connectivity failure."""
    return AlertService.send_incident_alert(
        incident_type="DB_DOWN",
        component=component,
        error_summary=str(error),
        traceback_text=traceback_text,
        endpoint=endpoint,
        db_target=db_target,
        async_dispatch=async_dispatch,
        bypass_cooldown=bypass_cooldown,
    )


def notify_db_recovered(
    component: str,
    db_target: Optional[str] = None,
    async_dispatch: bool = True,
    bypass_cooldown: bool = True,
) -> Dict[str, Any]:
    """Convenience helper to report recovery after a database outage."""
    if not getattr(config, "ALERT_SEND_RECOVERY_EMAIL", True):
        return {"sent": False, "reason": "RECOVERY_ALERTS_DISABLED"}
    return AlertService.send_incident_alert(
        incident_type="DB_RECOVERED",
        component=component,
        error_summary=f"{component} connection restored and responding normally to health checks.",
        db_target=db_target,
        async_dispatch=async_dispatch,
        bypass_cooldown=bypass_cooldown,
    )


def notify_app_crash(
    exc: BaseException,
    component: str = "FastAPI Application",
    endpoint: Optional[str] = None,
    traceback_text: Optional[str] = None,
    async_dispatch: bool = True,
    bypass_cooldown: bool = False,
) -> Dict[str, Any]:
    """Convenience helper to report unhandled server or process exceptions."""
    tb_final = traceback_text or "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    return AlertService.send_incident_alert(
        incident_type="APP_CRASH",
        component=component,
        error_summary=f"{type(exc).__name__}: {exc}",
        traceback_text=tb_final,
        endpoint=endpoint,
        async_dispatch=async_dispatch,
        bypass_cooldown=bypass_cooldown,
    )


class DatabaseHealthMonitor:
    """
    Periodic background health watchdog that monitors database connectivity and
    triggers alerts on state transitions (`healthy -> down` and `down -> healthy`).
    """

    def __init__(self):
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._primary_was_healthy: Optional[bool] = None
        self._employee_was_healthy: Optional[bool] = None

    def check_once(self) -> Dict[str, Any]:
        """
        Executes a single health probe against primary DB (and optional employee DB),
        updating transition tracking and dispatching outage/recovery emails when state changes.
        """
        from app.database.engine import (
            check_oracle_health,
            check_mysql_health,
            check_mssql_health,
            connection_url,
            is_sqlite,
            _mask_connection_url,
        )

        primary_label = "SQLite (Primary DB)" if is_sqlite else "Oracle Database (Primary DB)"
        masked_primary = _mask_connection_url(connection_url)
        primary_ok = check_oracle_health()

        if not primary_ok:
            if self._primary_was_healthy is not False:
                notify_db_down(
                    component=primary_label,
                    error="Health check failed: primary database is unreachable.",
                    db_target=masked_primary,
                )
        elif self._primary_was_healthy is False:
            notify_db_recovered(component=primary_label, db_target=masked_primary)

        self._primary_was_healthy = primary_ok

        employee_ok = None
        if getattr(config, "ALERT_MONITOR_EMPLOYEE_DB", False):
            emp_type = getattr(config, "EMPLOYEE_DB_TYPE", "mysql").lower()
            if emp_type == "mssql":
                employee_ok = check_mssql_health()
                emp_label = "MSSQL (Employee Directory)"
                emp_url = _mask_connection_url(getattr(config, "MSSQL_CONNECTION_STRING", ""))
            else:
                employee_ok = check_mysql_health()
                emp_label = "MySQL (Employee Directory)"
                emp_url = _mask_connection_url(getattr(config, "MYSQL_CONNECTION_STRING", ""))

            if not employee_ok and self._employee_was_healthy is not False:
                notify_db_down(
                    component=emp_label,
                    error=f"Health check failed: {emp_label} is unreachable.",
                    db_target=emp_url,
                )
            elif employee_ok and self._employee_was_healthy is False:
                notify_db_recovered(component=emp_label, db_target=emp_url)

            self._employee_was_healthy = employee_ok

        return {"primaryHealthy": primary_ok, "employeeHealthy": employee_ok}

    def start(self, interval_seconds: Optional[int] = None) -> None:
        """Starts the background DB watchdog thread if not already running."""
        if self._thread is not None and self._thread.is_alive():
            return
        poll_interval = max(5, int(interval_seconds or getattr(config, "ALERT_DB_POLL_INTERVAL_SECONDS", 60)))
        self._stop_event.clear()

        def _loop():
            while not self._stop_event.wait(poll_interval):
                try:
                    self.check_once()
                except Exception as exc:
                    logger.warning(f"Watchdog probe error: {exc}")

        self._thread = threading.Thread(target=_loop, name="db-health-watchdog", daemon=True)
        self._thread.start()
        logger.info(f"Started DB health watchdog (interval={poll_interval}s).")

    def stop(self) -> None:
        """Signals the background DB watchdog thread to stop cleanly on shutdown."""
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)


db_health_monitor = DatabaseHealthMonitor()


_HOOKS_INSTALLED = False


def install_process_crash_hooks() -> None:
    """
    Registers global `sys.excepthook` and `threading.excepthook` handlers so uncaught
    process-level or background-thread crashes dispatch synchronous incident alerts.
    """
    global _HOOKS_INSTALLED
    if _HOOKS_INSTALLED:
        return
    _HOOKS_INSTALLED = True

    orig_sys_hook: Callable = sys.excepthook
    orig_thread_hook: Optional[Callable] = getattr(threading, "excepthook", None)

    def _sys_crash_hook(exc_type, exc_value, exc_tb):
        if not issubclass(exc_type, KeyboardInterrupt):
            tb_str = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
            if is_database_exception(exc_value):
                notify_db_down("Primary Database (Fatal)", exc_value, traceback_text=tb_str, async_dispatch=False)
            else:
                notify_app_crash(exc_value, component="Python Main Process", traceback_text=tb_str, async_dispatch=False)
        orig_sys_hook(exc_type, exc_value, exc_tb)

    def _thread_crash_hook(args):
        tb_str = "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback))
        thread_name = getattr(args.thread, "name", "worker-thread")
        if is_database_exception(args.exc_value):
            notify_db_down(f"Database ({thread_name})", args.exc_value, traceback_text=tb_str, async_dispatch=False)
        else:
            notify_app_crash(args.exc_value, component=f"Background Thread ({thread_name})", traceback_text=tb_str, async_dispatch=False)
        if orig_thread_hook:
            orig_thread_hook(args)

    sys.excepthook = _sys_crash_hook
    if hasattr(threading, "excepthook"):
        threading.excepthook = _thread_crash_hook
