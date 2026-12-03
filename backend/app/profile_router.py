import os
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Path, status
from pydantic import BaseModel, Field

from auth_router import DEFAULT_DB_PATH, get_current_active_user
from profile_service import ProfileError, ProfileService
from rbac_dependencies import require_roles


router = APIRouter(prefix="/profile", tags=["Profiles"])


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    avatar_url: str | None = Field(default=None, max_length=500)
    job_title: str | None = Field(default=None, max_length=120)
    department: str | None = Field(default=None, max_length=120)
    bio: str | None = Field(default=None, max_length=500)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    preferred_language: Literal["en", "ar"] | None = None
    email_notifications: bool | None = None


def get_profile_service() -> ProfileService:
    resolved_db = os.getenv("SQLITE_DB_PATH", DEFAULT_DB_PATH)
    return ProfileService(db_path=resolved_db)


@router.get("/me", status_code=status.HTTP_200_OK)
def get_my_profile(
    current_user: dict = Depends(get_current_active_user),
    profile_service: ProfileService = Depends(get_profile_service),
) -> dict:
    try:
        profile = profile_service.get_profile(user_id=int(current_user["id"]))
        return {"profile": profile}
    except ProfileError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.patch("/me", status_code=status.HTTP_200_OK)
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_active_user),
    profile_service: ProfileService = Depends(get_profile_service),
) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    try:
        profile = profile_service.update_profile(
            target_user_id=int(current_user["id"]),
            updates=updates,
        )
        return {"profile": profile}
    except ProfileError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.get("/{user_id}", status_code=status.HTTP_200_OK)
def get_user_profile_by_id(
    user_id: int = Path(..., ge=1),
    current_user: dict = Depends(get_current_active_user),
    profile_service: ProfileService = Depends(get_profile_service),
) -> dict:
    requester_id = int(current_user["id"])
    requester_role = str(current_user.get("role") or "").strip().upper()

    if requester_id != int(user_id) and requester_role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "You can only view your own profile unless you are ADMIN"},
        )

    try:
        profile = profile_service.get_profile(user_id=int(user_id))
        return {"profile": profile}
    except ProfileError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.patch("/{user_id}", status_code=status.HTTP_200_OK)
def admin_update_user_profile(
    payload: ProfileUpdateRequest,
    user_id: int = Path(..., ge=1),
    _admin_user: dict = Depends(require_roles("ADMIN")),
    profile_service: ProfileService = Depends(get_profile_service),
) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    try:
        profile = profile_service.update_profile(
            target_user_id=int(user_id),
            updates=updates,
        )
        return {"profile": profile}
    except ProfileError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
