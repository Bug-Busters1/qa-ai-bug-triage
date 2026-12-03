import sqlite3
from typing import Any


ROLE_FALLBACK_PERMISSIONS: dict[str, set[str]] = {
    "QA": {"bugs:create", "bugs:read", "tests:manage"},
    "TRIAGER": {"bugs:create", "bugs:read", "bugs:update", "triage:review"},
    "DEVELOPER": {"bugs:read", "bugs:update"},
    "ADMIN": {"bugs:create", "bugs:read", "bugs:update", "triage:review", "tests:manage", "users:manage"},
}


class RBACError(Exception):
    def __init__(self, message: str, code: str = "FORBIDDEN", status_code: int = 403) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class RBACService:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def get_user_permissions(self, user_id: int, role_code: str | None = None) -> set[str]:
        normalized_role = (role_code or "").strip().upper()
        permissions: set[str] = set()

        with self._connect() as conn:
            if not normalized_role:
                user_row = conn.execute(
                    "SELECT role, is_active FROM users WHERE id = ?",
                    (int(user_id),),
                ).fetchone()
                if not user_row or not int(user_row["is_active"]):
                    raise RBACError("User account is inactive or missing", code="USER_INACTIVE", status_code=403)
                normalized_role = str(user_row["role"]).strip().upper()

            rows = conn.execute(
                """
                SELECT p.code
                FROM roles r
                JOIN role_permissions rp ON rp.role_id = r.id
                JOIN permissions p ON p.id = rp.permission_id
                WHERE upper(r.code) = ?
                """,
                (normalized_role,),
            ).fetchall()

            for row in rows:
                if row["code"]:
                    permissions.add(str(row["code"]).strip())

        if not permissions and normalized_role in ROLE_FALLBACK_PERMISSIONS:
            permissions.update(ROLE_FALLBACK_PERMISSIONS[normalized_role])

        return permissions

    def has_role(self, user: dict[str, Any], allowed_roles: set[str] | list[str] | tuple[str, ...]) -> bool:
        user_role = str(user.get("role") or "").strip().upper()
        normalized_allowed = {str(r).strip().upper() for r in allowed_roles}
        return bool(user_role and user_role in normalized_allowed)

    def ensure_roles(self, user: dict[str, Any], allowed_roles: set[str] | list[str] | tuple[str, ...]) -> None:
        if not self.has_role(user, allowed_roles):
            raise RBACError(
                "You do not have the required role to perform this action",
                code="INSUFFICIENT_ROLE",
                status_code=403,
            )

    def has_permission(self, user: dict[str, Any], permission_code: str) -> bool:
        user_id = int(user["id"])
        role_code = str(user.get("role") or "").strip().upper()
        perms = self.get_user_permissions(user_id=user_id, role_code=role_code)
        return permission_code.strip() in perms

    def ensure_permission(self, user: dict[str, Any], permission_code: str) -> None:
        if not self.has_permission(user, permission_code):
            raise RBACError(
                f"Missing required permission: {permission_code}",
                code="MISSING_PERMISSION",
                status_code=403,
            )

    def ensure_project_access(
        self,
        user: dict[str, Any],
        project_id: int,
        allowed_project_roles: set[str] | list[str] | tuple[str, ...] | None = None,
    ) -> dict[str, Any]:
        global_role = str(user.get("role") or "").strip().upper()
        if global_role == "ADMIN":
            return {"project_id": int(project_id), "user_id": int(user["id"]), "project_role": "ADMIN"}

        with self._connect() as conn:
            member = conn.execute(
                """
                SELECT project_id, user_id, role_in_project
                FROM project_members
                WHERE project_id = ? AND user_id = ?
                LIMIT 1
                """,
                (int(project_id), int(user["id"])),
            ).fetchone()

        if not member:
            raise RBACError(
                "You are not a member of this project",
                code="PROJECT_ACCESS_DENIED",
                status_code=403,
            )

        member_role = str(member["role_in_project"] or "").strip().upper()
        if allowed_project_roles:
            allowed_set = {str(r).strip().upper() for r in allowed_project_roles}
            if member_role not in allowed_set:
                raise RBACError(
                    "Your role within this project cannot perform this action",
                    code="PROJECT_ROLE_FORBIDDEN",
                    status_code=403,
                )

        return dict(member)
