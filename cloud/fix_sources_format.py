"""
Migration script to fix inconsistent sources format in AggregatedIOC table.
Converts plain string sources to JSON array format.
"""
import json
from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC

def migrate_sources():
    with Session(engine) as session:
        # Get all IOCs
        iocs = session.exec(select(AggregatedIOC)).all()
        
        fixed_count = 0
        for ioc in iocs:
            if not ioc.sources:
                continue
                
            # Check if it's already valid JSON array
            try:
                parsed = json.loads(ioc.sources)
                if isinstance(parsed, list):
                    continue  # Already valid JSON array
            except (json.JSONDecodeError, TypeError):
                pass  # Not valid JSON, needs fixing
            
            # Convert plain string to JSON array
            # Handle cases like "USOMClient" -> ["USOMClient"]
            original = ioc.sources
            ioc.sources = json.dumps([original])
            session.add(ioc)
            fixed_count += 1
            
            if fixed_count % 1000 == 0:
                print(f"Fixed {fixed_count} records...")
                session.commit()
        
        session.commit()
        print(f"Migration complete. Fixed {fixed_count} IOC sources.")

if __name__ == "__main__":
    migrate_sources()
