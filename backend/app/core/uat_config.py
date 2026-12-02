"""Loader for UAT/DEV role profiles stored in backend/app/config/uat_users.json."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core import config

logger = logging.getLogger(__name__)

_UAT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "uat_users.json"


def is_uat_enabled() -> bool:
    """Returns True only when running in DEV or UAT mode."""
    return bool(getattr(config, "IS_UAT", False) or getattr(config, "IS_DEV", False))


def load_uat_users() -> List[Dict[str, Any]]:
    """Loads UAT user profiles from uat_users.json when UAT/DEV mode is active."""
    if not is_uat_enabled() or not _UAT_CONFIG_PATH.is_file():
        return []
    try:
        raw = json.loads(_UAT_CONFIG_PATH.read_text(encoding="utf-8"))
        roles = raw.get("roles", [])
        return roles if isinstance(roles, list) else []
    except Exception as exc:
        logger.warning(f"Failed to read UAT config JSON: {exc}")
        return []


def get_uat_user(identifier: Optional[str] = None, role: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Finds a UAT user entry by pfId or role name from uat_users.json."""
    users = load_uat_users()
    if not users:
        return None

    clean_id = str(identifier or "").strip()
    clean_role = str(role or "").strip().upper()
    if clean_role == "ADMIN":
        clean_role = "CO"

    if clean_id:
        for entry in users:
            if str(entry.get("pfId", "")).strip() == clean_id:
                return entry
        upper_id = clean_id.upper()
        if upper_id == "ADMIN":
            upper_id = "CO"
        for entry in users:
            if str(entry.get("role", "")).strip().upper() == upper_id:
                return entry

    if clean_role:
        for entry in users:
            if str(entry.get("role", "")).strip().upper() == clean_role:
                return entry

    return None


def get_uat_roles_summary() -> List[Dict[str, str]]:
    """Returns lightweight role selector options for the login screen in UAT/DEV mode."""
    return [
        {
            "role": str(item.get("role", "")),
            "label": str(item.get("label", item.get("role", ""))),
            "pfId": str(item.get("pfId", "")),
            "color": str(item.get("color", "#004990")),
            "title": str(item.get("title", item.get("name", ""))),
        }
        for item in load_uat_users()
        if item.get("showInQuickSelect", True) is not False
    ]
