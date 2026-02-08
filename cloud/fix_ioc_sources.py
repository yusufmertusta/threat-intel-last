import json
from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC

TARGET_KEY = "a839ce9b-e887-4093-90bd-6504892699b7"

def migrate():
    with Session(engine) as session:
        iocs = session.exec(select(AggregatedIOC)).all()
        count = 0
        for ioc in iocs:
            try:
                # Handle cases where sources might be a string (old migration?) or JSON
                if not ioc.sources:
                    continue
                    
                try:
                    sources = json.loads(ioc.sources)
                except:
                    # If strictly string like "On-Prem Collector"
                    sources = [{"name": ioc.sources, "type": "OnPrem"}]

                updated = False
                new_sources = []
                
                # If sources is a list (standard)
                if isinstance(sources, list):
                    for s in sources:
                        if isinstance(s, dict):
                            name = s.get("name", "")
                            sType = s.get("type", "")
                            # Identify On-Prem sources (Old "On-Prem Collector", "ThreatLog-...", "Customer Manual")
                            if sType == "OnPrem" or "ThreatLog" in name or "On-Prem" in name or "Customer" in name or "TEST" in name:
                                 # Preserve trusted flag if exists
                                 trusted = s.get("trusted", True)
                                 s = {"name": f"ThreatLog-{TARGET_KEY}", "type": "OnPrem", "trusted": trusted}
                                 updated = True
                        new_sources.append(s)
                
                if updated:
                    ioc.sources = json.dumps(new_sources)
                    session.add(ioc)
                    count += 1
            except Exception as e:
                print(f"Skipping IOC {ioc.id}: {e}")
        
        session.commit()
        print(f"Migrated {count} IOCs.")

if __name__ == "__main__":
    migrate()
