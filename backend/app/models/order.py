from uuid import uuid4

from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base
from datetime import datetime, timezone
from sqlalchemy import DateTime
from sqlalchemy import func
from sqlalchemy import Float


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    total_amount: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="placed"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        server_default=func.now()
    )

    eta_minutes: Mapped[int] = mapped_column(
        Integer,
        default=30,
        server_default="30",
        nullable=False
    )

    distance_km: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "total_amount > 0",
            name="check_order_total"
        ),
        CheckConstraint(
            "status IN ("
            "'placed', "
            "'accepted', "
            "'preparing', "
            "'out_for_delivery', "
            "'delivered', "
            "'cancelled'"
            ")",
            name="check_order_status"
        )
    )