import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.agent import chat_with_agent
from app.database import SessionLocal, engine, get_db
from app.knowledge_base import search_knowledge
from app.repositories import chats as chat_repo
from app.repositories import checklists as checklist_repo
from app.repositories import feedback as feedback_repo
from app.repositories import users as user_repo
from app.schemas import (
    ChatMessagesResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionSummary,
    ChecklistProgressResponse,
    ChecklistProgressUpdate,
    FeedbackCreate,
    FeedbackResponse,
    ProfileResponse,
    ProfileUpdate,
    SearchRequest,
    SearchResponse,
    SessionCreateRequest,
)
from app.feishu_routes import router as feishu_router
from app.services.identity import get_current_user

router = APIRouter()
router.include_router(feishu_router)
logger = logging.getLogger(__name__)


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/api/db/health")
def database_health():
    try:
        with engine.connect() as connection:
            database_name = connection.exec_driver_sql("SELECT DATABASE()").scalar()
        return {
            "status": "ok",
            "driver": engine.url.drivername,
            "database": database_name,
            "url": engine.url.render_as_string(hide_password=True),
        }
    except Exception:
        logger.exception("数据库健康检查失败")
        return {
            "status": "error",
            "driver": engine.url.drivername,
            "database": engine.url.database,
            "url": engine.url.render_as_string(hide_password=True),
        }


def profile_from_request_profile(profile) -> ProfileUpdate | None:
    if not profile:
        return None

    return ProfileUpdate(
        campus=profile.campus,
        grade=profile.grade,
        major=profile.major,
        role=profile.role if profile.role in {"student", "parent"} else "unknown",
    )


def prepare_chat_persistence(fastapi_request: Request, chat_request: ChatRequest) -> str | None:
    try:
        with SessionLocal() as db:
            user = get_current_user(db, fastapi_request)
            profile = profile_from_request_profile(chat_request.profile)
            if profile:
                user_repo.upsert_profile(
                    db,
                    user.id,
                    campus=profile.campus,
                    grade=profile.grade,
                    major=profile.major,
                    role=profile.role,
                )

            session = chat_repo.ensure_session(
                db,
                user.id,
                session_id=chat_request.session_id,
                title=chat_request.message[:80],
            )
            chat_repo.add_message(db, session.id, "user", chat_request.message)
            db.commit()
            return session.id
    except Exception:
        logger.exception("数据库保存用户消息失败，聊天将降级为无持久化模式")
        return chat_request.session_id


def save_assistant_message(
    fastapi_request: Request,
    chat_request: ChatRequest,
    chat_response: ChatResponse,
) -> None:
    if not chat_response.session_id:
        return

    try:
        with SessionLocal() as db:
            user = get_current_user(db, fastapi_request)
            session = chat_repo.get_session_for_user(db, user.id, chat_response.session_id)
            if not session:
                logger.warning("助手消息保存失败：会话不属于当前用户或不存在")
                return

            chat_repo.add_message(
                db,
                session.id,
                "assistant",
                chat_response.answer,
                sources=[source.model_dump() for source in chat_response.sources],
                cards=[card.model_dump() for card in chat_response.cards],
                used_llm=chat_response.used_llm,
            )
            db.commit()
    except Exception:
        logger.exception("数据库保存助手消息失败，已保留原有聊天响应")


@router.post("/api/chat", response_model=ChatResponse)
def chat(chat_request: ChatRequest, request: Request):
    session_id = prepare_chat_persistence(request, chat_request)
    response = chat_with_agent(chat_request)
    response.session_id = session_id
    save_assistant_message(request, chat_request, response)
    return response

@router.post("/api/search", response_model=SearchResponse)
def search(request: SearchRequest):
    results = search_knowledge(request.query)

    return SearchResponse(
        query=request.query,
        results=results,
    )


@router.get("/api/profile", response_model=ProfileResponse)
def get_profile(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(db, request)
    profile = user_repo.get_profile(db, user.id)
    if not profile:
        return ProfileResponse(role="unknown")

    return ProfileResponse(
        campus=profile.campus,
        grade=profile.grade,
        major=profile.major,
        role=profile.role if profile.role in {"student", "parent", "unknown"} else "unknown",
    )


@router.put("/api/profile", response_model=ProfileResponse)
def put_profile(payload: ProfileUpdate, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(db, request)
    profile = user_repo.upsert_profile(
        db,
        user.id,
        campus=payload.campus,
        grade=payload.grade,
        major=payload.major,
        role=payload.role,
    )
    db.commit()
    return ProfileResponse(
        campus=profile.campus,
        grade=profile.grade,
        major=profile.major,
        role=profile.role,
    )


@router.get("/api/sessions", response_model=list[ChatSessionSummary])
def get_sessions(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(db, request)
    return [ChatSessionSummary(**chat_repo.serialize_session(session)) for session in chat_repo.list_sessions(db, user.id)]


@router.post("/api/sessions", response_model=ChatSessionSummary)
def post_session(payload: SessionCreateRequest, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(db, request)
    session = chat_repo.create_session(db, user.id, title=payload.title)
    db.commit()
    return ChatSessionSummary(**chat_repo.serialize_session(session))


@router.get("/api/sessions/{session_id}/messages", response_model=ChatMessagesResponse)
def get_session_messages(session_id: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(db, request)
    messages = chat_repo.list_messages(db, user.id, session_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    return ChatMessagesResponse(
        session_id=session_id,
        messages=[chat_repo.serialize_message(message) for message in messages],
    )


@router.delete("/api/sessions/{session_id}")
def delete_session(session_id: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(db, request)
    deleted = chat_repo.delete_session_for_user(db, user.id, session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="会话不存在")

    db.commit()
    return {"ok": True}


@router.get("/api/checklists/{checklist_key}/progress", response_model=ChecklistProgressResponse)
def get_checklist_progress(checklist_key: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(db, request)
    return ChecklistProgressResponse(
        checklist_key=checklist_key,
        progress=checklist_repo.get_progress(db, user.id, checklist_key),
    )


@router.put("/api/checklists/{checklist_key}/progress", response_model=ChecklistProgressResponse)
def put_checklist_progress(
    checklist_key: str,
    payload: ChecklistProgressUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    user = get_current_user(db, request)
    progress = checklist_repo.set_progress_items(
        db,
        user.id,
        checklist_key,
        [item.model_dump() for item in payload.items],
    )
    db.commit()
    return ChecklistProgressResponse(checklist_key=checklist_key, progress=progress)


@router.post("/api/feedback", response_model=FeedbackResponse)
def post_feedback(payload: FeedbackCreate, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(db, request)
    session_id = None
    if payload.session_id:
        session = chat_repo.get_session_for_user(db, user.id, payload.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        session_id = session.id

    feedback = feedback_repo.create_feedback(
        db,
        user_id=user.id,
        session_id=session_id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.commit()
    return FeedbackResponse(id=feedback.id, created_at=feedback.created_at.isoformat())
