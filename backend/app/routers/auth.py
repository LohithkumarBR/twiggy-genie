from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.schemas.auth import (
    UserProfileRequest,
    UserTokenResponse
)
from backend.app.services.auth_service import create_user_with_token

from backend.app.schemas.auth import UserResponse
from backend.app.core.dependencies import get_current_user

from backend.app.models import User

router = APIRouter(
    prefix="/api/eval",
    tags=["Authentication"]
)


@router.post("/token", response_model=UserTokenResponse)
def create_user_token(
    profile: UserProfileRequest,
    db: Session = Depends(get_db)
):
    user, access_token = create_user_with_token(
        db=db,
        diet=profile.diet,
        allergens=profile.allergens,
        city=profile.city,
        budget=profile.budget
    )

    return UserTokenResponse(
        user_id=user.id,
        token=access_token,
        access_token=access_token
    )

@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user