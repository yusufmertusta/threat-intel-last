import json
import os
from sqlmodel import Session, select, create_engine, text
from backend.shared.models import AggregatedIOC, CustomList, FalsePositiveReport, Settings, ThreatLog
from sqlalchemy import Text

# Configuration
NEW_GUID = "a839ce9b-e887-4093-90bd-6504892699b7"
OLD_IDS = ["CUST-001", "36160b88-4402-4f9c-8de9-eb97013414b4", "UNKNOWN"]

# 1. Cloud Database (Postgres)
# Using the engine from backend.cloud.database which loads from .env
try:
    from backend.cloud.database import engine as cloud_engine
    print("Connected to Cloud DB (Postgres)")
except Exception as e:
    print(f"Could not load Cloud DB engine: {e}")
    cloud_engine = None

# 2. On-Prem Database (Postgres or SQLite)
onprem_engine = None
try:
    # Try Postgres first (Production/Demo Env)
    onprem_db_url = "postgresql://user:password@localhost/threat_intel_onprem"
    onprem_engine = create_engine(onprem_db_url)
    # Test connection
    with onprem_engine.connect() as conn:
        pass
    print("Connected to On-Prem DB (Postgres)")
except Exception as e:
    print(f"On-Prem Postgres connection failed: {e}")
    # Fallback to SQLite
    if os.path.exists("onprem.db"):
        print("Found onprem.db (SQLite)")
        onprem_engine = create_engine("sqlite:///onprem.db")
    elif os.path.exists("backend/onprem/onprem.db"):
        print("Found backend/onprem/onprem.db (SQLite)")
        onprem_engine = create_engine("sqlite:///backend/onprem/onprem.db")
    elif os.path.exists("backend/onprem/threat_intel.db"):
        print("Found backend/onprem/threat_intel.db (SQLite)")
        onprem_engine = create_engine("sqlite:///backend/onprem/threat_intel.db")
    else:
        print("No On-Prem DB found.")

def migrate_db(engine, db_name):
    if not engine:
        print(f"Skipping {db_name} (No Engine)")
        return
        
    print(f"--- Migrating {db_name} ---")
    with Session(engine) as session:
        # A. CustomList
        try:
            lists = session.exec(select(CustomList)).all()
            for item in lists:
                if item.customer_id in OLD_IDS:
                    item.customer_id = NEW_GUID
                    session.add(item)
            print(f"Checked CustomList in {db_name}")
        except Exception as e:
            print(f"Error migrating CustomList in {db_name}: {e}")

        # B. FalsePositiveReport (Cloud only usually)
        if db_name == "Cloud":
            try:
                reports = session.exec(select(FalsePositiveReport)).all()
                for report in reports:
                    if report.customer_id in OLD_IDS:
                        report.customer_id = NEW_GUID
                        session.add(report)
                print(f"Checked FalsePositiveReport in {db_name}")
            except Exception as e:
                 print(f"Error migrating FalsePositiveReport in {db_name}: {e}")

        # C. AggregatedIOC Sources (Cloud Only)
        if db_name == "Cloud":
            try:
                iocs = session.exec(select(AggregatedIOC)).all()
                for ioc in iocs:
                    if not ioc.sources: continue
                    updated = False
                    src_str = ioc.sources
                    
                    # Direct String replacement for JSON content
                    for old_id in OLD_IDS:
                        if old_id in src_str:
                            src_str = src_str.replace(old_id, NEW_GUID)
                            updated = True
                    
                    if updated:
                        ioc.sources = src_str
                        session.add(ioc)
                print(f"Checked AggregatedIOC Sources in {db_name}")
            except Exception as e:
                print(f"Error migrating AggregatedIOC in {db_name}: {e}")

        # Check ThreatLog in Cloud DB too (in case of shared DB)
        if db_name == "Cloud":
            try:
                # Check if table exists first (prevent crash if not shared)
                # But simple select is fine, it catches error
                logs = session.exec(select(ThreatLog)).all()
                for log in logs:
                    if log.customer_id in OLD_IDS:
                        log.customer_id = NEW_GUID
                        session.add(log)
                print(f"Checked ThreatLog in {db_name} (Shared DB?)")
            except Exception as e:
                # Table might not exist in Cloud DB
                print(f"ThreatLog not found in Cloud DB (this is normal if not shared): {e}")

        # D. ThreatLog (On-Prem Only)
        if db_name == "OnPrem":
            try:
                logs = session.exec(select(ThreatLog)).all()
                for log in logs:
                    if log.customer_id in OLD_IDS:
                        log.customer_id = NEW_GUID
                        session.add(log)
                print(f"Checked ThreatLog in {db_name}")
            except Exception as e:
                 print(f"Error migrating ThreatLog in {db_name}: {e}")

        # E. Settings (On-Prem Only)
        if db_name == "OnPrem":
            try:
                settings_list = session.exec(select(Settings)).all()
                for setting in settings_list:
                    if setting.customer_id in OLD_IDS:
                        setting.customer_id = NEW_GUID
                        session.add(setting)
                print(f"Checked Settings in {db_name}")
            except Exception as e:
                 print(f"Error migrating Settings in {db_name}: {e}")

        session.commit()
        print(f"Finished {db_name} Migration")

if __name__ == "__main__":
    migrate_db(cloud_engine, "Cloud")
    migrate_db(onprem_engine, "OnPrem")
