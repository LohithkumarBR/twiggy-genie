import uuid
import secrets
import hashlib

from fastapi import HTTPException

from sqlalchemy.exc import IntegrityError

from backend.app.models import User

from backend.app.core.security import (
    hash_password,
    verify_password
)

from backend.app.services.guardrail_service import (
    normalize_allergens
)


def issue_token(user):

    token = secrets.token_urlsafe(32)

    user.token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    return token


def token_response(user, token):

    return {
        "user_id": user.id,
        "token": token,
        "access_token": token,
        "token_type": "bearer"
    }


def signup(db, request):

    email = str(request.email).lower().strip()

    existing = db.query(User).filter(
        User.email == email
    ).first()

    if existing:

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    user = User(
        id=str(uuid.uuid4()),
        name=request.name.strip(),
        email=email,
        password_hash=hash_password(
            request.password
        ),
        diet=request.diet,
        allergens=sorted(
            normalize_allergens(request.allergens)
        ),
        city=request.city.strip(),
        budget=request.budget
    )

    token = issue_token(user)

    try:

        db.add(user)

        db.commit()

        db.refresh(user)

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Account already exists"
        )

    return token_response(user, token)


def login(db, request):

    email = str(request.email).lower().strip()

    user = db.query(User).filter(
        User.email == email
    ).with_for_update().first()

    if (
        not user
        or not user.password_hash
        or not verify_password(
            request.password,
            user.password_hash
        )
    ):

        db.rollback()

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = issue_token(user)

    db.commit()

    return token_response(user, token)


def get_account_profile(user):

    return {
        "user_id": user.id,
        "name": user.name,
        "email": user.email,
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget,
        "address": user.address,
        "latitude": user.latitude,
        "longitude": user.longitude
    }


def update_address(db, user, request):

    user.address = request.address.strip()

    user.latitude = request.latitude

    user.longitude = request.longitude

    db.commit()

    db.refresh(user)

    return get_account_profile(user)