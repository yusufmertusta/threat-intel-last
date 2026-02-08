import os
from sqlmodel import SQLModel, create_engine, Session
from backend.shared.models import AggregatedIOC, FalsePositiveReport, OSINTSource, CustomList, User

# Check for DATABASE_URL env var (Required for Production)
database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise ValueError("DATABASE_URL environment variable is not set. PostgreSQL is required.")

engine = create_engine(database_url, echo=False)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
