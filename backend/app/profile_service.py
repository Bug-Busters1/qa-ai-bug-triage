import sqlite3
import time
from typing import Any


ALLOWED_LANGUAGES = {"en", "ar"}


class ProfileError(Exception):
    def __init__(self, message: str, code: str = "PROFILE_ERROR", status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class ProfileService:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _now_iso(self) -> str:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(int(time.time())))

    def _ensure_profile_row(self, conn: sqlite3.Connection, user_id: int, role: str) -> None:
        role_defaults = {
            "QA": ("QA Engineer", "Quality Assurance"),
            "TRIAGER": ("Bug Triager", "Quality Assurance"),
            "DEVELOPER": ("Software Developer", "Engineering"),
            "ADMIN": ("Project Admin", "Administration"),
        }
        job_title, department = role_defaults.get(str(role).upper(), ("Team Member", "General"))
        conn.execute(
            """
            INSERT OR IGNORE INTO user_profiles (
                user_id, avatar_url, job_title, department, bio, timezone, preferred_language, email_notifications, updated_at
            )
            VALUES (?, NULL, ?, ?, NULL, 'Africa/Cairo', 'en', 1, ?)
            """,
            (int(user_id), job_title, department, self._now_iso()),
        )

    def _fetch_full_profile(self, conn: sqlite3.Connection, user_id: int) -> dict[str, Any]:
        row = conn.execute(
            """
            SELECT
                u.id AS user_id,
                u.full_name,
                u.email,
                u.role,
                u.is_active,
                u.last_login_at,
                u.created_at,
                up.id AS profile_id,
                up.avatar_url,
                up.job_title,
                up.department,
                up.bio,
                up.timezone,
                up.preferred_language,
                up.email_notifications,
                up.updated_at AS profile_updated_at
            FROM users u
            LEFT JOIN user_profiles up ON up.user_id = u.id
            WHERE u.id = ?
            LIMIT 1
            """,
            (int(user_id),),
        ).fetchone()

        if not row:
            raise ProfileError("User not found", code="USER_NOT_FOUND", status_code=404)

        return dict(row)

    def get_profile(self, user_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            user_row = conn.execute(
                "SELECT id, role FROM users WHERE id = ? LIMIT 1",
                (int(user_id),),
            ).fetchone()
            if not user_row:
                raise ProfileError("User not found", code="USER_NOT_FOUND", status_code=404)

            self._ensure_profile_row(conn=conn, user_id=int(user_row["id"]), role=str(user_row["role"]))
            return self._fetch_full_profile(conn=conn, user_id=int(user_id))

    def update_profile(self, target_user_id: int, updates: dict[str, Any]) -> dict[str, Any]:
        allowed_user_fields = {"full_name"}
        allowed_profile_fields = {
            "avatar_url",
            "job_title",
            "department",
            "bio",
            "timezone",
            "preferred_language",
            "email_notifications",
        }

        provided_keys = {k for k, v in updates.items() if v is not None}
        unknown_keys = provided_keys - (allowed_user_fields | allowed_profile_fields)
        if unknown_keys:
            raise ProfileError(
                f"Unsupported profile fields: {', '.join(sorted(unknown_keys))}",
                code="INVALID_PROFILE_FIELDS",
                status_code=400,
            )

        now_str = self._now_iso()
        user_set_clauses: list[str] = []
        user_params: list[Any] = []

        if "full_name" in provided_keys:
            cleaned_name = str(updates["full_name"]).strip()
            if len(cleaned_name) < 2:
                raise ProfileError("Full name must be at least 2 characters", code="INVALID_NAME", status_code=400)
            user_set_clauses.append("full_name = ?")
            user_params.append(cleaned_name)

        profile_set_clauses: list[str] = []
        profile_params: list[Any] = []

        if "avatar_url" in provided_keys:
            cleaned_avatar = str(updates["avatar_url"]).strip()
            profile_set_clauses.append("avatar_url = ?")
            profile_params.append(cleaned_avatar if cleaned_avatar else None)

        if "job_title" in provided_keys:
            cleaned_title = str(updates["job_title"]).strip()
            if len(cleaned_title) > 120:
                raise ProfileError("Job title is too long", code="INVALID_JOB_TITLE", status_code=400)
            profile_set_clauses.append("job_title = ?")
            profile_params.append(cleaned_title if cleaned_title else None)

        if "department" in provided_keys:
            cleaned_dept = str(updates["department"]).strip()
            if len(cleaned_dept) > 120:
                raise ProfileError("Department is too long", code="INVALID_DEPARTMENT", status_code=400)
            profile_set_clauses.append("department = ?")
            profile_params.append(cleaned_dept if cleaned_dept else None)

        if "bio" in provided_keys:
            cleaned_bio = str(updates["bio"]).strip()
            if len(cleaned_bio) > 500:
                raise ProfileError("Bio must be 500 characters or fewer", code="INVALID_BIO", status_code=400)
            profile_set_clauses.append("bio = ?")
            profile_params.append(cleaned_bio if cleaned_bio else None)

        if "timezone" in provided_keys:
            cleaned_tz = str(updates["timezone"]).strip()
            if not cleaned_tz or len(cleaned_tz) > 64:
                raise ProfileError("Invalid timezone", code="INVALID_TIMEZONE", status_code=400)
            profile_set_clauses.append("timezone = ?")
            profile_params.append(cleaned_tz)

        if "preferred_language" in provided_keys:
            cleaned_lang = str(updates["preferred_language"]).strip().lower()
            if cleaned_lang not in ALLOWED_LANGUAGES:
                raise ProfileError("Preferred language must be 'en' or 'ar'", code="INVALID_LANGUAGE", status_code=400)
            profile_set_clauses.append("preferred_language = ?")
            profile_params.append(cleaned_lang)

        if "email_notifications" in provided_keys:
            notif_val = int(bool(updates["email_notifications"]))
            profile_set_clauses.append("email_notifications = ?")
            profile_params.append(notif_val)

        with self._connect() as conn:
            user_row = conn.execute(
                "SELECT id, role FROM users WHERE id = ? LIMIT 1",
                (int(target_user_id),),
            ).fetchone()
            if not user_row:
                raise ProfileError("User not found", code="USER_NOT_FOUND", status_code=404)

            self._ensure_profile_row(conn=conn, user_id=int(user_row["id"]), role=str(user_row["role"]))

            if user_set_clauses:
                user_set_clauses.append("updated_at = ?")
                user_params.append(now_str)
                user_params.append(int(target_user_id))
                conn.execute(
                    f"UPDATE users SET {', '.join(user_set_clauses)} WHERE id = ?",
                    user_params,
                )

            if profile_set_clauses:
                profile_set_clauses.append("updated_at = ?")
                profile_params.append(now_str)
                profile_params.append(int(target_user_id))
                conn.execute(
                    f"UPDATE user_profiles SET {', '.join(profile_set_clauses)} WHERE user_id = ?",
                    profile_params,
                )
            else:
                conn.execute(
                    "UPDATE user_profiles SET updated_at = ? WHERE user_id = ?",
                    (now_str, int(target_user_id)),
                )

            return self._fetch_full_profile(conn=conn, user_id=int(target_user_id))
