from __future__ import annotations

import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import load_dotenv


load_dotenv()


def build_database_url() -> str | URL:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    driver = os.getenv("DB_DRIVER", "sqlite").strip().lower()
    if driver.startswith("sqlite"):
        db_name = os.getenv("DB_NAME", "./dev.db")
        if db_name.startswith("sqlite:"):
            return db_name
        return f"sqlite:///{db_name}"

    port = os.getenv("DB_PORT")
    return URL.create(
        drivername=driver if "+" in driver else f"{driver}+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(port) if port else None,
        database=os.getenv("DB_NAME"),
        query={"charset": "utf8mb4"},
    )


class Base(DeclarativeBase):
    pass


DATABASE_URL = build_database_url()
connect_args = {"check_same_thread": False} if str(DATABASE_URL).startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
