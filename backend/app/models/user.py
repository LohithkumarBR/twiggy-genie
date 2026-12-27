from uuid import uuid4

from sqlalchemy import String, Integer, CheckConstraint, Float
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    token_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False
    )

    diet: Mapped[str] = mapped_column(String(20), nullable=False)
    allergens: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        default=list,
        nullable=False
    )
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    budget: Mapped[int] = mapped_column(Integer, nullable=False)

    cart_items = relationship(
        "CartItem",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "diet IN ('veg', 'jain', 'eggetarian', 'nonveg')",
            name="check_user_diet"
        ),
        CheckConstraint("budget > 0", name="check_user_budget"),
    )
    
    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        nullable=True
    )

    name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    address: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )