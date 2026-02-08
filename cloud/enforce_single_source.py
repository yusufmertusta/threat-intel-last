from sqlmodel import Session, select, create_engine
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC
import json

TARGET_KEY = "a839ce9b-e887-4093-90bd-6504892699b7"

def enforce_single():
    with Session(engine) as session:
        iocs = session.exec(select(AggregatedIOC)).all()
        count = 0
        
        for ioc in iocs:
            if not ioc.sources:
                continue
                
            try:
                sources = json.loads(ioc.sources)
            except:
                sources = [{"name": ioc.sources, "type": "OnPrem", "trusted": True}] # Handle strings
            
            if not isinstance(sources, list):
                if isinstance(sources, dict): sources = [sources]
                else: sources = [{"name": str(sources), "type": "OnPrem", "trusted": True}]
                
            # If we have more than 1, or even if 1, ensure it's the "best" one if duplicates exist
            if len(sources) >= 1:
                # Selection Logic:
                # 1. Prefer one containing TARGET_KEY
                # 2. Prefer "ThreatLog"
                # 3. Default to first
                
                selected = None
                
                # Check for target key
                for s in sources:
                    if isinstance(s, dict) and TARGET_KEY in s.get("name", ""):
                        selected = s
                        break
                
                if not selected:
                    # Check for ThreatLog
                    for s in sources:
                        if isinstance(s, dict) and "ThreatLog" in s.get("name", ""):
                            selected = s
                            break
                            
                if not selected:
                    # Take the first one
                     selected = sources[0] if sources else None
                     
                if selected:
                    # Force it to be the standard format if it looks like OnPrem? 
                    # User request: "tüm onpremden gelmiş logların source aynı key olsun" from earlier.
                    # Current request: "tek bir değer alabilir"
                    
                    # Ensure format correctness for the selected one
                    if isinstance(selected, dict):
                         name = selected.get("name", "")
                         if "ThreatLog" in name or "On-Prem" in name or "Customer" in name:
                             selected["name"] = f"ThreatLog-{TARGET_KEY}"
                             selected["type"] = "OnPrem"
                    
                    new_sources = [selected]
                    new_json = json.dumps(new_sources)
                    
                    if ioc.sources != new_json:
                        ioc.sources = new_json
                        session.add(ioc)
                        count += 1
            
        session.commit()
        print(f"Enforced single source on {count} records.")

if __name__ == "__main__":
    enforce_single()
