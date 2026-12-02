"""
Central Bank of India - Payment Aggregator & RFQ Portal (PAPG)
End-to-End API Request & Response Encryption Middleware (AES-256-GCM)

Automatically intercepts:
1. Incoming encrypted request payloads -> Decrypts before route handlers execute.
2. Outgoing response payloads -> Encrypts before returning to client.
"""

import json
import logging
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from starlette.types import Message

from app.core.encryption import encrypt_data, decrypt_data, CIPHER_PREFIX
from app.core import config

logger = logging.getLogger(__name__)

# Paths that must never be encrypted (docs, static files, health checks, raw crypto sandbox, file uploads & downloads)
EXEMPT_PATHS = (
    "/docs",
    "/redoc",
    "/openapi.json",
    "/health",
    "/api/health",
    "/api/system/db-status",
    "/api/crypto/",
    "/static",
    "/assets",
    "/fonts",
    "/dist",
    "/favicon.ico",
    "/robots.txt",
    "/api/files/upload",
    "/api/files/download",
    "/api/files/delete",
    "/api/files",
    "/api/annexures/upload",
    "/api/annexures/download",
    "/api/annexures/download-all",
)


class EndToEndCryptoMiddleware(BaseHTTPMiddleware):
    """
    FastAPI / Starlette Middleware providing transparent AES-256-GCM payload encryption
    and decryption for all API requests and responses (identical pipeline in UAT & PROD).
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Intercepts each HTTP request/response cycle:
        1. Skips exempt paths (docs, health checks, crypto sandbox, file uploads/downloads).
        2. Decrypts encrypted `{ "data": "<base64>" }` payloads before routing; enforces
           encryption when `E2E_PAYLOAD_ENCRYPTION_FORCE` is active.
        3. Re-wraps JSON responses from `/api/*` into minimal `{ "data": "<base64>", "status": <code> }`.
        """
        path = request.url.path

        # Check if path is exempt from payload encryption
        is_exempt = any(path == p or path.startswith(p if p.endswith("/") else p + "/") for p in EXEMPT_PATHS)
        if is_exempt:
            return await call_next(request)

        # Bypass multipart/form-data and binary streaming uploads
        content_type = request.headers.get("content-type", "").lower()
        if (
            "multipart/form-data" in content_type
            or "application/octet-stream" in content_type
            or "image/" in content_type
            or "application/pdf" in content_type
        ):
            return await call_next(request)

        # Flag indicating whether the outgoing JSON response should be encrypted
        should_encrypt_response = False

        # Request headers signaling client encryption capability
        req_enc_header = request.headers.get("x-encrypted-payload", "").lower() in ("true", "1", "yes")
        accept_enc_header = "aes256gcm" in request.headers.get("accept-encryption", "").lower()
        encryption_enabled = getattr(config, "E2E_PAYLOAD_ENCRYPTION_ENABLED", False)
        forced_global = getattr(config, "E2E_PAYLOAD_ENCRYPTION_FORCE", False)

        # Enable response encryption consistently across both UAT & PROD when enabled
        if encryption_enabled and (req_enc_header or forced_global or accept_enc_header):
            should_encrypt_response = True

        # ─────────────────────────────────────────────────────────────────────
        # 1. INCOMING REQUEST DECRYPTION INTERCEPTION
        # ─────────────────────────────────────────────────────────────────────
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            try:
                raw_body = await request.body()
                if raw_body:
                    try:
                        body_str = raw_body.decode("utf-8").strip()
                    except UnicodeDecodeError:
                        # Raw binary file upload or non-text payload
                        return await call_next(request)

                    decrypted_str = None

                    # Case A: Body starts directly with the CIPHER_PREFIX (e.g. "enc:aes256gcm:...")
                    if body_str.startswith(CIPHER_PREFIX) or body_str.startswith('"enc:aes256gcm:'):
                        clean_cipher = body_str.strip('"')
                        decrypted_str = decrypt_data(clean_cipher)
                        if encryption_enabled:
                            should_encrypt_response = True

                    # Case B: Body is a JSON object containing an encrypted field
                    elif body_str.startswith("{") and body_str.endswith("}"):
                        try:
                            json_obj = json.loads(body_str)
                        except Exception:
                            json_obj = None

                        if isinstance(json_obj, dict):
                            cipher_val = (
                                json_obj.get("data")
                                or json_obj.get("encrypted_data")
                                or json_obj.get("payload")
                                or json_obj.get("ciphertext")
                            )
                            is_explicit_cipher = (
                                isinstance(cipher_val, str)
                                and (
                                    cipher_val.startswith(CIPHER_PREFIX)
                                    or req_enc_header
                                    or forced_global
                                )
                            )
                            if is_explicit_cipher:
                                decrypted_str = decrypt_data(cipher_val)
                                if encryption_enabled:
                                    should_encrypt_response = True

                    # If request had X-Encrypted-Payload header and wasn't decrypted by JSON/prefix check
                    if decrypted_str is None and req_enc_header and body_str and (encryption_enabled or forced_global):
                        decrypted_str = decrypt_data(body_str)
                        if encryption_enabled:
                            should_encrypt_response = True

                    # If payload was decrypted, replace the request body for downstream route handlers
                    if decrypted_str is not None:
                        new_bytes = decrypted_str.encode("utf-8")
                        request._body = new_bytes

                        async def receive_decrypted() -> Message:
                            return {"type": "http.request", "body": new_bytes, "more_body": False}

                        request._receive = receive_decrypted
                    elif forced_global and body_str and not content_type.startswith("multipart/form-data"):
                        return JSONResponse(
                            status_code=400,
                            content={
                                "statusCode": 400,
                                "status": "error",
                                "error_code": "ENCRYPTION_REQUIRED",
                                "message": "All API payloads must be encrypted.",
                                "data": None,
                            },
                        )
            except Exception as exc:
                logger.error(f"[CRYPTO MIDDLEWARE] Decryption error on {request.method} {path}: {exc}")
                return JSONResponse(
                    status_code=400,
                    content={
                        "statusCode": 400,
                        "status": "error",
                        "error_code": "DECRYPTION_FAILED",
                        "message": f"Malformed or tampered encrypted payload: {str(exc)}",
                        "data": None,
                    },
                )

        # ─────────────────────────────────────────────────────────────────────
        # 2. EXECUTE ROUTE HANDLER
        # ─────────────────────────────────────────────────────────────────────
        response = await call_next(request)

        # ─────────────────────────────────────────────────────────────────────
        # 3. OUTGOING RESPONSE ENCRYPTION INTERCEPTION
        # ─────────────────────────────────────────────────────────────────────
        resp_content_type = response.headers.get("content-type", "").lower()
        is_json_response = "application/json" in resp_content_type
        if should_encrypt_response and path.startswith("/api") and is_json_response:
            resp_body = []
            try:
                resp_body = [section async for section in response.body_iterator]
                raw_response_bytes = b"".join(resp_body)
                if not raw_response_bytes:
                    async def _empty_iter():
                        return
                        yield b""
                    response.body_iterator = _empty_iter()
                    return response

                raw_response_str = raw_response_bytes.decode("utf-8")
                encrypted_ciphertext = encrypt_data(raw_response_str, include_prefix=False)

                payload_wrapper = {
                    "data": encrypted_ciphertext,
                    "status": response.status_code,
                }

                encrypted_json_bytes = json.dumps(payload_wrapper).encode("utf-8")

                headers = {
                    k: v
                    for k, v in response.headers.items()
                    if k.lower() not in ("content-length", "content-type")
                }
                headers["x-encrypted-payload"] = "true"

                return Response(
                    content=encrypted_json_bytes,
                    status_code=response.status_code,
                    headers=headers,
                    media_type="application/json",
                )
            except Exception as exc:
                logger.error(f"[CRYPTO MIDDLEWARE] Response encryption error: {exc}")
                async def _fallback_iter():
                    for chunk in resp_body:
                        yield chunk
                response.body_iterator = _fallback_iter()
                return response

        return response
