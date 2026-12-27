from pydantic import BaseModel, Field, ConfigDict
from typing import Literal


class UserProfileRequest(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    budget: int = Field(gt=0)


class UserTokenResponse(BaseModel):
    user_id: str
    token: str
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    diet: str
    allergens: list[str]
    city: str
    budget: int