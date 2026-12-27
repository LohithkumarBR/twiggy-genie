from pydantic import (
    BaseModel,
    EmailStr,
    Field
)

from backend.app.schemas.auth import (
    UserProfileRequest
)


class SignupRequest(UserProfileRequest):

    name: str = Field(
        min_length=2,
        max_length=100
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )


class LoginRequest(BaseModel):

    email: EmailStr

    password: str = Field(
        min_length=1,
        max_length=128
    )


class AddressRequest(BaseModel):

    address: str = Field(
        min_length=5,
        max_length=500
    )

    latitude: float = Field(
        ge=-90,
        le=90
    )

    longitude: float = Field(
        ge=-180,
        le=180
    )


class AccountResponse(BaseModel):

    user_id: str

    name: str | None

    email: str | None

    diet: str

    allergens: list[str]

    city: str

    budget: int

    address: str | None

    latitude: float | None

    longitude: float | None