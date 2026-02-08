import time
import threading
import logging
import requests
import os
from datetime import datetime
from typing import List, Dict
from backend.shared.utils import get_istanbul_time

# Configure logging
logger = logging.getLogger(__name__)

class CloudPoller(threading.Thread):
    def __init__(self, cloud_url: str = "http://172.16.102.24:9000", interval_seconds: int = 10, download_dir: str = "downloads"):
        super().__init__()
        self.cloud_url = cloud_url
        self.interval = interval_seconds
        self.download_dir = download_dir
        self.running = True
        
        # Ensure download directory exists
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)

    def run(self):
        logger.info(f"Cloud Poller started. Syncing from {self.cloud_url} every {self.interval}s")
        
        # Wait for tunnel to be ready (max 30 seconds)
        logger.info("Waiting for SSH tunnel to be ready...")
        from backend.onprem.tunnel import tunnel_manager
        for i in range(30):
            if tunnel_manager._tunnel and tunnel_manager._tunnel.is_active:
                logger.info("SSH tunnel ready!")
                break
            time.sleep(1)
        else:
            logger.warning("Tunnel not ready after 30s, will try sync anyway")
        
        # Run initial sync immediately
        try:
            self.sync_intelligence()
        except Exception as e:
            logger.error(f"Initial sync error: {e}")
        
        while self.running:
            try:
                self.sync_intelligence()
            except Exception as e:
                logger.error(f"Error syncing with Cloud: {e}")
            
            # Sleep in chunks
            for _ in range(self.interval):
                if not self.running:
                    break
                
                # Check for manual trigger
                # Check for manual trigger
                from backend.onprem.state import system_status
                if system_status.trigger_download:
                    logger.info(f"Manual sync triggered!")
                    system_status.trigger_download = False
                    try:
                        self.sync_intelligence()
                    except Exception as e:
                        logger.error(f"Manual sync failed: {e}")
                    # Reset loop wait? Or just continue? 
                    # Let's continue, effectively resetting the interval wait is complex here without logic change.
                    # But user wants immediate feedback.
                
                time.sleep(1)

    def sync_intelligence(self):
        """
        Fetches IOCs from Cloud and saves them to local files.
        """
        logger.info("Checking for Cloud updates...")
        
        from backend.onprem.tunnel import tunnel_manager
        
        # Determine URL (Tunnel vs Direct)
        url = f"{self.cloud_url}/api/intelligence/export"
        local_port = tunnel_manager.get_local_bind_port()
        if local_port:
            url = f"http://127.0.0.1:{local_port}/api/intelligence/export"
            logger.debug(f"Using Tunnel for Cloud Sync: {url}")
        else:
            logger.warning("Tunnel not active, attempting direct connection...")

        try:
            # In a real app, we would use a token here
            resp = requests.get(url, params={"format": "json"}, timeout=10)
            resp.raise_for_status()
            iocs = resp.json()
            
            if not iocs:
                logger.info("No IOCs returned from Cloud.")
                return

            self.process_iocs(iocs)
            logger.info(f"Successfully synced {len(iocs)} IOCs.")
            
            # Update system status
            from backend.onprem.state import system_status
            system_status.last_cloud_sync = get_istanbul_time()
            system_status.last_cloud_download = get_istanbul_time()
            
        except requests.exceptions.ConnectionError:
            logger.warning(f"Could not connect to Cloud at {url}. Attempting Tunnel restart...")
            try:
                tunnel_manager.restart()
            except Exception as restart_err:
                logger.error(f"Failed to restart tunnel: {restart_err}")
                
        except Exception as e:
            logger.error(f"Sync failed: {e}")

    def process_iocs(self, iocs: List[Dict]):
        """
        Separates IOCs by type and writes to files.
        """
        # Fetch settings
        include_paid = True
        include_free = True
        
        # Naive settings fetch (should use DB in real app, but this runs in thread)
        # We'll try to connect to DB
        from sqlmodel import Session, select
        from backend.onprem.database import engine
        from backend.shared.models import Settings
        
        try:
            with Session(engine) as session:
                settings = session.exec(select(Settings)).first()
                if settings:
                    include_paid = settings.include_paid_sources
                    include_free = settings.include_free_sources
        except Exception as e:
            logger.error(f"Failed to fetch settings for filtering: {e}")

        ip_list = []
        domain_list = []
        hash_list = []
        usom_list = []
        
        for ioc in iocs:
            val = ioc.get("ioc_value")
            itype = ioc.get("ioc_type", "IP")
            sources = ioc.get("sources", "[]")
            
            if not val:
                continue
            
            # Determine if Paid or Free
            # Logic: If ANY source is Paid, treat as Paid? Or if ALL are Paid?
            # Let's assume: 
            # AbuseIPDB -> Paid (in our mock)
            # VirusTotal -> Paid
            # USOM -> Free
            # OTX -> Free
            # ThreatFox -> Free
            
            is_paid_source = False
            if "AbuseIPDB" in sources or "VirusTotal" in sources:
                is_paid_source = True
            
            # Filter
            if is_paid_source and not include_paid:
                continue
            if not is_paid_source and not include_free:
                continue
            
            # Check for USOM source
            is_usom = "USOMClient" in sources
            
            if is_usom:
                usom_list.append(val)
                # USOM items are also domains/URLs, so we might want them in domain_list too?
                # Usually USOM is treated as a separate high-fidelity list.
                # Let's keep them separate as per requirements (usomip.txt).
                
            if itype == "ip":
                ip_list.append(val)
            elif itype == "domain":
                domain_list.append(val)
            elif itype == "hash":
                hash_list.append(val)
            
        # Write to files
        self.write_list("iplist.txt", ip_list)
        self.write_list("domainlist.txt", domain_list)
        self.write_list("hashlist.txt", hash_list)
        self.write_list("usomip.txt", usom_list)
        
        # We could also write a combined JSON
        # with open(os.path.join(self.download_dir, "all_iocs.json"), "w") as f:
        #     json.dump(iocs, f)

    def write_list(self, filename: str, items: List[str]):
        path = os.path.join(self.download_dir, filename)
        try:
            with open(path, "w") as f:
                f.write("\n".join(items))
        except Exception as e:
            logger.error(f"Failed to write {filename}: {e}")

    def stop(self):
        self.running = False
