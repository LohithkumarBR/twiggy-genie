from sqlalchemy import (
    String,
    Float,
    Boolean,
    Integer,
    CheckConstraint
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base


class Restaurant(Base):

    __tablename__ = "restaurants"

    __table_args__ = (
        CheckConstraint(
            "rating >= 0 AND rating <= 5",
            name="check_restaurant_rating"
        ),
        CheckConstraint(
            "price_band >= 1 AND price_band <= 4",
            name="check_restaurant_price_band"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(10),
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )

    cuisine: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )

    description: Mapped[str] = mapped_column(
        String,
        nullable=True
    )

    lat: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    lng: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    rating: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    open_hours: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    is_open: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    price_band: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # Relationship with dishes
    dishes = relationship(
        "Dish",
        back_populates="restaurant"
    )