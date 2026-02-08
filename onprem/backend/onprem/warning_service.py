import time
import threading
import logging
from datetime import datetime, timedelta
from sqlmodel import Session, select, func
from backend.onprem.database import engine
from backend.onprem.state import system_status
from backend.shared.models import ThreatLog
from backend.shared.utils import get_istanbul_time

logger = logging.getLogger(__name__)

class WarningService(threading.Thread):
    def __init__(self, interval_seconds: int = 60):
        super().__init__()
        self.interval = interval_seconds
        self.running = True

    def run(self):
        logger.info("Warning Service started.")
        while self.running:
            try:
                self.check_warnings()
                self.cleanup_status()
            except Exception as e:
                logger.error(f"Warning Service Error: {e}")
            
            for _ in range(self.interval):
                if not self.running: break
                time.sleep(1)

    def cleanup_status(self):
        """
        Removes integration status entries older than 24 hours.
        """
        now = get_istanbul_time()
        to_remove = []
        # integration_status is Dict[ip, datetime]
        for ip, last_seen in system_status.integration_status.items():
            if (now - last_seen) > timedelta(hours=24):
                to_remove.append(ip)
        
        for ip in to_remove:
            del system_status.integration_status[ip]
        
        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old integration statuses.")

    def check_warnings(self):
        warnings = []
        
        # 1. No logs in last 30 mins
        last_log = system_status.last_log_time
        if last_log and (get_istanbul_time() - last_log) > timedelta(minutes=30):
            warnings.append({
                "id": "no_logs_30m",
                "message": "No logs received in the last 30 minutes.",
                "severity": "high",
                "timestamp": get_istanbul_time()
            })
            
        # 2. Cloud download problem (e.g. > 2 hours)
        last_download = system_status.last_cloud_download
        if last_download and (get_istanbul_time() - last_download) > timedelta(hours=2):
             warnings.append({
                "id": "cloud_download_delay",
                "message": "Cloud intelligence download is delayed (over 2 hours).",
                "severity": "medium",
                "timestamp": get_istanbul_time()
            })
            
        # 3. Log volume drop (1/10th of average)
        # Compare last hour vs average of previous 24 hours
        with Session(engine) as session:
            now = get_istanbul_time()
            one_hour_ago = now - timedelta(hours=1)
            last_hour_count = session.exec(select(func.count(ThreatLog.id)).where(ThreatLog.log_datetime >= one_hour_ago)).one()
            
            # Average per hour in last 24h (excluding last hour)
            start_24h = now - timedelta(hours=25)
            end_24h = now - timedelta(hours=1)
            total_24h = session.exec(select(func.count(ThreatLog.id)).where(
                (ThreatLog.log_datetime >= start_24h) & (ThreatLog.log_datetime < end_24h)
            )).one()
            
            avg_per_hour = total_24h / 24
            
            if avg_per_hour > 10 and last_hour_count < (avg_per_hour / 10):
                warnings.append({
                    "id": "log_volume_drop",
                    "message": f"Significant drop in log volume. Last hour: {last_hour_count}, Avg: {int(avg_per_hour)}",
                    "severity": "warning",
                    "timestamp": get_istanbul_time()
                })
                
        system_status.active_warnings = warnings
        
    def stop(self):
        self.running = False
