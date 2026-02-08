import sqlite3
import os

DB_PATH = "onprem.db"

def migrate():
    if not os.path.exists(DB_PATH):
        print(f"Database {DB_PATH} not found.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Check if columns exist
        cursor.execute("PRAGMA table_info(settings)")
        columns = [info[1] for info in cursor.fetchall()]
        
        if "cloud_api_url" not in columns:
            print("Adding cloud_api_url column...")
            cursor.execute("ALTER TABLE settings ADD COLUMN cloud_api_url TEXT DEFAULT 'https://api.cloud-domain.com'")
        else:
            print("cloud_api_url already exists.")
            
        if "api_key" not in columns:
            print("Adding api_key column...")
            cursor.execute("ALTER TABLE settings ADD COLUMN api_key TEXT")
        else:
            print("api_key already exists.")

        # Optional: Clean up old columns (SQLite supports DROP COLUMN in new versions)
        # We'll try, but catch error if not supported/failed
        old_columns = ["ssh_host", "ssh_port", "ssh_username", "ssh_password", "ssh_key_path", "cloud_api_port"]
        for col in old_columns:
            if col in columns:
                try:
                    print(f"Dropping old column {col}...")
                    cursor.execute(f"ALTER TABLE settings DROP COLUMN {col}")
                except sqlite3.OperationalError as e:
                    print(f"Could not drop {col}: {e}")

        conn.commit()
        print("Migration completed successfully.")
        
    except Exception as e:
        print(f"Migration failed: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
