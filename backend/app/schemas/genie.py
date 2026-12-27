from pydantic import (
    BaseModel,
    Field,
    StrictBool
)


class GenieSessionResponse(BaseModel):

    session_id: str

    message: str


class GenieChatRequest(BaseModel):

    session_id: str = Field(
        min_length=1
    )

    message: str = Field(
        min_length=1,
        max_length=4000
    )


class GenieConfirmationRequest(BaseModel):

    session_id: str = Field(
        min_length=1
    )

    interrupt_id: str = Field(
        min_length=1
    )

    approved: StrictBool