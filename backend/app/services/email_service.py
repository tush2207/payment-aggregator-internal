"""
Central Bank of India - Payment Aggregator Portal
Email Dispatch Service (Passwordless Bank SMTP Relay)
"""

import logging
import smtplib
import ssl
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Union

from app.core import config
from app.services.email_templates import (
    render_aggregator_onboarding_email,
    render_password_reset_confirmation_email,
    render_po_issuance_email,
    render_quote_regret_email,
    render_quote_request_email,
    render_quote_submitted_confirmation_email,
)

logger = logging.getLogger("email_service")
logger.setLevel(logging.INFO)
if not logger.handlers:
    ch = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [EmailService] %(message)s")
    ch.setFormatter(formatter)
    logger.addHandler(ch)


def snapshot_application(application: Any) -> Optional[SimpleNamespace]:
    """
    Creates a detached, plain-Python snapshot of an ApplicationsInDB ORM instance
    so background email tasks never fail with SQLAlchemy DetachedInstanceError
    after the request session commits and closes.
    """
    if application is None:
        return None
    if isinstance(application, SimpleNamespace):
        return application
    fields = (
        "applicationId",
        "customerName",
        "category",
        "businessCategory",
        "avgTransactionSize",
        "avgTransactionYearly",
        "totalAnnualTransaction",
        "isNegotiationRequested",
        "negotiationRemarks",
        "currentQuoteVersion",
        "endDate",
    )
    return SimpleNamespace(**{f: getattr(application, f, None) for f in fields})


def snapshot_projections(projections: Optional[Any]) -> List[Dict[str, Any]]:
    """
    Converts ORM ProjectionDetailsInDB rows into plain dicts safe for use in
    background tasks after the DB session has closed.
    """
    if not projections:
        return []
    result: List[Dict[str, Any]] = []
    for p in projections:
        if isinstance(p, dict):
            result.append(dict(p))
        else:
            result.append({
                "isIB": getattr(p, "isIB", False),
                "transactionType": getattr(p, "transactionType", ""),
                "transactionCount": getattr(p, "transactionCount", ""),
                "transactionValue": getattr(p, "transactionValue", ""),
                "aggregateAmount": getattr(p, "aggregateAmount", ""),
                "estimatedTransactions": getattr(p, "estimatedTransactions", ""),
            })
    return result


class EmailService:
    @staticmethod
    def _build_ssl_context(verify_tls: bool) -> ssl.SSLContext:
        if verify_tls:
            return ssl.create_default_context()
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

    @staticmethod
    def _build_mime_message(
        from_name: str,
        from_email: str,
        recipients: List[str],
        cc_list: List[str],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> MIMEMultipart:
        if attachments:
            msg = MIMEMultipart("mixed")
            body_part = MIMEMultipart("alternative")
            if text_content:
                body_part.attach(MIMEText(text_content, "plain", "utf-8"))
            if html_content:
                body_part.attach(MIMEText(html_content, "html", "utf-8"))
            msg.attach(body_part)

            for att in attachments:
                att_name = att.get("filename", "document.docx")
                att_bytes = att.get("content", b"")
                part = MIMEApplication(att_bytes, Name=att_name)
                part["Content-Disposition"] = f'attachment; filename="{att_name}"'
                msg.attach(part)
        else:
            msg = MIMEMultipart("alternative")
            if text_content:
                msg.attach(MIMEText(text_content, "plain", "utf-8"))
            if html_content:
                msg.attach(MIMEText(html_content, "html", "utf-8"))

        msg["Subject"] = subject
        msg["From"] = formataddr((from_name, from_email))
        msg["To"] = ", ".join(recipients)
        if cc_list:
            msg["Cc"] = ", ".join(cc_list)
        return msg

    @classmethod
    def _dispatch_via_host(
        cls,
        target_host: str,
        target_port: int,
        from_email: str,
        all_recipients: List[str],
        msg: MIMEMultipart,
        use_tls: bool,
        tls_verify: bool,
        timeout: int,
    ) -> None:
        """
        Dispatches email via passwordless Bank SMTP relay (no AUTH / password).
        """
        port = int(target_port)
        logger.info(
            f"Connecting to SMTP relay {target_host}:{port} "
            f"(Auth=Disabled/Direct Relay, TLS={'Enabled' if (use_tls or port in (465, 587)) else 'Plain'})..."
        )

        # Implicit SSL/TLS (port 465)
        if port == 465:
            context = cls._build_ssl_context(tls_verify)
            with smtplib.SMTP_SSL(target_host, port, context=context, timeout=timeout) as server:
                refused = server.sendmail(from_email, all_recipients, msg.as_string())
                if refused:
                    logger.warning(f"[SMTP PARTIAL REFUSAL] Refused recipients on {target_host}:{port}: {refused}")
            return

        # Standard SMTP (port 25 direct relay, or port 587 / explicit STARTTLS)
        should_starttls = bool(use_tls or port == 587)
        if should_starttls:
            try:
                with smtplib.SMTP(target_host, port, timeout=timeout) as server:
                    server.ehlo_or_helo_if_needed()
                    if server.has_extn("starttls"):
                        context = cls._build_ssl_context(tls_verify)
                        server.starttls(context=context)
                        server.ehlo_or_helo_if_needed()
                    refused = server.sendmail(from_email, all_recipients, msg.as_string())
                    if refused:
                        logger.warning(f"[SMTP PARTIAL REFUSAL] Refused recipients on {target_host}:{port}: {refused}")
                return
            except Exception as tls_err:
                if port == 587:
                    raise
                logger.warning(
                    f"STARTTLS failed on {target_host}:{port} ({tls_err}); "
                    "retrying with a fresh plain SMTP relay connection..."
                )

        with smtplib.SMTP(target_host, port, timeout=timeout) as server:
            server.ehlo_or_helo_if_needed()
            refused = server.sendmail(from_email, all_recipients, msg.as_string())
            if refused:
                logger.warning(f"[SMTP PARTIAL REFUSAL] Refused recipients on {target_host}:{port}: {refused}")

    @classmethod
    def send_email_with_status(
        cls,
        to_emails: Union[str, List[str]],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        cc_emails: Optional[Union[str, List[str]]] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Sends an HTML/text email using passwordless Bank SMTP relay settings.
        Returns a structured dict: {"success": bool, "mocked": bool, "host": Optional[str], "error": Optional[str]}.
        """
        if not to_emails:
            logger.warning("No recipient email specified. Skipping email dispatch.")
            return {"success": False, "mocked": False, "host": None, "error": "No recipient email specified."}

        recipients = [to_emails] if isinstance(to_emails, str) else list(to_emails)
        recipients = [e.strip() for e in recipients if e and str(e).strip()]

        cc_list: List[str] = []
        if cc_emails:
            raw_cc = [cc_emails] if isinstance(cc_emails, str) else list(cc_emails)
            cc_list = [e.strip() for e in raw_cc if e and str(e).strip()]

        if not recipients:
            logger.warning("No valid recipient addresses found.")
            return {"success": False, "mocked": False, "host": None, "error": "No valid recipient addresses found."}

        # Optional DEV_EMAIL_OVERRIDE routing for local QA
        dev_override = getattr(config, "DEV_EMAIL_OVERRIDE", False)
        dev_test_mail = getattr(config, "DEV_TEST_EMAIL", "")
        if dev_override and dev_test_mail:
            dev_target = [e.strip() for e in dev_test_mail.split(",") if e.strip()]
            if dev_target:
                orig_recipients_str = ", ".join(recipients)
                logger.info(
                    f"[DEV EMAIL ROUTER] Overriding recipients {recipients} -> {dev_target} (Original: {orig_recipients_str})"
                )
                subject = f"[DEV TEST -> {orig_recipients_str}] {subject}"
                recipients = dev_target
                cc_list = []

        all_recipients = recipients + cc_list

        # Always save single latest HTML preview for inspection
        try:
            preview_dir = Path(__file__).resolve().parents[2] / "sent_emails"
            preview_dir.mkdir(parents=True, exist_ok=True)
            latest_file = preview_dir / "latest_email_preview.html"
            with open(latest_file, "w", encoding="utf-8") as f:
                f.write(f"<!-- TO: {', '.join(recipients)} | SUBJECT: {subject} -->\n")
                f.write(html_content or f"<pre>{text_content}</pre>")
            logger.info(f"[EMAIL PREVIEW] Email captured to: {latest_file} (To: {recipients} | Subject: '{subject}')")
        except Exception as save_err:
            logger.debug(f"Could not write preview file: {save_err}")

        # Explicit mock toggle via ENABLE_MAIL / EMAIL_ENABLED = False
        if not config.EMAIL_ENABLED:
            logger.info(
                f"[MOCK EMAIL] EMAIL_ENABLED=False. Email skipped SMTP for {recipients} | "
                f"Subject: '{subject}' | Attachments: {len(attachments or [])}"
            )
            return {"success": True, "mocked": True, "host": None, "error": None}

        smtp_host = (getattr(config, "SMTP_HOST", "") or "").strip()
        fallback_host = (getattr(config, "SMTP_FALLBACK_HOST", "") or "").strip()
        smtp_port = int(getattr(config, "SMTP_PORT", 25) or 25)
        use_tls = bool(getattr(config, "SMTP_USE_TLS", False))
        tls_verify = bool(getattr(config, "SMTP_TLS_VERIFY", False))
        timeout = int(getattr(config, "SMTP_TIMEOUT", 15) or 15)
        from_email = (getattr(config, "SMTP_FROM_EMAIL", "") or "paws_notifiy@centralbankofindia.org.in").strip()
        from_name = (getattr(config, "SMTP_FROM_NAME", "") or "Central Bank of India - Payment Aggregator Portal").strip()

        hosts_to_try: List[str] = []
        for h in (smtp_host, fallback_host):
            if h and h not in hosts_to_try:
                hosts_to_try.append(h)

        if not hosts_to_try:
            msg_err = "SMTP_HOST is not configured in backend/.env."
            logger.error(f"[EMAIL ERROR] {msg_err}")
            return {"success": False, "mocked": False, "host": None, "error": msg_err}

        msg = cls._build_mime_message(
            from_name=from_name,
            from_email=from_email,
            recipients=recipients,
            cc_list=cc_list,
            subject=subject,
            html_content=html_content,
            text_content=text_content,
            attachments=attachments,
        )

        last_error: Optional[str] = None
        for target_host in hosts_to_try:
            try:
                cls._dispatch_via_host(
                    target_host=target_host,
                    target_port=smtp_port,
                    from_email=from_email,
                    all_recipients=all_recipients,
                    msg=msg,
                    use_tls=use_tls,
                    tls_verify=tls_verify,
                    timeout=timeout,
                )
                logger.info(
                    f"[SUCCESS] Email dispatched via SMTP relay ({target_host}:{smtp_port}) "
                    f"to {recipients} | Subject: '{subject}'"
                )
                return {"success": True, "mocked": False, "host": target_host, "error": None}
            except Exception as err:
                last_error = f"{target_host}:{smtp_port} -> {type(err).__name__}: {err}"
                logger.error(f"[SMTP ERROR] Failed on {last_error}")

        logger.error(
            f"[EMAIL FAILED] Could not dispatch email to {recipients} (Subject: '{subject}') "
            f"via hosts {hosts_to_try}:{smtp_port}. Last error: {last_error}"
        )
        return {"success": False, "mocked": False, "host": None, "error": last_error}

    @classmethod
    def send_email(
        cls,
        to_emails: Union[str, List[str]],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        cc_emails: Optional[Union[str, List[str]]] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        """
        Sends an HTML/text email using configured passwordless SMTP relay settings.
        Returns True on successful SMTP dispatch (or intentional mock mode), False on SMTP failure.
        """
        result = cls.send_email_with_status(
            to_emails=to_emails,
            subject=subject,
            html_content=html_content,
            text_content=text_content,
            cc_emails=cc_emails,
            attachments=attachments,
        )
        return bool(result.get("success"))

    @classmethod
    def send_quote_request_email(
        cls,
        aggregator_name: str,
        aggregator_email: Union[str, List[str]],
        contact_person: Optional[str],
        application: Any,
        end_date_str: Optional[str] = None,
        projections: Optional[Any] = None,
        custom_data: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Dispatches quotation request notification email to a specific Payment Aggregator,
        including merchant summary and payment channel projections.
        """
        if not aggregator_email:
            logger.warning(f"No email address found for aggregator '{aggregator_name}'. Skipping email notification.")
            return False

        if isinstance(aggregator_email, str) and not aggregator_email.strip():
            logger.warning(f"Empty email address found for aggregator '{aggregator_name}'. Skipping email notification.")
            return False

        portal_url = getattr(config, "AGGREGATOR_PORTAL_URL", None) or config.PORTAL_BASE_URL
        rendered = render_quote_request_email(
            aggregator_name=aggregator_name,
            contact_person=contact_person,
            application=application,
            end_date_str=end_date_str,
            portal_url=portal_url,
            projections=projections,
            custom_data=custom_data,
        )

        return cls.send_email(
            to_emails=aggregator_email,
            subject=rendered["subject"],
            html_content=rendered["html_content"],
            text_content=rendered["text_content"],
        )

    @classmethod
    def send_po_issuance_email(
        cls,
        aggregator_name: str,
        aggregator_email: Optional[str],
        contact_person: Optional[str],
        application: Any,
        po_data: Dict[str, Any],
        po_docx_bytes: Optional[bytes] = None,
    ) -> bool:
        """
        Dispatches Purchase Order email to the selected finalized payment aggregator
        upon final approval by Central Office. No file attachment is attached.
        """
        if not aggregator_email or not aggregator_email.strip():
            logger.warning(f"No email address found for aggregator '{aggregator_name}'. Cannot send PO email.")
            return False

        portal_url = getattr(config, "AGGREGATOR_PORTAL_URL", None) or config.PORTAL_BASE_URL
        rendered = render_po_issuance_email(
            aggregator_name=aggregator_name,
            contact_person=contact_person,
            application=application,
            po_data=po_data,
            portal_url=portal_url,
        )

        return cls.send_email(
            to_emails=aggregator_email.strip(),
            subject=rendered["subject"],
            html_content=rendered["html_content"],
            text_content=rendered["text_content"],
            attachments=None,
        )

    @classmethod
    def send_quote_regret_email(
        cls,
        aggregator_name: str,
        aggregator_email: Optional[str],
        contact_person: Optional[str],
        application: Any,
    ) -> bool:
        """
        Dispatches a non-selection / regret notification email to an aggregator
        whose quote was not selected upon Final Approval / PO generation.
        """
        if not aggregator_email or not aggregator_email.strip():
            logger.warning(f"No email address found for non-selected aggregator '{aggregator_name}'. Skipping regret email.")
            return False

        portal_url = getattr(config, "AGGREGATOR_PORTAL_URL", None) or config.PORTAL_BASE_URL
        rendered = render_quote_regret_email(
            aggregator_name=aggregator_name,
            contact_person=contact_person,
            application=application,
            portal_url=portal_url,
        )

        return cls.send_email(
            to_emails=aggregator_email.strip(),
            subject=rendered["subject"],
            html_content=rendered["html_content"],
            text_content=rendered["text_content"],
        )

    @classmethod
    def send_aggregator_onboarding_email(
        cls,
        aggregator_name: str,
        contact_person: Optional[str],
        email: Union[str, List[str]],
        temp_password: str,
        portal_url: Optional[str] = None,
    ) -> bool:
        """
        Dispatches account onboarding credentials email to a newly created aggregator.
        """
        if not email:
            logger.warning(f"No email address found for aggregator '{aggregator_name}'. Skipping onboarding email.")
            return False

        display_email = ", ".join(email) if isinstance(email, list) else str(email).strip()
        portal = portal_url or getattr(config, "AGGREGATOR_PORTAL_URL", "http://localhost:5174")
        rendered = render_aggregator_onboarding_email(
            aggregator_name=aggregator_name,
            contact_person=contact_person,
            email=display_email,
            temp_password=temp_password,
            portal_url=portal,
        )

        return cls.send_email(
            to_emails=email,
            subject=rendered["subject"],
            html_content=rendered["html_content"],
            text_content=rendered["text_content"],
        )

    @classmethod
    def send_password_reset_confirmation_email(
        cls,
        aggregator_name: str,
        contact_person: Optional[str],
        email: str,
    ) -> bool:
        """
        Dispatches security notification confirming that password was reset.
        """
        if not email or not email.strip():
            return False

        rendered = render_password_reset_confirmation_email(
            aggregator_name=aggregator_name,
            contact_person=contact_person,
            email=email.strip(),
        )

        return cls.send_email(
            to_emails=email.strip(),
            subject=rendered["subject"],
            html_content=rendered["html_content"],
            text_content=rendered["text_content"],
        )

    @classmethod
    def send_quote_submitted_confirmation_email(
        cls,
        aggregator_name: str,
        contact_person: Optional[str],
        email: str,
        application: Any,
        sum_of_rate: Optional[float] = None,
    ) -> bool:
        """
        Dispatches acknowledgement email to the aggregator confirming quote submission.
        """
        if not email or not email.strip():
            return False

        rendered = render_quote_submitted_confirmation_email(
            aggregator_name=aggregator_name,
            contact_person=contact_person,
            application=application,
            sum_of_rate=sum_of_rate,
        )

        return cls.send_email(
            to_emails=email.strip(),
            subject=rendered["subject"],
            html_content=rendered["html_content"],
            text_content=rendered["text_content"],
        )
