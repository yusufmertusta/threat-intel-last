import os
import sys
import uuid
from sqlmodel import create_engine, text

# Add parent dir to path to find backend module
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(parent_dir)

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    print("DATABASE_URL not set. Please source your .env file.")
    sys.exit(1)

engine = create_engine(DATABASE_URL)

def run_migration():
    # Use isolation_level="AUTOCOMMIT" to allow individual DDL statements to fail without rolling back everything
    eng = create_engine(DATABASE_URL, isolation_level="AUTOCOMMIT")
    with eng.connect() as connection:
        # 1. CustomList: Rename customer_id -> license_key
        try:
            print("Migrating CustomList table...")
            connection.execute(text("ALTER TABLE customlist RENAME COLUMN customer_id TO license_key;"))
            print("CustomList migrated.")
        except Exception as e:
            print(f"Skipping CustomList (maybe already migrated): {e}")

        # 2. ThreatLog: Rename customer_id -> license_key
        try:
            print("Migrating ThreatLog table...")
            connection.execute(text("ALTER TABLE threatlog RENAME COLUMN customer_id TO license_key;"))
            print("ThreatLog migrated.")
        except Exception as e:
            print(f"Skipping ThreatLog (maybe already migrated): {e}")

        # 3. Settings: Rename customer_id -> license_key
        try:
            print("Migrating Settings table...")
            connection.execute(text("ALTER TABLE settings RENAME COLUMN customer_id TO license_key;"))
            print("Settings migrated.")
        except Exception as e:
            print(f"Skipping Settings (maybe already migrated): {e}")

        # 4. FalsePositiveReport: Rename customer_id -> license_key
        try:
            print("Migrating FalsePositiveReport table...")
            connection.execute(text("ALTER TABLE falsepositivereport RENAME COLUMN customer_id TO license_key;"))
            print("FalsePositiveReport migrated.")
        except Exception as e:
            print(f"Skipping FalsePositiveReport (maybe already migrated): {e}")
        
        # 5. CustomListRule: Add token column
        try:
            print("Migrating CustomListRule table...")
            connection.execute(text("ALTER TABLE customlistrule ADD COLUMN token VARCHAR DEFAULT 'temp'"))
            print("CustomListRule migrated.")
        except Exception as e:
            print(f"Skipping CustomListRule (maybe already migrated): {e}")

        # Post-process for Unique UUIDs in CustomListRule if needed (doing it in python)
        # We can't easily iterate and update in one transaction block with SqlAlchemy and raw SQL mix efficiently without model reflection
        # But for 'token', if it defaults to a static string, we might want to fix it.
        # Actually, SQLModel/SQLAlchemy won't auto-fill existing rows with python lambda.
        # So we should update them:
        
        try:
            print("Backfilling UUIDs for CustomListRule...")
            rows = connection.execute(text("SELECT id FROM customlistrule WHERE token = 'temp' OR token IS NULL")).fetchall()
            for r in rows:
                new_token = str(uuid.uuid4())
                connection.execute(text(f"UPDATE customlistrule SET token = '{new_token}' WHERE id = {r[0]}"))
            connection.commit()
            print("Backfilling complete.")
        except Exception as e:
             print(f"Backfilling skipped: {e}")

if __name__ == "__main__":
    run_migration()
