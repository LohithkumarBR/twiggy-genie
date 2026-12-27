from sqlalchemy.orm import Session

from backend.app.models import User
from backend.app.core.security import (
    generate_access_token,
    hash_access_token
)


def create_user_with_token(
    db: Session,
    diet: str,
    allergens: list[str],
    city: str,
    budget: int
):
    # Generate original access token
    access_token = generate_access_token()

    # Hash the token before storing it
    token_hash = hash_access_token(access_token)

    # Create user
    user = User(
        token_hash=token_hash,
        diet=diet,
        allergens=[item.strip().lower() for item in allergens],
        city=city.strip(),
        budget=budget
    )

    # Save user in database
    db.add(user)
    db.commit()
    db.refresh(user)

    return user, access_token