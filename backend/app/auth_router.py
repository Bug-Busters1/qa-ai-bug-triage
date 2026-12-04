import os
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field

from auth_service import AuthError, AuthService


DEFAULT_DB_PATH = os.getenv("SQLITE_DB_PATH", "qa_triage.db")

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="QA")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


def get_auth_service() -> AuthService:
    return AuthService(db_path=DEFAULT_DB_PATH)


def _extract_bearer_token(
    credentials: HTTPAuthorizationCredentials | None,
    authorization_header: str | None,
) -> str:
    if credentials and credentials.scheme.lower() == "bearer" and credentials.credentials:
        return credentials.credentials.strip()
    if authorization_header and authorization_header.lower().startswith("bearer "):
        token = authorization_header[7:].strip()
        if token:
            return token
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "MISSING_TOKEN", "message": "Bearer access token is required"},
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_active_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    authorization: str | None = Header(default=None),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    token = _extract_bearer_token(credentials, authorization)
    try:
        user = auth_service.get_current_user(token)
        request.state.current_user = user
        request.state.access_token = token
        return user
    except AuthError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_endpoint(
    payload: RegisterRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    try:
        return auth_service.register(
            full_name=payload.full_name,
            email=str(payload.email),
            password=payload.password,
            role=payload.role,
            user_agent=request.headers.get("user-agent"),
            ip_address=request.client.host if request.client else None,
        )
    except AuthError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post("/login", status_code=status.HTTP_200_OK)
def login_endpoint(
    payload: LoginRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    try:
        return auth_service.login(
            email=str(payload.email),
            password=payload.password,
            user_agent=request.headers.get("user-agent"),
            ip_address=request.client.host if request.client else None,
        )
    except AuthError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post("/refresh", status_code=status.HTTP_200_OK)
def refresh_endpoint(
    payload: RefreshRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    try:
        return auth_service.refresh(
            refresh_token=payload.refresh_token,
            user_agent=request.headers.get("user-agent"),
            ip_address=request.client.host if request.client else None,
        )
    except AuthError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout_endpoint(
    payload: LogoutRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    try:
        return auth_service.logout(refresh_token=payload.refresh_token)
    except AuthError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post("/logout-all", status_code=status.HTTP_200_OK)
def logout_all_endpoint(
    request: Request,
    current_user: dict = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    token = getattr(request.state, "access_token", "")
    try:
        return auth_service.logout_all(access_token=token)
    except AuthError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.get("/me", status_code=status.HTTP_200_OK)
def me_endpoint(current_user: dict = Depends(get_current_active_user)) -> dict:
    return {"user": current_user}
