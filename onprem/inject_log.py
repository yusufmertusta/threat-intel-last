
import os
import sys
from datetime import datetime
sys.path.append(os.getcwd())
try:
    from backend.onprem.database import engine
    from backend.shared.models import ThreatLog, Severity, LogType, SourceFlag
    from sqlmodel import Session
    
    with Session(engine) as session:
        log = ThreatLog(
            customer_id="TEST-CUST",
            device_id="FW-01",
            log_datetime=datetime.utcnow(),
            # source_ip="192.168.1.100", # Commented out private IP
            # Sync Service Rule: "Skip Private IPs" ... wait.
            # backend/onprem/sync_service.py:104: if ip_obj.is_private: continue
            # So I must use a PUBLIC IP.
            # Let's use a malicious public IP.
            source_ip="185.100.100.100", 
            severity=Severity.HIGH,
            type=LogType.SPYWARE,
            threat_id_name="Test Spyware",
            source_country="TR"
        )
        session.add(log)
        session.commit()
        print(f"SUCCESS: Inserted Test Log ID: {log.id}")
except Exception as e:
    print(f"ERROR: {e}")

