from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ChecklistProgress, utcnow


def get_progress(db: Session, user_id: int, checklist_key: str) -> dict[str, bool]:
    rows = db.scalars(
        select(ChecklistProgress).where(
            ChecklistProgress.user_id == user_id,
            ChecklistProgress.checklist_key == checklist_key,
        )
    )
    return {row.item_key: row.completed for row in rows}


def set_progress_items(
    db: Session,
    user_id: int,
    checklist_key: str,
    items: list[dict],
) -> dict[str, bool]:
    now = utcnow()
    existing = {
        row.item_key: row
        for row in db.scalars(
            select(ChecklistProgress).where(
                ChecklistProgress.user_id == user_id,
                ChecklistProgress.checklist_key == checklist_key,
            )
        )
    }

    for item in items:
        item_key = str(item.get("item_key") or "").strip()
        if not item_key:
            continue
        row = existing.get(item_key)
        if not row:
            row = ChecklistProgress(
                user_id=user_id,
                checklist_key=checklist_key,
                item_key=item_key,
            )
            db.add(row)
        row.completed = bool(item.get("completed"))
        row.updated_at = now

    db.flush()
    return get_progress(db, user_id, checklist_key)
