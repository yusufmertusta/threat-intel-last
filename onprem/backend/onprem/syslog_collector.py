import socket
import threading
import logging
from sqlmodel import Session, select
from backend.onprem.database import engine
from backend.shared.models import ThreatLog, Severity, LogType, SourceFlag, Settings
from backend.shared.utils import parse_cef, extract_threat_category, extract_threat_domain, is_internal_ip, get_istanbul_time
from datetime import datetime
import geoip2.database
from geolite2 import geolite2

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

UDP_IP = "0.0.0.0"
UDP_PORT = 5514 # Using 5514 to avoid permission issues on some OS, can be 514

class SyslogCollector(threading.Thread):
    def __init__(self, port=UDP_PORT):
        with open("collector_debug.log", "a") as f:
            f.write(f"{datetime.utcnow()} - Collector initializing...\n")
        super().__init__()
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((UDP_IP, self.port))
        self.running = True
        try:
            self.reader = geoip2.database.Reader(geolite2.filename)
            logger.info(f"GeoIP initialized with {geolite2.filename}")
        except Exception as e:
            logger.error(f"Failed to initialize GeoIP: {e}")
            self.reader = None

    def get_country(self, ip: str) -> str:
        try:
            if is_internal_ip(ip):
                return "Internal"
            if not self.reader:
                return "Unknown (No DB)"
            match = self.reader.city(ip)
            return match.country.names.get('en', 'Unknown')
        except Exception as e:
            # logger.warning(f"GeoIP lookup failed for {ip}: {e}")
            return "Unknown"

    def run(self):
        logger.info(f"Syslog Collector started on port {self.port}")
        while self.running:
            try:
                data, addr = self.sock.recvfrom(4096) # Buffer size
                message = data.decode('utf-8').strip()
                
                # DEBUG: Dump raw log to file
                with open("raw_syslogs.txt", "a") as f:
                    f.write(f"{datetime.utcnow()} - {message}\n")
                
                # Handle Syslog Header (e.g. <30>Dec 1 ... CEF:...)
                cef_index = message.find('CEF:')
                if cef_index != -1:
                    message = message[cef_index:]
                
                self.process_log(message, addr[0])
                print(f"DEBUG: Received log from {addr[0]}")
            except Exception as e:
                logger.error(f"Error receiving syslog: {e}")
                with open("collector_debug.log", "a") as f:
                    f.write(f"{datetime.utcnow()} - ERROR in run loop: {e}\n")

    def determine_log_type(self, parsed: dict) -> LogType:
        dpt = parsed.get('dpt')
        if not dpt:
            return LogType.FIREWALL # Default to Firewall if no port
            
        try:
            port = int(dpt)
            if port in [80, 443, 8080, 8443]:
                return LogType.WEB
            elif port == 53:
                return LogType.DNS
        except:
            pass
            
        return LogType.FIREWALL

    def process_log(self, message: str, source_ip: str):
        """
        Parses and saves the log to DB.
        """
        try:
            with open("collector_debug.log", "a") as f:
                f.write(f"{datetime.utcnow()} - process_log called for {source_ip}\n")
            parsed = parse_cef(message)
            if not parsed:
                # logger.warning(f"Failed to parse CEF: {message}")
                # Fallback: Generic Syslog Parsing
                # Try to extract PRI if exists <86>
                pri_level = "1" # Default Low
                try:
                    if message.startswith('<') and '>' in message:
                        pri = int(message[1:message.find('>')])
                        # Syslog Severity is PRI & 7
                        sev = pri & 7
                        # Map to our scale: 0-3 High/Crit, 4-5 Med, 6-7 Low?
                        # Standard: 0=Emg, 1=Alert, 2=Crit, 3=Err, 4=Warn, 5=Notice, 6=Info, 7=Debug
                        # Our Scale: Critical(0-2), High(3), Medium(4-5), Low(6), Info(7)
                        priority_map = {0: "10", 1: "9", 2: "8", 3: "7", 4: "5", 5: "3", 6: "1", 7: "0"}
                        pri_level = priority_map.get(sev, "1")
                except:
                    pass

                parsed = {
                    "name": message[:200], # Use first 200 chars as name/desc
                    "severity": pri_level,
                    "device_product": "Syslog",
                    "src": source_ip,
                    "dhost": None
                }


            # Check Allowed IPs
            from backend.onprem.state import system_status
            from backend.shared.models import Settings
            
            # We need to fetch settings. Since this is a thread, we should be careful with DB sessions.
            # For performance, maybe cache settings? For MVP, just query.
            with Session(engine) as session:
                settings = session.exec(select(Settings)).first()
                if settings and settings.allowed_syslog_ips != "*":
                    allowed = [ip.strip() for ip in settings.allowed_syslog_ips.split(",")]
                    if source_ip not in allowed:
                        logger.warning(f"Unauthorized Syslog Source: {source_ip}")
                        # Add to warnings
                        warning_id = f"unauth_source_{source_ip}"
                        # Check if already exists to avoid spam
                        if not any(w["id"] == warning_id for w in system_status.active_warnings):
                            system_status.active_warnings.append({
                                "id": warning_id,
                                "message": f"Received syslog from unauthorized source: {source_ip}",
                                "severity": "high",
                                "timestamp": get_istanbul_time()
                            })
                        return

            # Extract fields based on requirements
            # Map CEF severity to Enum
            cef_sev = parsed.get('severity', '0')
            severity = Severity.INFO
            try:
                sev_int = int(cef_sev)
                if sev_int >= 8: severity = Severity.CRITICAL
                elif sev_int >= 6: severity = Severity.HIGH
                elif sev_int >= 4: severity = Severity.MEDIUM
                else: severity = Severity.LOW
            except:
                pass

            # Normalize Threat Name
            raw_threat_name = parsed.get('name', 'Unknown')
            
            # If name is generic "THREAT", try to use Device Event Class ID
            if raw_threat_name.upper() == 'THREAT':
                raw_threat_name = parsed.get('device_event_class_id', raw_threat_name)
                
            threat_name = extract_threat_category(raw_threat_name)
            
            # Extract Malicious Domain/Hash from extensions if available
            # In real CEF, these are often in 'cs1', 'cs2' or specific fields.
            # For MVP, we assume they might be in the message or extensions.
            # Let's check common keys:
            malicious_domain = parsed.get('dhost') or parsed.get('dst') # Simplified
            if not malicious_domain:
                malicious_domain = extract_threat_domain(raw_threat_name)
            
            # Requirement: "Source ip eğer internal ip bloklarında ise (10.0.0.0/8 gibi) bu saldırgan olarak kabul edilmez ve zararlı ip listesine eklenmez"
            log_source_ip = parsed.get('src', source_ip)
            if is_internal_ip(log_source_ip):
                logger.info(f"Ignored internal IP: {log_source_ip}")
                return

            with Session(engine) as session:
                # Check for duplicate (same IP, same Threat Name) to increment count
                # Requirement: "Aynı ip den gelen aynı Threat ID/Name olan kayıtlarda sadece db deki count değeri artmalı"
                existing_log = session.query(ThreatLog).filter(
                    ThreatLog.source_ip == log_source_ip,
                    ThreatLog.threat_id_name == threat_name
                ).first()

                if existing_log:
                    existing_log.count += 1
                    existing_log.last_seen = get_istanbul_time()
                    session.add(existing_log)
                else:
                    # Fetch Customer ID from Settings
                    settings = session.exec(select(Settings)).first()
                    customer_id = settings.customer_id if settings else "UNKNOWN"

                    new_log = ThreatLog(
                        customer_id=customer_id, 
                        device_id=parsed.get('device_product', 'Unknown'),
                        log_datetime=get_istanbul_time(),
                        last_seen=get_istanbul_time(),
                        source_ip=log_source_ip,
                        source_country=self.get_country(log_source_ip),
                        severity=severity,
                        type=self.determine_log_type(parsed),
                        threat_id_name=threat_name,
                        malicious_domain=malicious_domain,
                        count=1,
                        source_flag=SourceFlag.AUTO
                    )
                    session.add(new_log)
                
                session.commit()
                # session.commit() # Duplicate removed
                logger.info(f"Log processed: {threat_name} from {log_source_ip}")
                
                # Update System Status
                from backend.onprem.state import system_status
                system_status.last_log_time = get_istanbul_time()
                system_status.integration_status[log_source_ip] = get_istanbul_time()
                
        except Exception as e:
            with open("collector_debug.log", "a") as f:
                import traceback
                f.write(f"{datetime.utcnow()} - ERROR in process_log: {e}\n")
                f.write(traceback.format_exc() + "\n")
            raise e


    def stop(self):
        self.running = False
        self.sock.close()
