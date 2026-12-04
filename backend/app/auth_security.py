import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from typing import Any


DEFAULT_SECRET_KEY = "qa-bug-triage-dev-secret-key-change-in-prod"
DEFAULT_ACCESS_TTL_SECONDS = 3600
DEFAULT_REFRESH_TTL_SECONDS = 86400 * 7
DEFAULT_PBKDF2_ITERATIONS = 150_000


class AuthTokenError(Exception):
    pass


def get_secret_key() -> str:
    return os.getenv("JWT_SECRET_KEY", DEFAULT_SECRET_KEY)


def get_access_ttl_seconds() -> int:
    raw = os.getenv("ACCESS_TOKEN_TTL_SECONDS", str(DEFAULT_ACCESS_TTL_SECONDS))
    try:
        value = int(raw)
        return value if value > 0 else DEFAULT_ACCESS_TTL_SECONDS
    except ValueError:
        return DEFAULT_ACCESS_TTL_SECONDS


def get_refresh_ttl_seconds() -> int:
    raw = os.getenv("REFRESH_TOKEN_TTL_SECONDS", str(DEFAULT_REFRESH_TTL_SECONDS))
    try:
        value = int(raw)
        return value if value > 0 else DEFAULT_REFRESH_TTL_SECONDS
    except ValueError:
        return DEFAULT_REFRESH_TTL_SECONDS


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    if not encoded or not isinstance(encoded, str):
        raise AuthTokenError("Malformed token segment")
    padding = "=" * (-len(encoded) % 4)
    try:
        return base64.urlsafe_b64decode((encoded + padding).encode("ascii"))
    except Exception as exc:
        raise AuthTokenError("Invalid base64url segment") from exc


def hash_password(password: str, iterations: int = DEFAULT_PBKDF2_ITERATIONS) -> str:
    if not isinstance(password, str) or len(password) < 6:
        raise ValueError("Password must be at least 6 characters long")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not password or not stored_hash or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$", 3)
    if len(parts) != 4:
        return False
    algo, iter_raw, salt_hex, expected_hex = parts
    if algo != "pbkdf2_sha256":
        return False
    try:
        iterations = int(iter_raw)
        salt = bytes.fromhex(salt_hex)
        expected_bytes = bytes.fromhex(expected_hex)
    except ValueError:
        return False
    computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(computed, expected_bytes)


def hash_token_value(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sign_jwt(claims: dict[str, Any], expires_in_seconds: int, secret_key: str | None = None) -> str:
    key = (secret_key or get_secret_key()).encode("utf-8")
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload: dict[str, Any] = {
        **claims,
        "jti": claims.get("jti") or str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_in_seconds,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(key, signing_input, hashlib.sha256).digest()
    sig_b64 = _b64url_encode(signature)
    return f"{header_b64}.{payload_b64}.{sig_b64}"


def decode_and_verify_jwt(
    token: str,
    expected_type: str | None = None,
    secret_key: str | None = None,
    leeway_seconds: int = 0,
) -> dict[str, Any]:
    if not token or not isinstance(token, str):
        raise AuthTokenError("Token is required")

    parts = token.split(".")
    if len(parts) != 3:
        raise AuthTokenError("Invalid JWT structure")

    header_b64, payload_b64, sig_b64 = parts
    key = (secret_key or get_secret_key()).encode("utf-8")
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(key, signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)

    if not hmac.compare_digest(expected_sig, actual_sig):
        raise AuthTokenError("Invalid JWT signature")

    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise AuthTokenError("Invalid JWT JSON payload") from exc

    if not isinstance(header, dict) or header.get("alg") != "HS256" or header.get("typ") != "JWT":
        raise AuthTokenError("Unsupported JWT header")

    if not isinstance(payload, dict):
        raise AuthTokenError("Invalid JWT claims")

    now = int(time.time())
    exp = payload.get("exp")
    if exp is None:
        raise AuthTokenError("Token missing expiration")
    try:
        exp_int = int(exp)
    except (ValueError, TypeError) as exc:
        raise AuthTokenError("Invalid token expiration") from exc

    if exp_int + max(0, leeway_seconds) < now:
        raise AuthTokenError("Token has expired")

    if expected_type is not None and payload.get("type") != expected_type:
        raise AuthTokenError("Unexpected token type")

    return payload


def issue_token_pair(
    user_id: int,
    email: str,
    role: str,
    secret_key: str | None = None,
    access_ttl_seconds: int | None = None,
    refresh_ttl_seconds: int | None = None,
) -> dict[str, Any]:
    access_ttl = access_ttl_seconds if access_ttl_seconds is not None else get_access_ttl_seconds()
    refresh_ttl = refresh_ttl_seconds if refresh_ttl_seconds is not None else get_refresh_ttl_seconds()

    base_claims = {
        "sub": str(user_id),
        "user_id": int(user_id),
        "email": email,
        "role": role,
    }

    access_jti = str(uuid.uuid4())
    refresh_jti = str(uuid.uuid4())

    access_token = sign_jwt(
        {**base_claims, "jti": access_jti, "type": "access"},
        expires_in_seconds=access_ttl,
        secret_key=secret_key,
    )
    refresh_token = sign_jwt(
        {**base_claims, "jti": refresh_jti, "type": "refresh"},
        expires_in_seconds=refresh_ttl,
        secret_key=secret_key,
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
        "expires_in": access_ttl,
        "refresh_expires_in": refresh_ttl,
        "access_jti": access_jti,
        "refresh_jti": refresh_jti,
        "refresh_token_hash": hash_token_value(refresh_token),
    }
