import base64
from typing import Any, Optional


def decode_base64(data: str) -> str:
    # Decode from base64
    decoded_bytes = base64.b64decode(data)
    # Convert bytes to string (utf-8) after decoding
    return decoded_bytes.decode('utf-8')


def normalize_mobile_no(value: Any) -> Optional[int]:
    """Converts mobile/phone input strings or numbers into a clean integer or None."""
    if value is None:
        return None
    cleaned = str(value).replace("-", "").replace(" ", "").replace("+", "").strip()
    return int(cleaned) if cleaned.isdigit() else None


def get_user_identifier(user: Any, default: str = "CBI Admin") -> str:
    """Extracts a display/audit identifier consistently from a resolved user object."""
    if not user:
        return default
    return str(
        getattr(user, "EmployeeId", None)
        or getattr(user, "id", None)
        or getattr(user, "username", None)
        or default
    )

