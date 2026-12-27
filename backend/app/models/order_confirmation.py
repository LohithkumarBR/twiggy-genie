from uuid import uuid4

from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    DateTime,
    JSON
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.base import Base


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    confirmation_id: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid4())
    )

    cart_snapshot: Mapped[dict] = mapped_column(
        JSON,
        nullable=False
    )

    total_amount: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    expires_at: Mapped[object] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    used: Mapped[bool] = mapped_column(
        default=False,
        nullable=False
    )