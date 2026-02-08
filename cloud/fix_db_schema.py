import os
import sys
from sqlmodel import create_engine, text

# Get DB URL from env or hardcode (matching deploy_cloud.py)
# deploy_cloud.py writes .env with: DATABASE_URL=postgresql://user:password@localhost/threat_intel_cloud
database_url = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/threat_intel_cloud")

engine = create_engine(database_url)

def fix_schema():
    print("Fixing database schema...")
    with engine.connect() as conn:
        conn.begin()
        
        # Flexibly add columns to CustomList if missing
        print("Checking CustomList...")
        try:
            conn.execute(text("ALTER TABLE customlist ADD COLUMN IF NOT EXISTS customer_id VARCHAR DEFAULT 'CUST-001'"))
            conn.execute(text("ALTER TABLE customlist ADD COLUMN IF NOT EXISTS description VARCHAR"))
            conn.execute(text("ALTER TABLE customlist ADD COLUMN IF NOT EXISTS shared_with_cloud BOOLEAN DEFAULT FALSE"))
            print("CustomList columns verified/added.")
        except Exception as e:
            print(f"Error checking CustomList: {e}")
        
        conn.commit()
    print("Schema fix applied.")

if __name__ == "__main__":
    fix_schema()
