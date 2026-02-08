import time
import threading
import logging
import json
from datetime import datetime
from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC, IOCType, FalsePositiveReport, FalsePositiveStatus, OSINTSource
from backend.cloud.osint_client import AbuseIPDBClient, AlienVaultOTXClient, ThreatFoxClient, USOMClient
from backend.shared.reputation import calculate_reputation_score

logger = logging.getLogger(__name__)

class ReputationWorker(threading.Thread):
    def __init__(self, interval_seconds: int = 3600): # Default 1 hour
        super().__init__()
        self.interval = interval_seconds
        self.running = True
        
        # Initialize Clients
        self.clients = [
            USOMClient(),
            ThreatFoxClient(),
            # abuseIPDB and OTX require keys, skipping if not present or using mock
            AbuseIPDBClient(api_key=None), 
            AlienVaultOTXClient(api_key=None)
        ]

    def run(self):
        logger.info("Reputation Worker started.")
        while self.running:
            try:
                self.run_cycle()
            except Exception as e:
                logger.error(f"Reputation Worker Error: {e}")
            
            # Sleep loop
            for _ in range(self.interval):
                if not self.running: break
                time.sleep(1)

    def run_cycle(self):
        logger.info("Starting Reputation Cycle...")
        with Session(engine) as session:
            # 1. Fetch from OSINT
            for client in self.clients:
                try:
                    iocs = client.fetch_iocs()
                    self.process_osint_iocs(session, iocs, client.__class__.__name__)
                except Exception as e:
                    logger.error(f"Error fetching from {client.__class__.__name__}: {e}")
            
            # 2. Process False Positive Approvals
            self.process_false_positives(session)
            
            session.commit()
        logger.info("Reputation Cycle Completed.")

    def process_osint_iocs(self, session: Session, iocs: list, source_name: str):
        count = 0
        for item in iocs:
            ioc_value = item.get("ioc_value")
            if not ioc_value: continue
            
            # Check if exists
            existing = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == ioc_value)).first()
            
            if existing:
                existing.last_seen = datetime.utcnow()
                # Append source if new
                sources = []
                try:
                    sources = json.loads(existing.sources) if existing.sources else []
                except:
                    sources = [existing.sources] if existing.sources else []
                
                if source_name not in sources:
                    sources.append(source_name)
                    existing.sources = json.dumps(sources)
                
                # Recalculate score
                existing.reputation_score = calculate_reputation_score(
                    sources, existing.first_seen, existing.last_seen, len(sources) * 5 # Mock count
                )
                session.add(existing)
            else:
                # Create new
                new_ioc = AggregatedIOC(
                    ioc_value=ioc_value,
                    ioc_type=IOCType.DOMAIN if item.get("ioc_type") == "domain" else IOCType.IP,
                    first_seen=item.get("first_seen", datetime.utcnow()),
                    last_seen=datetime.utcnow(),
                    reputation_score=50, # Initial
                    sources=json.dumps([source_name])
                )
                # Calculate initial score
                new_ioc.reputation_score = calculate_reputation_score(
                    [source_name], new_ioc.first_seen, new_ioc.last_seen, 1
                )
                session.add(new_ioc)
            count += 1
        logger.info(f"Processed {count} IOCs from {source_name}")

    def process_false_positives(self, session: Session):
        # Find approved FPs that are still in AggregatedIOC
        approved_fps = session.exec(select(FalsePositiveReport).where(FalsePositiveReport.status == FalsePositiveStatus.APPROVED)).all()
        
        for fp in approved_fps:
            ioc = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == fp.ioc_value)).first()
            if ioc:
                logger.info(f"Removing False Positive IOC: {ioc.ioc_value}")
                session.delete(ioc)

    def stop(self):
        self.running = False
