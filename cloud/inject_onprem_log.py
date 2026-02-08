import paramiko
import time

def inject_test_log():
    host = "172.16.102.22"
    port = 2222
    username = "user1"
    password = "Qaz12345!!"
    
    print(f"Connecting to {username}@{host}:{port}...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        client.connect(host, port=port, username=username, password=password)
        print("Connected.")
        
        # Remote Python Code to Insert Log
        python_code = """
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
"""
        # Escape quotes for bash command
        # Easiest is to write to a file on remote then run it
        
        print("Creating remote injection script...")
        create_script_cmd = f"cat <<EOF > inject_log.py\n{python_code}\nEOF"
        client.exec_command(f"cd threat-intel && {create_script_cmd}")
        
        time.sleep(1)
        
        print("Running injection script...")
        stdin, stdout, stderr = client.exec_command("cd threat-intel && venv/bin/python inject_log.py")
        out = stdout.read().decode().strip()
        err = stderr.read().decode().strip()
        
        print(f"[Remote Output]\n{out}")
        if err: print(f"[Remote Error]\n{err}")

        # Trigger SyncManually? Or just wait. 
        # The service runs every 60s.
        # I can try to find the service and restart it or just wait.
        # Let's manually run the sync function in a separate script? No, concurrency issues.
        # I'll just wait a bit in the next step or assume it picks it up.
        
    except Exception as e:
        print(f"SSH Failed: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    inject_test_log()
