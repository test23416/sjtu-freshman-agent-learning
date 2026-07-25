from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User, UserProfile, utcnow


def get_or_create_user(db: Session, user_key: str) -> User:
    user = db.scalar(select(User).where(User.user_key == user_key))
    now = utcnow()
    if user:
        user.last_seen_at = now
        db.flush()
        return user

    user = User(user_key=user_key, created_at=now, last_seen_at=now)
    db.add(user)
    db.flush()
    return user


def get_profile(db: Session, user_id: int) -> UserProfile | None:
    return db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))


def upsert_profile(
    db: Session,
    user_id: int,
    *,
    campus: str | None = None,
    grade: str | None = None,
    major: str | None = None,
    role: str | None = None,
) -> UserProfile:
    profile = get_profile(db, user_id)
    if not profile:
        profile = UserProfile(user_id=user_id)
        db.add(profile)

    profile.campus = campus
    profile.grade = grade
    profile.major = major
    profile.role = role or "unknown"
    profile.updated_at = utcnow()
    db.flush()
    return profile
