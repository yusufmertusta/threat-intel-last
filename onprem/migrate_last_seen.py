import os
import sqlite3
from sqlalchemy import create_engine, text

# Load env manually or assume standard path
# We know it's likely sqlite:///threat_intel.db based on traceback
DB_PATH = "onprem.db"

def migrate():
    print(f"Checking {DB_PATH}...")
    if not os.path.exists(DB_PATH):
        print("DB not found!")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Check if column exists
        cursor.execute("SELECT last_seen FROM threatlog LIMIT 1")
        print("Column 'last_seen' already exists.")
    except sqlite3.OperationalError:
        print("Column 'last_seen' missing. Adding it...")
        try:
            cursor.execute("ALTER TABLE threatlog ADD COLUMN last_seen DATETIME")
            conn.commit()
            print("Migration successful: Added 'last_seen' column.")
            
            # Backfill? Optional.
            cursor.execute("UPDATE threatlog SET last_seen = log_datetime WHERE last_seen IS NULL")
            conn.commit()
            print("Backfilled last_seen with log_datetime.")
            
        except Exception as e:
            print(f"Migration failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
