"""Conexión a PostgreSQL/PostGIS (local o Supabase) a partir de .env.

Prioridad:
  1. DATABASE_URL  (p. ej. la cadena "Session pooler" de Supabase)
  2. PGHOST / PGPORT / PGDATABASE / PGUSER / PGPASSWORD  (instalación local)
"""
from __future__ import annotations

import os
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.config import PROJECT_ROOT

load_dotenv(PROJECT_ROOT / ".env")


def database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if url:
        url = url.replace("postgres://", "postgresql://", 1)
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
        if "supabase" in url and "sslmode" not in url:
            url += ("&" if "?" in url else "?") + "sslmode=require"
        return url
    user = os.getenv("PGUSER", "postgres")
    pwd = quote_plus(os.getenv("PGPASSWORD", ""))
    host = os.getenv("PGHOST", "localhost")
    port = os.getenv("PGPORT", "5432")
    db = os.getenv("PGDATABASE", "merida_dw")
    return f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}"


def get_engine() -> Engine:
    if "[YOUR-" in database_url().upper():
        raise ValueError("En .env, reemplaza [YOUR-DATABASE-PASSWORD] (con todo y corchetes) "
                         "por la contraseña de tu base de Supabase.")
    return create_engine(database_url(), pool_pre_ping=True)


def safe_url() -> str:
    """URL sin contraseña, para mostrar en logs."""
    return get_engine().url.render_as_string(hide_password=True)


def check_connection() -> dict:
    with get_engine().connect() as c:
        return {
            "servidor": c.execute(text("SELECT version()")).scalar().split(",")[0],
            "postgis": c.execute(text(
                "SELECT extversion FROM pg_extension WHERE extname = 'postgis'")).scalar(),
            "base": c.execute(text("SELECT current_database()")).scalar(),
        }
