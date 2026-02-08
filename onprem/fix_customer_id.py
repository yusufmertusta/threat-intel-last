import os
import sqlite3

DB_PATH = "onprem.db"

def fix_settings():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Check current settings
        cursor.execute("SELECT id, customer_id FROM settings")
        rows = cursor.fetchall()
        print(f"Current Settings rows: {rows}")
        
        if not rows:
            print("No settings found! Creating default...")
            cursor.execute("INSERT INTO settings (customer_id, ssh_host, ssh_port, ssh_username, cloud_api_port) VALUES (?, ?, ?, ?, ?)", ("CUST-001", "172.16.102.24", 2222, "s3e", 9000))
        else:
            print("Updating existing settings to ensure CUST-001...")
            cursor.execute("UPDATE settings SET customer_id = 'CUST-001' WHERE id = 1")
            
        conn.commit()
        print("Settings fixed.")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    fix_settings()
