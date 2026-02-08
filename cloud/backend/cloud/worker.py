import time
import os
import json
import threading
import logging
from datetime import datetime
from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC, IOCType, OSINTSource
from backend.cloud.osint_client import AbuseIPDBClient, ThreatFoxClient, USOMClient
from backend.shared.reputation import calculate_reputation_score

logger = logging.getLogger(__name__)

class OSINTWorker(threading.Thread):
    def __init__(self, interval_seconds=3600):
        super().__init__()
        self.interval = interval_seconds
        self.running = True
        self.clients = [
            AbuseIPDBClient(api_key=os.getenv("ABUSEIPDB_API_KEY")),
            ThreatFoxClient(),
            USOMClient()
        ]

    def run(self):
        logger.info("OSINT Worker started.")
        while self.running:
            try:
                self.fetch_and_process()
            except Exception as e:
                logger.error(f"OSINT Worker error: {e}")
            
            # Sleep in chunks to allow stopping
            for _ in range(self.interval):
                if not self.running:
                    break
                time.sleep(1)

    def fetch_and_process(self):
        logger.info("Fetching OSINT data...")
        total_new = 0
        
        for client in self.clients:
            iocs = client.fetch_iocs()
            logger.info(f"Fetched {len(iocs)} IOCs from {client.__class__.__name__}")
            
            with Session(engine) as session:
                for ioc_data in iocs:
                    # Check if exists
                    existing = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == ioc_data['ioc_value'])).first()
                    
                    if existing:
                        existing.last_seen = datetime.utcnow()
                        # Update reputation
                        existing.reputation_score = calculate_reputation_score(
                            [client.__class__.__name__], 
                            existing.first_seen, 
                            existing.last_seen, 
                            10 # Mock report count increment
                        )
                        session.add(existing)
                    else:
                        # Map string type to Enum
                        try:
                            itype = IOCType(ioc_data['ioc_type'])
                        except:
                            itype = IOCType.IP # Default
                        
                        # Calculate initial score
                        initial_score = calculate_reputation_score(
                            [client.__class__.__name__],
                            ioc_data['first_seen'],
                            ioc_data['last_seen'],
                            1
                        )
                            
                        new_ioc = AggregatedIOC(
                            ioc_value=ioc_data['ioc_value'],
                            ioc_type=itype,
                            first_seen=ioc_data['first_seen'],
                            last_seen=ioc_data['last_seen'],
                            reputation_score=initial_score,
                            sources=json.dumps([client.__class__.__name__])
                        )
                        session.add(new_ioc)
                        total_new += 1
                
                session.commit()
        
        logger.info(f"OSINT Cycle complete. Added {total_new} new IOCs.")

    def stop(self):
        self.running = False
