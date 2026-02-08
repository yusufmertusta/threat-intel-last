import requests
import logging
import json
from datetime import datetime
from fastapi.encoders import jsonable_encoder
from threading import Thread
from sqlmodel import select, Session
from backend.onprem.database import engine
from backend.shared.models import FalsePositiveReport, FalsePositiveStatus, Settings
from backend.shared.utils import get_istanbul_time

logger = logging.getLogger(__name__)

class SyncService:
    def __init__(self):
        self.running = False
        self.thread = None

    def start(self):
        self.running = True
        self.thread = Thread(target=self._run)
        self.thread.start()
        logger.info("Sync Service started.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        logger.info("Sync Service stopped.")

    def _run(self):
        while self.running:
            try:
                self.sync_data()
            except Exception as e:
                logger.error(f"Error in Sync Service: {e}")
            import time
            time.sleep(5) # Sync every 5s

    def sync_data(self):
        """
        Public method to trigger all sync operations.
        """
        try:
            self._sync_false_positives()
            self._sync_custom_lists()
            self._sync_logs()
            
            # Update Status
            from backend.onprem.state import system_status
            from datetime import datetime
            system_status.last_cloud_sync = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Error during sync cycle: {e}")

    def _authenticate(self, settings: Settings):
        """
        Authenticates with the Cloud API to get a Bearer Token.
        """
        try:
            # Check if current token token is valid (Naive check: if we have one, try using it)
            # Better: if we get 401, clear it and retry.
            # Here we just implement the login call.
            
            # HARDCODED CREDENTIALS as per user request
            username = "admin"
            password = "admin123"
            
            payload = {
                "username": username,
                "password": password
            }
            
            auth_url = f"{settings.cloud_api_url}/api/auth/login"
            resp = requests.post(auth_url, data=payload, timeout=10)
            
            if resp.status_code == 200:
                token_data = resp.json()
                self.token = token_data.get("access_token")
                logger.info("Successfully authenticated with Cloud.")
                
                # Save to Settings in DB for CloudPoller
                try:
                    with Session(engine) as session:
                        db_settings = session.exec(select(Settings)).first()
                        if db_settings:
                            db_settings.api_key = self.token
                            session.add(db_settings)
                            session.commit()
                except Exception as e:
                    logger.error(f"Failed to save token to DB: {e}")
                
                return True
            else:
                logger.error(f"Authentication failed: {resp.status_code} {resp.text}")
                return False
                
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return False

    def _get_headers(self, settings: Settings, retry_auth=True):
        if not hasattr(self, 'token') or not self.token:
            if retry_auth:
                if not self._authenticate(settings):
                    return None
            else:
                return None
        
        headers = {
            "X-Customer-ID": settings.customer_id,
            "Authorization": f"Bearer {self.token}"
        }
        return headers

    def _sync_false_positives(self):
        with Session(engine) as session:
            # Find Pending FPs
            pending_reports = session.exec(select(FalsePositiveReport).where(FalsePositiveReport.status == FalsePositiveStatus.PENDING)).all()
            
            if not pending_reports:
                return

            settings = session.exec(select(Settings)).first()
            if not settings or not settings.cloud_api_url:
                logger.warning("Cloud API URL not configured. Skipping FP sync.")
                return

            # Prepare Batch
            payload = jsonable_encoder(pending_reports)
            headers = self._get_headers(settings)
            
            try:
                url = f"{settings.cloud_api_url}/api/ingest/false-positive"
                response = requests.post(url, json=payload, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    logger.info(f"Successfully synced {len(pending_reports)} FP reports.")
                    
                    # Delete synced FPs to prevent loop/duplication as forwarder
                    for fp in pending_reports:
                        session.delete(fp)
                    session.commit()
                else:
                    logger.error(f"Failed to sync FP reports. Cloud responded: {response.text}")

            except Exception as e:
                logger.error(f"Failed to connect to Cloud for FP Sync: {e}")

    def _sync_custom_lists(self):
        """
        Syncs custom list items marked as 'shared_with_cloud=True'.
        Sends them to the Cloud Ingest endpoint.
        """
        from backend.shared.models import CustomList
        
        with Session(engine) as session:
            shared_items = session.exec(select(CustomList).where(CustomList.shared_with_cloud == True)).all()
            
            if not shared_items:
                return

            settings = session.exec(select(Settings)).first()
            if not settings or not settings.cloud_api_url:
                return

            payload = jsonable_encoder(shared_items)
            headers = self._get_headers(settings)

            try:
                # Cloud Ingest Endpoint checks for duplicates, so it's safe to resend.
                # Optimization for future: Add 'synced' flag.
                url = f"{settings.cloud_api_url}/api/ingest/custom-list"
                response = requests.post(url, json=payload, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    # logger.info(f"Synced {len(shared_items)} custom list items.")
                    pass
                else:
                    logger.warning(f"Failed to sync custom lists: {response.status_code} {response.text}")
            except Exception as e:
                logger.error(f"Error syncing custom lists: {e}")

    def _sync_logs(self):
        """
        Syncs ThreatLogs to the Cloud Aggregator.
        """
        from backend.shared.models import ThreatLog
        
        with Session(engine) as session:
            # Get last synced ID
            settings = session.exec(select(Settings)).first()
            if not settings or not settings.cloud_api_url:
                return
            
            last_id = settings.last_synced_log_id
            
            # Fetch new logs (limit 50 to avoid payload size issues)
            logs = session.exec(select(ThreatLog).where(ThreatLog.id > last_id).limit(50)).all()
            
            if not logs:
                return
            
            payload = jsonable_encoder(logs)
            headers = self._get_headers(settings)

            try:
                url = f"{settings.cloud_api_url}/api/ingest"
                response = requests.post(url, json=payload, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    # Update checkpoint
                    max_id = max(log.id for log in logs)
                    settings.last_synced_log_id = max_id
                    
                    # session.add(settings) needed to update
                    session.add(settings) 
                    session.commit()
                    logger.info(f"Synced {len(logs)} logs to Cloud (Last ID: {max_id})")
                else:
                    logger.error(f"Failed to sync logs: {response.status_code} {response.text}")
            except Exception as e:
                logger.error(f"Error syncing logs: {e}")
