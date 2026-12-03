import os
from typing import Callable

from fastapi import Depends, HTTPException, Path, status

from auth_router import DEFAULT_DB_PATH, get_current_active_user
from rbac_service import RBACError, RBACService


def get_rbac_service(db_path: str | None = None) -> RBACService:
    resolved_db = db_path or os.getenv("SQLITE_DB_PATH", DEFAULT_DB_PATH)
    return RBACService(db_path=resolved_db)


def require_roles(*allowed_roles: str) -> Callable:
    normalized_roles = [str(r).strip().upper() for r in allowed_roles if str(r).strip()]

    def _dependency(
        current_user: dict = Depends(get_current_active_user),
        rbac_service: RBACService = Depends(get_rbac_service),
    ) -> dict:
        try:
            rbac_service.ensure_roles(current_user, normalized_roles)
            return current_user
        except RBACError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail={"code": exc.code, "message": exc.message},
            ) from exc

    return _dependency


def require_permission(permission_code: str) -> Callable:
    normalized_perm = str(permission_code).strip()

    def _dependency(
        current_user: dict = Depends(get_current_active_user),
        rbac_service: RBACService = Depends(get_rbac_service),
    ) -> dict:
        try:
            rbac_service.ensure_permission(current_user, normalized_perm)
            return current_user
        except RBACError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail={"code": exc.code, "message": exc.message},
            ) from exc

    return _dependency


def require_project_member(*allowed_project_roles: str) -> Callable:
    normalized_proj_roles = [str(r).strip().upper() for r in allowed_proj_roles if str(r).strip()]

    def _dependency(
        project_id: int = Path(..., ge=1),
        current_user: dict = Depends(get_current_active_user),
        rbac_service: RBACService = Depends(get_rbac_service),
    ) -> dict:
        try:
            member_info = rbac_service.ensure_project_access(
                user=current_user,
                project_id=project_id,
                allowed_project_roles=normalized_proj_roles or None,
            )
            return {**current_user, "project_access": member_info}
        except RBACError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail={"code": exc.code, "message": exc.message},
            ) from exc

    return _dependency
