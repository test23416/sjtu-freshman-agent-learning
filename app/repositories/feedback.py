from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Feedback


def create_feedback(
    db: Session,
    *,
    user_id: int | None,
    session_id: str | None,
    rating: int,
    comment: str | None = None,
) -> Feedback:
    feedback = Feedback(
        user_id=user_id,
        session_id=session_id,
        rating=rating,
        comment=comment,
    )
    db.add(feedback)
    db.flush()
    return feedback
