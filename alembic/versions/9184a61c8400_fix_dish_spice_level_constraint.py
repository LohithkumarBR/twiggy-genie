"""fix dish spice level constraint

Revision ID: 9184a61c8400
Revises: e2873f3c81f2
Create Date: 2026-12-27 21:27:14.542053

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9184a61c8400'
down_revision: Union[str, Sequence[str], None] = 'e2873f3c81f2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.drop_constraint(
        "check_dish_spice_level",
        "dishes",
        type_="check"
    )

    op.create_check_constraint(
        "check_dish_spice_level",
        "dishes",
        "spice_level >= 0 AND spice_level <= 5"
    )


def downgrade():
    op.drop_constraint(
        "check_dish_spice_level",
        "dishes",
        type_="check"
    )

    op.create_check_constraint(
        "check_dish_spice_level",
        "dishes",
        "spice_level >= 1 AND spice_level <= 5"
    )