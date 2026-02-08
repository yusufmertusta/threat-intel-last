import sys
import os
import logging
from sqlmodel import Session, select, create_engine

sys.path.append(os.getcwd())
logging.basicConfig(level=logging.INFO)

# Manually load .env variables
try:
    with open(".env", "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key] = value
except Exception as e:
    print(f"Error loading .env: {e}")

from backend.cloud.reputation_worker import ReputationWorker
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC

def trigger_fetch():
    print("Triggering OSINT Fetch...")
    worker = ReputationWorker(interval_seconds=0) # No loop needed for manual trigger, but class design loops. 
    # Actually worker.run_cycle() is what we want.
    
    try:
        worker.run_cycle()
        print("Fetch cycle complete.")
    except Exception as e:
        print(f"Error during fetch: {e}")
        
    # Check results
    with Session(engine) as session:
        count = session.exec(select(AggregatedIOC)).all()
        print(f"Total IOCs in DB: {len(count)}")
        if len(count) > 0:
            print(f"Sample Source: {count[0].sources}")

if __name__ == "__main__":
    trigger_fetch()
