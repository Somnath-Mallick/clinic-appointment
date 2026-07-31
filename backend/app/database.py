from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    DATABASE_URL = "sqlite:///./clinic.db"

# Fallback to local SQLite if DATABASE_URL is not set or remote DB is unreachable
if DATABASE_URL and DATABASE_URL.startswith("postgres"):
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    if "sslmode" not in DATABASE_URL:
        DATABASE_URL += "?sslmode=require" if "?" not in DATABASE_URL else "&sslmode=require"

use_sqlite = False
if not DATABASE_URL:
    use_sqlite = True
else:
    try:
        engine = create_engine(
            DATABASE_URL,
            connect_args={"connect_timeout": 5},
            pool_pre_ping=True,
            pool_recycle=300
        )
        with engine.connect() as conn:
            pass
    except Exception as e:
        print(f"Remote DB connection failed ({e}). Using local SQLite database.")
        use_sqlite = True

if use_sqlite:
    DATABASE_URL = "sqlite:///./clinic.db"
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()





