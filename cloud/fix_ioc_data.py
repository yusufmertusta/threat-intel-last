import os
import sys
from sqlmodel import Session, text, create_engine

# Ensure backend modules can be imported
sys.path.append(os.getcwd())

# Manually load .env variables
try:
    with open(".env", "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key] = value
except Exception as e:
    print(f"Error loading .env: {e}")

from backend.cloud.database import engine

def clean_data():
    print("Starting data cleanup...")
    with Session(engine) as session:
        # Truncate AggregatedIOC table
        # Using DELETE because TRUNCATE might have foreign key issues if strict, but for this table check if others depend on it.
        # FalsePositiveReport logic references IOC values but not FKs usually in this codebase (based on models.py).
        # QuarantinedIOC is separate.
        
        print("Deleting all data from AggregatedIOC...")
        session.exec(text("DELETE FROM aggregatedioc"))
        
        # Reset ID sequence if possible (Postgres specific)
        try:
            session.exec(text("ALTER SEQUENCE aggregatedioc_id_seq RESTART WITH 1"))
        except Exception as e:
            print(f"Could not reset sequence (might be expected): {e}")

        # Note: We are NOT deleting ThreatLogs as they are likely not even in this Cloud DB (api.py ingests directly to IOCs).
        # If there were local ThreatLogs in Cloud DB, we would clear them too if they were mock. 
        # But api.py doesn't save ThreatLog model.
        
        session.commit()
    print("Cleanup complete. AggregatedIOC table is empty.")

if __name__ == "__main__":
    # Load .env variables if needed (database.py does it via os.getenv, so we need to ensure envs are loaded)
    from backend.cloud.database import database_url
    if not database_url:
        print("DATABASE_URL not set!")
        sys.exit(1)
        
    clean_data()
