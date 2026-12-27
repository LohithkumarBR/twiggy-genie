from sqlalchemy import (
    String,
    Integer,
    Float,
    Boolean,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.dialects.postgresql import ARRAY

from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base


class Dish(Base):

    __tablename__ = "dishes"

    __table_args__ = (
        CheckConstraint(
            "veg_type IN ('veg', 'egg', 'nonveg')",
            name="check_dish_veg_type"
        ),
        CheckConstraint(
            "spice_level >= 0 AND spice_level <= 5",
            name="check_dish_spice_level"
        ),
        CheckConstraint(
            "price > 0",
            name="check_dish_price"
        ),
        CheckConstraint(
            "rating >= 0 AND rating <= 5",
            name="check_dish_rating"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(10),
        primary_key=True
    )

    restaurant_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("restaurants.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    veg_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True
    )

    jain_friendly: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True
    )

    spice_level: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    allergens: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        default=list,
        nullable=False
    )

    price: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True
    )

    prep_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    rating: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    # Relationship with restaurant
    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )