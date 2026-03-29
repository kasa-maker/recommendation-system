"""
database.py
===========
PostgreSQL se connection setup karta hai.
SQLAlchemy ka use karte hain ORM ke liye.
"""
from dotenv import load_dotenv  
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
# ─────────────────────────────────────────────
# DATABASE URL

# ─────────────────────────────────────────────
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/recommendation_db"
)


# ─────────────────────────────────────────────
# ENGINE — actual DB connection
# ─────────────────────────────────────────────
engine = create_engine(
    DATABASE_URL,
    echo=True,          # True = SQL queries terminal mein dikhegi (debug ke liye)
    pool_pre_ping=True  # Connection alive check karta hai
)

# ─────────────────────────────────────────────
# SESSION — har API request ke liye ek session
# ─────────────────────────────────────────────
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# ─────────────────────────────────────────────
# BASE — saare models is se inherit karenge
# ─────────────────────────────────────────────
Base = declarative_base()


# ─────────────────────────────────────────────
# DEPENDENCY — FastAPI mein use hoga
# Har request ke liye DB session deta hai,
# request khatam hone par automatically close karta hai
# ─────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()