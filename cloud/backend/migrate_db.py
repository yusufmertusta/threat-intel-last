import sqlite3
import os

# Paths to potential DB files
db_paths = [
    '/home/s3e/threat-intel/mock.db',
    '/home/s3e/threat-intel/backend/mock.db',
    '/home/s3e/threat-intel/backend/onprem/threat_intel.db',
    '/home/s3e/threat-intel/onprem_test.db'
]

def add_column_if_not_exists(db_path):
    if not os.path.exists(db_path):
        print(f"Skipping {db_path} (not found)")
        return

    print(f"Migrating {db_path}...")
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    try:
        # Check if table exists
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='customlist'")
        if not c.fetchone():
             print("Table customlist not found in this DB.")
             return

        # Check if column exists
        c.execute("PRAGMA table_info(customlist)")
        columns = [row[1] for row in c.fetchall()]
        
        if 'status' not in columns:
            print("Adding 'status' column...")
            c.execute("ALTER TABLE customlist ADD COLUMN status VARCHAR DEFAULT 'active'")
            conn.commit()
            print("Done.")
        else:
            print("'status' column already exists.")
            
    except Exception as e:
        print(f"Error migrating {db_path}: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    for path in db_paths:
        add_column_if_not_exists(path)
