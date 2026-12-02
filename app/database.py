import logging
import os
import threading
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

logger = logging.getLogger("incident_platform.database")

# Connect args: check_same_thread=False for SQLite multithreaded FastAPI access
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False
    # Ensure parent directory exists for file-backed SQLite databases
    db_path = settings.DATABASE_URL.replace("sqlite:///", "", 1)
    if db_path and db_path != ":memory:" and not db_path.startswith("file:"):
        parent_dir = os.path.dirname(os.path.abspath(db_path))
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True
)

# Enable foreign keys, WAL mode, and busy timeout for SQLite
if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        try:
            cursor.execute("PRAGMA journal_mode=WAL")
        except Exception as exc:
            logger.warning(f"Could not enable SQLite WAL mode: {exc}")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

_init_lock = threading.Lock()
_db_ready = False


def ensure_database_ready():
    """Idempotently initializes schema and seeds demo data when AUTO_SEED is enabled."""
    global _db_ready
    if _db_ready:
        return
    with _init_lock:
        if _db_ready:
            return
        init_db()
        if settings.AUTO_SEED:
            from app.models.incident import Incident
            db = SessionLocal()
            try:
                if db.query(Incident).count() == 0:
                    from scripts.seed_data import seed_curated_data
                    seeded = seed_curated_data(db)
                    logger.info(f"AUTO_SEED enabled: seeded {seeded} curated incidents.")
            finally:
                db.close()
        _db_ready = True


def get_db():
    """FastAPI Dependency for database session management."""
    ensure_database_ready()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initializes tables using SQLAlchemy metadata."""
    logger.info("Initializing database schema...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema initialized successfully.")
