from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ChatMessageRecord, ChatSession, utcnow


def create_session(db: Session, user_id: int, title: str | None = None) -> ChatSession:
    session = ChatSession(user_id=user_id, title=title or "新对话")
    db.add(session)
    db.flush()
    return session


def get_session_for_user(db: Session, user_id: int, session_id: str) -> ChatSession | None:
    return db.scalar(
        select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
        )
    )


def ensure_session(
    db: Session,
    user_id: int,
    session_id: str | None = None,
    title: str | None = None,
) -> ChatSession:
    if session_id:
        session = get_session_for_user(db, user_id, session_id)
        if session:
            return session

    return create_session(db, user_id, title=title)


def list_sessions(db: Session, user_id: int) -> list[ChatSession]:
    return list(
        db.scalars(
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(ChatSession.updated_at.desc())
        )
    )


def add_message(
    db: Session,
    session_id: str,
    role: str,
    content: str,
    *,
    sources: list[dict[str, Any]] | None = None,
    cards: list[dict[str, Any]] | None = None,
    used_llm: bool | None = None,
) -> ChatMessageRecord:
    message = ChatMessageRecord(
        session_id=session_id,
        role=role,
        content=content,
        sources=sources,
        cards=cards,
        used_llm=used_llm,
    )
    db.add(message)
    session = db.get(ChatSession, session_id)
    if session:
        session.updated_at = utcnow()
    db.flush()
    return message


def list_messages(db: Session, user_id: int, session_id: str) -> list[ChatMessageRecord] | None:
    if not get_session_for_user(db, user_id, session_id):
        return None

    return list(
        db.scalars(
            select(ChatMessageRecord)
            .where(ChatMessageRecord.session_id == session_id)
            .order_by(ChatMessageRecord.created_at.asc())
        )
    )


def delete_session_for_user(db: Session, user_id: int, session_id: str) -> bool:
    session = get_session_for_user(db, user_id, session_id)
    if not session:
        return False
    db.delete(session)
    db.flush()
    return True


def serialize_session(session: ChatSession) -> dict[str, Any]:
    return {
        "id": session.id,
        "title": session.title,
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
    }


def serialize_message(message: ChatMessageRecord) -> dict[str, Any]:
    return {
        "id": message.id,
        "session_id": message.session_id,
        "role": message.role,
        "content": message.content,
        "sources": message.sources or [],
        "cards": message.cards or [],
        "used_llm": message.used_llm,
        "created_at": message.created_at.isoformat(),
    }
