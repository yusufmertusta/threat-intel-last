import os
from sqlmodel import SQLModel, create_engine, Session
from backend.shared.models import ThreatLog, CustomList, Settings, User

# Check for DATABASE_URL env var (Required for Production)
# Check for DATABASE_URL env var (Required for Production)
database_url = os.getenv("DATABASE_URL")
if not database_url:
    # Fallback to SQLite for On-Prem/MVP
    sqlite_file_name = "onprem.db"
    database_url = f"sqlite:///{sqlite_file_name}"
    # raise ValueError("DATABASE_URL environment variable is not set. PostgreSQL is required.")

connect_args = {"check_same_thread": False} if "sqlite" in database_url else {}

engine = create_engine(
    database_url, 
    echo=False,
    connect_args=connect_args,
    # pool_size=20, # SQLite doesn't support pool_size argument in create_engine directly like this usually for defaults? 
    # Actually create_engine for sqlite handles it differently. Safe to omit for sqlite or conditional.
)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
