"""
Central Bank of India - Payment Aggregator Portal
Email Dispatch Service (Passwordless Bank SMTP Relay + Inline CBI Logo + Per-Flow Controls)
"""

import logging
import smtplib
import ssl
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Union

from app.core import config
from app.services.email_templates import (
    embed_logo_for_browser_preview,
    get_cbi_logo_bytes,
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
        # 1. Build alternative text/html body
        body_alt = MIMEMultipart("alternative")
        if text_content:
            body_alt.attach(MIMEText(text_content, "plain", "utf-8"))
        if html_content:
            body_alt.attach(MIMEText(html_content, "html", "utf-8"))

        # 2. Wrap in multipart/related if inline CBI logo CID is referenced
        logo_bytes = get_cbi_logo_bytes() if (html_content and "cid:cbi_logo" in html_content) else b""
        if logo_bytes:
            body_container: MIMEMultipart = MIMEMultipart("related")
            body_container.attach(body_alt)
            logo_img = MIMEImage(logo_bytes, _subtype="png")
            logo_img.add_header("Content-ID", "<cbi_logo>")
            logo_img.add_header("Content-Disposition", "inline", filename="centralbanklogo.png")
            body_container.attach(logo_img)
        else:
            body_container = body_alt

        # 3. Wrap in multipart/mixed if file attachments are provided
        if attachments:
            msg = MIMEMultipart("mixed")
            msg.attach(body_container)
            for att in attachments:
                att_name = att.get("filename", "document.docx")
                att_bytes = att.get("content", b"")
                part = MIMEApplication(att_bytes, Name=att_name)
                part["Content-Disposition"] = f'attachment; filename="{att_name}"'
                msg.attach(part)
        else:
            msg = body_container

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
            f"(Sender={from_email}, Auth=Disabled/Direct Relay, TLS={'Enabled' if (use_tls or port in (465, 587)) else 'Plain'})..."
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
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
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

        resolved_from_email = (from_email or getattr(config, "SMTP_FROM_EMAIL", "") or "paws_notifiy@centralbankofindia.org.in").strip()
        resolved_from_name = (from_name or getattr(config, "SMTP_FROM_NAME", "") or "Central Bank of India - Payment Aggregator Portal").strip()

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

        # Always save single latest HTML preview (with embedded base64 logo for browser view)
        try:
            preview_dir = Path(__file__).resolve().parents[2] / "sent_emails"
            preview_dir.mkdir(parents=True, exist_ok=True)
            latest_file = preview_dir / "latest_email_preview.html"
            browser_html = embed_logo_for_browser_preview(html_content or f"<pre>{text_content}</pre>")
            with open(latest_file, "w", encoding="utf-8") as f:
                f.write(f"<!-- FROM: {resolved_from_name} <{resolved_from_email}> | TO: {', '.join(recipients)} | SUBJECT: {subject} -->\n")
                f.write(browser_html)
            logger.info(f"[EMAIL PREVIEW] Email captured to: {latest_file} (From: {resolved_from_email} | To: {recipients})")
        except Exception as save_err:
            logger.debug(f"Could not write preview file: {save_err}")

        # Explicit mock toggle via ENABLE_MAIL / EMAIL_ENABLED = False
        if not config.EMAIL_ENABLED:
            logger.info(
                f"[MOCK EMAIL] EMAIL_ENABLED=False. Email skipped SMTP for {recipients} | "
                f"From: {resolved_from_email} | Subject: '{subject}' | Attachments: {len(attachments or [])}"
            )
            return {"success": True, "mocked": True, "host": None, "error": None}

        smtp_host = (getattr(config, "SMTP_HOST", "") or "").strip()
        fallback_host = (getattr(config, "SMTP_FALLBACK_HOST", "") or "").strip()
        smtp_port = int(getattr(config, "SMTP_PORT", 25) or 25)
        use_tls = bool(getattr(config, "SMTP_USE_TLS", False))
        tls_verify = bool(getattr(config, "SMTP_TLS_VERIFY", False))
        timeout = int(getattr(config, "SMTP_TIMEOUT", 15) or 15)

        hosts_to_try: List[str] = []
        for h in (smtp_host, fallback_host):
            if h and h not in hosts_to_try:
                hosts_to_try.append(h)

        if not hosts_to_try:
            msg_err = "SMTP_HOST is not configured in backend/.env."
            logger.error(f"[EMAIL ERROR] {msg_err}")
            return {"success": False, "mocked": False, "host": None, "error": msg_err}

        msg = cls._build_mime_message(
            from_name=resolved_from_name,
            from_email=resolved_from_email,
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
                    from_email=resolved_from_email,
                    all_recipients=all_recipients,
                    msg=msg,
                    use_tls=use_tls,
                    tls_verify=tls_verify,
                    timeout=timeout,
                )
                logger.info(
                    f"[SUCCESS] Email dispatched via SMTP relay ({target_host}:{smtp_port}) "
                    f"From: {resolved_from_email} -> To: {recipients} | Subject: '{subject}'"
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
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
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
            from_email=from_email,
            from_name=from_name,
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
        is_resend: bool = False,
    ) -> bool:
        """
        Dispatches quotation request notification email to a specific Payment Aggregator,
        respecting ENABLE_RFQ_MAIL / ENABLE_RFQ_RESEND_MAIL in backend/.env.
        """
        flag_name = "ENABLE_RFQ_RESEND_MAIL" if is_resend else "ENABLE_RFQ_MAIL"
        if not getattr(config, flag_name, True):
            logger.info(f"[EMAIL DISABLED BY ENV] {flag_name}=False. Skipping RFQ email to '{aggregator_name}'.")
            return False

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
            from_email=getattr(config, "MAIL_RFQ_FROM_EMAIL", config.SMTP_FROM_EMAIL),
            from_name=getattr(config, "MAIL_RFQ_FROM_NAME", config.SMTP_FROM_NAME),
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
        Dispatches Quote Accepted / PO Award email to the finalized payment aggregator,
        respecting ENABLE_QUOTE_ACCEPTED_MAIL in backend/.env.
        """
        if not getattr(config, "ENABLE_QUOTE_ACCEPTED_MAIL", True):
            logger.info(f"[EMAIL DISABLED BY ENV] ENABLE_QUOTE_ACCEPTED_MAIL=False. Skipping PO Award email to '{aggregator_name}'.")
            return False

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
            from_email=getattr(config, "MAIL_OUTCOME_FROM_EMAIL", config.SMTP_FROM_EMAIL),
            from_name=getattr(config, "MAIL_OUTCOME_FROM_NAME", config.SMTP_FROM_NAME),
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
        Dispatches Quote Rejected / non-selection notification email to competing aggregators,
        respecting ENABLE_QUOTE_REJECTED_MAIL in backend/.env.
        """
        if not getattr(config, "ENABLE_QUOTE_REJECTED_MAIL", True):
            logger.info(f"[EMAIL DISABLED BY ENV] ENABLE_QUOTE_REJECTED_MAIL=False. Skipping rejection email to '{aggregator_name}'.")
            return False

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
            from_email=getattr(config, "MAIL_OUTCOME_FROM_EMAIL", config.SMTP_FROM_EMAIL),
            from_name=getattr(config, "MAIL_OUTCOME_FROM_NAME", config.SMTP_FROM_NAME),
        )

    @classmethod
    def send_aggregator_onboarding_email(
        cls,
        aggregator_name: str,
        contact_person: Optional[str],
        email: Union[str, List[str]],
        temp_password: str,
        portal_url: Optional[str] = None,
        is_reset: bool = False,
    ) -> bool:
        """
        Dispatches account onboarding / reset credentials email to a Payment Aggregator,
        respecting ENABLE_AGGREGATOR_ONBOARDING_MAIL / ENABLE_AGGREGATOR_RESET_CREDENTIALS_MAIL.
        """
        flag_name = "ENABLE_AGGREGATOR_RESET_CREDENTIALS_MAIL" if is_reset else "ENABLE_AGGREGATOR_ONBOARDING_MAIL"
        if not getattr(config, flag_name, True):
            logger.info(f"[EMAIL DISABLED BY ENV] {flag_name}=False. Skipping credentials email for '{aggregator_name}'.")
            return False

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
            from_email=getattr(config, "MAIL_ONBOARDING_FROM_EMAIL", config.SMTP_FROM_EMAIL),
            from_name=getattr(config, "MAIL_ONBOARDING_FROM_NAME", config.SMTP_FROM_NAME),
        )

    @classmethod
    def send_password_reset_confirmation_email(
        cls,
        aggregator_name: str,
        contact_person: Optional[str],
        email: str,
    ) -> bool:
        """
        Dispatches security notification confirming password update,
        respecting ENABLE_AGGREGATOR_PASSWORD_CHANGED_MAIL.
        """
        if not getattr(config, "ENABLE_AGGREGATOR_PASSWORD_CHANGED_MAIL", True):
            logger.info(f"[EMAIL DISABLED BY ENV] ENABLE_AGGREGATOR_PASSWORD_CHANGED_MAIL=False. Skipping confirmation for '{aggregator_name}'.")
            return False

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
            from_email=config.SMTP_FROM_EMAIL,
            from_name=config.SMTP_FROM_NAME,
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
        Dispatches acknowledgement email to the aggregator confirming quote submission,
        respecting ENABLE_QUOTE_SUBMITTED_ACK_MAIL.
        """
        if not getattr(config, "ENABLE_QUOTE_SUBMITTED_ACK_MAIL", True):
            logger.info(f"[EMAIL DISABLED BY ENV] ENABLE_QUOTE_SUBMITTED_ACK_MAIL=False. Skipping submission ack for '{aggregator_name}'.")
            return False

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
            from_email=config.SMTP_FROM_EMAIL,
            from_name=config.SMTP_FROM_NAME,
        )
