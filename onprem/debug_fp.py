import sqlite3
import os

DB_PATH = "onprem.db"

def check_status():
    if not os.path.exists(DB_PATH):
        print(f"Database {DB_PATH} not found.")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    try:
        # Check Settings
        cursor.execute("SELECT customer_id, cloud_api_url, api_key FROM settings")
        settings = cursor.fetchone()
        if settings:
             print(f"Settings: URL={settings['cloud_api_url']}, Key={'***' if settings['api_key'] else 'None'}")
        else:
             print("Settings: Not found")

        # Check Pending FPs
        cursor.execute("SELECT count(*) as count FROM falsepositivereport WHERE status='pending'")
        pending = cursor.fetchone()['count']
        print(f"Pending False Positives: {pending}")

    except Exception as e:
        print(f"Check failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    check_status()
