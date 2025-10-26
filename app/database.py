# app/database.py
from dotenv import load_dotenv
load_dotenv()

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./perepustki.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

def is_postgres() -> bool:
    return DATABASE_URL.startswith("postgresql")

def init_postgres_features():
    if not is_postgres():
        return
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm;"))
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent;"))
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_passes_fts
            ON passes USING gin ( to_tsvector('simple', coalesce(number,'')) );
        """))
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_employees_fts
            ON employees USING gin ( to_tsvector('simple', coalesce(full_name,'')) );
        """))
