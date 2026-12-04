import sqlite3
import time
from typing import Any

from auth_security import (
    AuthTokenError,
    decode_and_verify_jwt,
    hash_password,
    hash_token_value,
    issue_token_pair,
    verify_password,
)
from token_store import TokenStore


ALLOWED_ROLES = {"QA", "TRIAGER", "DEVELOPER", "ADMIN"}


class AuthError(Exception):
    def __init__(self, message: str, code: str = "AUTH_ERROR", status_code: int = 401) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class AuthService:
    def __init__(
        self,
        db_path: str,
        secret_key: str | None = None,
        access_ttl_seconds: int | None = None,
        refresh_ttl_seconds: int | None = None,
    ) -> None:
        self.db_path = db_path
        self.secret_key = secret_key
        self.access_ttl_seconds = access_ttl_seconds
        self.refresh_ttl_seconds = refresh_ttl_seconds
        self.token_store = TokenStore(db_path=db_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _now_iso(self) -> str:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(int(time.time())))

    def _ensure_default_profile(self, conn: sqlite3.Connection, user_id: int, role: str) -> None:
        role_titles = {
            "QA": ("QA Engineer", "Quality Assurance"),
            "TRIAGER": ("Bug Triager", "Quality Assurance"),
            "DEVELOPER": ("Software Developer", "Engineering"),
            "ADMIN": ("Project Admin", "Administration"),
        }
        job_title, department = role_titles.get(role, ("Team Member", "General"))
        conn.execute(
            """
            INSERT OR IGNORE INTO user_profiles (
                user_id, avatar_url, job_title, department, bio, timezone, preferred_language, email_notifications
            )
            VALUES (?, NULL, ?, ?, NULL, 'Africa/Cairo', 'en', 1)
            """,
            (int(user_id), job_title, department),
        )

    def register(
        self,
        full_name: str,
        email: str,
        password: str,
        role: str = "QA",
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        cleaned_name = (full_name or "").strip()
        cleaned_email = (email or "").strip().lower()
        normalized_role = (role or "QA").strip().upper()

        if len(cleaned_name) < 2:
            raise AuthError("Full name must be at least 2 characters", code="INVALID_NAME", status_code=400)
        if "@" not in cleaned_email or "." not in cleaned_email.split("@")[-1]:
            raise AuthError("Valid email address is required", code="INVALID_EMAIL", status_code=400)
        if normalized_role not in ALLOWED_ROLES:
            raise AuthError("Invalid role specified", code="INVALID_ROLE", status_code=400)

        try:
            password_hash = hash_password(password)
        except ValueError as exc:
            raise AuthError(str(exc), code="WEAK_PASSWORD", status_code=400) from exc

        now_str = self._now_iso()

        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE lower(email) = ?",
                (cleaned_email,),
            ).fetchone()
            if existing:
                raise AuthError("Email is already registered", code="EMAIL_EXISTS", status_code=409)

            cur = conn.execute(
                """
                INSERT INTO users (full_name, email, role, password_hash, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?)
                """,
                (cleaned_name, cleaned_email, normalized_role, password_hash, now_str, now_str),
            )
            user_id = int(cur.lastrowid)
            self._ensure_default_profile(conn=conn, user_id=user_id, role=normalized_role)

            tokens = issue_token_pair(
                user_id=user_id,
                email=cleaned_email,
                role=normalized_role,
                secret_key=self.secret_key,
                access_ttl_seconds=self.access_ttl_seconds,
                refresh_ttl_seconds=self.refresh_ttl_seconds,
            )

            self.token_store.save_refresh_token(
                user_id=user_id,
                token_jti=tokens["refresh_jti"],
                token_hash=tokens["refresh_token_hash"],
                expires_in_seconds=tokens["refresh_expires_in"],
                user_agent=user_agent,
                ip_address=ip_address,
                conn=conn,
            )

            conn.execute(
                "UPDATE users SET last_login_at = ?, updated_at = ? WHERE id = ?",
                (now_str, now_str, user_id),
            )

            user_row = conn.execute(
                "SELECT id, full_name, email, role, is_active, last_login_at, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()

        return {
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "token_type": tokens["token_type"],
            "expires_in": tokens["expires_in"],
            "user": dict(user_row),
        }

    def login(
        self,
        email: str,
        password: str,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        cleaned_email = (email or "").strip().lower()
        if not cleaned_email or not password:
            raise AuthError("Email and password are required", code="MISSING_CREDENTIALS", status_code=400)

        with self._connect() as conn:
            user = conn.execute(
                "SELECT id, full_name, email, role, password_hash, is_active, created_at FROM users WHERE lower(email) = ?",
                (cleaned_email,),
            ).fetchone()

            if not user:
                raise AuthError("Invalid email or password", code="INVALID_CREDENTIALS", status_code=401)

            if not int(user["is_active"]):
                raise AuthError("Account is inactive", code="ACCOUNT_INACTIVE", status_code=403)

            if not verify_password(password, user["password_hash"]):
                raise AuthError("Invalid email or password", code="INVALID_CREDENTIALS", status_code=401)

            user_id = int(user["id"])
            role = str(user["role"])
            self._ensure_default_profile(conn=conn, user_id=user_id, role=role)

            tokens = issue_token_pair(
                user_id=user_id,
                email=str(user["email"]),
                role=role,
                secret_key=self.secret_key,
                access_ttl_seconds=self.access_ttl_seconds,
                refresh_ttl_seconds=self.refresh_ttl_seconds,
            )

            self.token_store.save_refresh_token(
                user_id=user_id,
                token_jti=tokens["refresh_jti"],
                token_hash=tokens["refresh_token_hash"],
                expires_in_seconds=tokens["refresh_expires_in"],
                user_agent=user_agent,
                ip_address=ip_address,
                conn=conn,
            )

            now_str = self._now_iso()
            conn.execute(
                "UPDATE users SET last_login_at = ?, updated_at = ? WHERE id = ?",
                (now_str, now_str, user_id),
            )

            updated_user = conn.execute(
                "SELECT id, full_name, email, role, is_active, last_login_at, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()

        return {
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "token_type": tokens["token_type"],
            "expires_in": tokens["expires_in"],
            "user": dict(updated_user),
        }

    def refresh(
        self,
        refresh_token: str,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        try:
            claims = decode_and_verify_jwt(
                refresh_token,
                expected_type="refresh",
                secret_key=self.secret_key,
            )
        except AuthTokenError as exc:
            raise AuthError(str(exc), code="INVALID_REFRESH_TOKEN", status_code=401) from exc

        jti = claims.get("jti")
        user_id_raw = claims.get("user_id")
        if not jti or user_id_raw is None:
            raise AuthError("Malformed refresh token claims", code="INVALID_REFRESH_TOKEN", status_code=401)

        user_id = int(user_id_raw)
        incoming_hash = hash_token_value(refresh_token)

        with self._connect() as conn:
            stored = self.token_store.get_active_token_by_jti(token_jti=str(jti), conn=conn)
            if not stored or stored["token_hash"] != incoming_hash:
                raise AuthError("Refresh token is revoked or invalid", code="REFRESH_TOKEN_REVOKED", status_code=401)

            user = conn.execute(
                "SELECT id, full_name, email, role, is_active FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if not user or not int(user["is_active"]):
                raise AuthError("User account not found or inactive", code="ACCOUNT_INACTIVE", status_code=403)

            self.token_store.revoke_token_by_jti(token_jti=str(jti), conn=conn)

            tokens = issue_token_pair(
                user_id=user_id,
                email=str(user["email"]),
                role=str(user["role"]),
                secret_key=self.secret_key,
                access_ttl_seconds=self.access_ttl_seconds,
                refresh_ttl_seconds=self.refresh_ttl_seconds,
            )

            self.token_store.save_refresh_token(
                user_id=user_id,
                token_jti=tokens["refresh_jti"],
                token_hash=tokens["refresh_token_hash"],
                expires_in_seconds=tokens["refresh_expires_in"],
                user_agent=user_agent,
                ip_address=ip_address,
                conn=conn,
            )

        return {
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "token_type": tokens["token_type"],
            "expires_in": tokens["expires_in"],
        }

    def logout(self, refresh_token: str) -> dict[str, Any]:
        try:
            claims = decode_and_verify_jwt(
                refresh_token,
                expected_type="refresh",
                secret_key=self.secret_key,
                leeway_seconds=30,
            )
        except AuthTokenError as exc:
            raise AuthError(str(exc), code="INVALID_REFRESH_TOKEN", status_code=401) from exc

        jti = claims.get("jti")
        if not jti:
            raise AuthError("Token missing session identifier", code="INVALID_REFRESH_TOKEN", status_code=401)

        revoked = self.token_store.revoke_token_by_jti(token_jti=str(jti))
        return {"revoked": revoked, "message": "Logged out successfully"}

    def logout_all(self, access_token: str) -> dict[str, Any]:
        claims = self.verify_access_token(access_token)
        user_id = int(claims["user_id"])
        count = self.token_store.revoke_all_user_tokens(user_id=user_id)
        return {"revoked_sessions": count, "message": "All sessions terminated"}

    def verify_access_token(self, access_token: str) -> dict[str, Any]:
        try:
            return decode_and_verify_jwt(
                access_token,
                expected_type="access",
                secret_key=self.secret_key,
            )
        except AuthTokenError as exc:
            raise AuthError(str(exc), code="INVALID_ACCESS_TOKEN", status_code=401) from exc

    def get_current_user(self, access_token: str) -> dict[str, Any]:
        claims = self.verify_access_token(access_token)
        user_id_raw = claims.get("user_id")
        if user_id_raw is None:
            raise AuthError("Invalid token subject", code="INVALID_ACCESS_TOKEN", status_code=401)

        with self._connect() as conn:
            user = conn.execute(
                "SELECT id, full_name, email, role, is_active, last_login_at, created_at FROM users WHERE id = ?",
                (int(user_id_raw),),
            ).fetchone()
            if not user or not int(user["is_active"]):
                raise AuthError("User account not found or inactive", code="ACCOUNT_INACTIVE", status_code=401)
            return dict(user)
