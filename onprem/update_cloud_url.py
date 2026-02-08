import sqlite3
import os

DB_PATH = "onprem.db"
NEW_URL = "http://172.16.102.24:9000"

def update_url():
    if not os.path.exists(DB_PATH):
        print(f"Database {DB_PATH} not found.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        print(f"Updating cloud_api_url to {NEW_URL}...")
        cursor.execute("UPDATE settings SET cloud_api_url = ?", (NEW_URL,))
        if cursor.rowcount == 0:
             print("No settings row found to update. (Is the app initialized?)")
        else:
             print(f"Updated {cursor.rowcount} row(s).")

        conn.commit()
        print("Database update successful.")
        
    except Exception as e:
        print(f"Update failed: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    update_url()
