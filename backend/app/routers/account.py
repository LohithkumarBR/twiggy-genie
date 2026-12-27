from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from backend.app.database.connection import get_db

from backend.app.core.dependencies import (
    get_current_user
)

from backend.app.models import User

from backend.app.schemas.account import (
    SignupRequest,
    LoginRequest,
    AddressRequest,
    AccountResponse
)

from backend.app.schemas.auth import (
    UserTokenResponse
)

from backend.app.services.account_service import (
    signup,
    login,
    get_account_profile,
    update_address
)


router = APIRouter(
    prefix="/api/auth",
    tags=["User Accounts"]
)


@router.post(
    "/signup",
    response_model=UserTokenResponse,
    status_code=201
)
def signup_user(
    request: SignupRequest,
    db: Session = Depends(get_db)
):

    return signup(db, request)


@router.post(
    "/login",
    response_model=UserTokenResponse
)
def login_user(
    request: LoginRequest,
    db: Session = Depends(get_db)
):

    return login(db, request)


@router.get(
    "/profile",
    response_model=AccountResponse
)
def profile(
    current_user: User = Depends(get_current_user)
):

    return get_account_profile(current_user)


@router.put(
    "/address",
    response_model=AccountResponse
)
def save_address(
    request: AddressRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return update_address(
        db,
        current_user,
        request
    )