from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base


class CartItem(Base):
    __tablename__ = "cart_items"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dish_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("dishes.id", ondelete="RESTRICT"),
        nullable=False
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1
    )

    user = relationship("User", back_populates="cart_items")
    dish = relationship("Dish")

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "dish_id",
            name="unique_user_cart_dish"
        ),
        CheckConstraint("quantity > 0", name="check_cart_quantity"),
    )