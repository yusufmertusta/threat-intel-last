from sqlmodel import Session, select, create_engine
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC
import json

def fix_duplicates():
    with Session(engine) as session:
        iocs = session.exec(select(AggregatedIOC)).all()
        count = 0
        fixed_count = 0
        
        for ioc in iocs:
            if not ioc.sources:
                continue
                
            try:
                sources = json.loads(ioc.sources)
            except:
                # Malformed JSON, might be a raw string
                sources = [{"name": ioc.sources, "type": "OnPrem", "trusted": True}]
            
            # Normalize to list
            if not isinstance(sources, list):
                if isinstance(sources, dict):
                     sources = [sources]
                else:
                     # String or other
                     sources = [{"name": str(sources), "type": "OnPrem", "trusted": True}]

            # De-duplication Logic
            unique_sources = {}
            normalized_list = []
            
            for s in sources:
                # standardized structure
                s_obj = {}
                if isinstance(s, str):
                    s_obj = {
                        "name": s,
                        "type": "OnPrem" if "ThreatLog" in s or "On-Prem" in s else "Unknown",
                        "trusted": True
                    }
                elif isinstance(s, dict):
                    s_obj = s
                else:
                    continue # Skip weird types
                
                # Use name as key for uniq
                name = s_obj.get("name", "UNKNOWN")
                
                # Special fix for the GUID one: force it to be OnPrem if it matches the GUID
                if "a839ce9b-e887-4093-90bd-6504892699b7" in name:
                     s_obj["type"] = "OnPrem"
                
                if name not in unique_sources:
                    unique_sources[name] = s_obj
                    normalized_list.append(s_obj)
            
            # Check if changed
            new_json = json.dumps(normalized_list)
            if new_json != ioc.sources:
                ioc.sources = new_json
                session.add(ioc)
                fixed_count += 1
                
        session.commit()
        print(f"Scanned {len(iocs)} IOCs. Fixed {fixed_count} records.")

if __name__ == "__main__":
    fix_duplicates()
