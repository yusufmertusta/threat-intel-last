
import os
from sqlmodel import Session, create_engine, text
from backend.shared.models import User

# Check for DATABASE_URL env var
database_url = os.getenv("DATABASE_URL")
if not database_url:
    # Fallback for dev environment if not set, assuming sqlite or similar default if applicable, 
    # but based on previous context, user has DATABASE_URL. 
    # If not, let's try to assume local sqlite for safety or raise error.
    # Looking at database.py, it raises error.
    pass

if not database_url:
    print("DATABASE_URL not set. Please set it to run migration.")
    exit(1)

engine = create_engine(database_url, echo=True)

def migrate():
    with Session(engine) as session:
        print("Migrating User table...")
        try:
            # Check if column exists
            session.exec(text('SELECT api_key FROM "user" LIMIT 1'))
            print("Column 'api_key' already exists.")
        except Exception:
            session.rollback()
            print("Column 'api_key' does not exist. Adding...")
            session.exec(text('ALTER TABLE "user" ADD COLUMN api_key VARCHAR UNIQUE'))
            session.exec(text('CREATE UNIQUE INDEX ix_user_api_key ON "user" (api_key)'))
            session.commit()
            
        try:
            # Check if column exists
            session.exec(text('SELECT customer_id FROM "user" LIMIT 1'))
            print("Column 'customer_id' already exists.")
        except Exception:
            session.rollback()
            print("Column 'customer_id' does not exist. Adding...")
            session.exec(text('ALTER TABLE "user" ADD COLUMN customer_id VARCHAR'))
            session.commit()

        print("Migration complete.")

if __name__ == "__main__":
    migrate()
