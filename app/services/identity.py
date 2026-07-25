from __future__ import annotations

import hashlib
import os

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import User
from app.repositories.users import get_or_create_user


def hash_user_identifier(prefix: str, value: str) -> str:
    salt = os.getenv("USER_ID_SALT", "dev-salt-change-me")
    raw = f"{prefix}:{value}:{salt}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def user_key_from_request(request: Request) -> str:
    wx_openid = request.headers.get("X-WX-OPENID")
    if wx_openid:
        return hash_user_identifier("wx", wx_openid)

    local_user_id = request.headers.get("X-User-ID")
    if local_user_id:
        return hash_user_identifier("local", local_user_id)

    # Anonymous users may share one local identity. This is only intended for local testing.
    return "anonymous"


def get_current_user(db: Session, request: Request) -> User:
    return get_or_create_user(db, user_key_from_request(request))
