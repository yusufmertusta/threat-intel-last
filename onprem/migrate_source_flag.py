import sqlite3
import psycopg2
import os

# Cloud DB
try:
    print("Migrating Cloud DB...")
    conn = psycopg2.connect("postgresql://postgres:postgres@localhost:5432/cloud_db")
    cur = conn.cursor()
    # Check if column exists
    cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='aggregatedioc' AND column_name='source_flag';")
    if not cur.fetchone():
        print("Adding source_flag column to AggregatedIOC...")
        cur.execute("ALTER TABLE aggregatedioc ADD COLUMN source_flag VARCHAR DEFAULT 'A';")
        conn.commit()
    else:
        print("Column source_flag already exists.")
    conn.close()
except Exception as e:
    print(f"Cloud DB migration error (maybe ignored if not running on Cloud host): {e}")

# On-Prem DB (Shared model affects local DB too if sync uses it, but AggregatedIOC is Cloud only model usually? 
# Wait, AggregatedIOC is in shared/models.py. Is it used in On-Prem DB?
# `create_db_and_tables` creates all models in shared. So YES, On-Prem has this table too (even if empty).
# We should migrate it to avoid SQLAlchemy errors.
try:
    print("Migrating On-Prem DB...")
    db_path = "onprem.db"
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        # Check col
        cur.execute("PRAGMA table_info(aggregatedioc);")
        cols = [info[1] for info in cur.fetchall()]
        if 'source_flag' not in cols:
             print("Adding source_flag column to On-Prem AggregatedIOC...")
             cur.execute("ALTER TABLE aggregatedioc ADD COLUMN source_flag VARCHAR DEFAULT 'A';")
             conn.commit()
        else:
             print("Column already exists in On-Prem.")
        conn.close()
except Exception as e:
    print(f"On-Prem DB migration error: {e}")
