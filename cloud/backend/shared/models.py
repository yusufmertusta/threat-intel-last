from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from enum import Enum
from backend.shared.utils import get_istanbul_time

class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

class LogType(str, Enum):
    VULNERABILITY = "Vulnerability"
    SPYWARE = "Spyware"
    TRAFFIC = "Traffic"
    OTHER = "Other"
    FIREWALL = "Firewall"
    WEB = "Web"
    DNS = "DNS"

class SourceFlag(str, Enum):
    AUTO = "A" # From devices
    MANUAL = "M" # From manual blacklist

class ThreatLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    customer_id: str
    device_id: str
    log_datetime: datetime = Field(index=True)
    last_seen: Optional[datetime] = None
    source_ip: str = Field(index=True)
    source_country: Optional[str] = None
    severity: Severity
    type: LogType
    threat_id_name: Optional[str] = None
    malicious_domain: Optional[str] = None
    malicious_hash: Optional[str] = None
    count: int = 1
    source_flag: SourceFlag = SourceFlag.AUTO

class ListType(str, Enum):
    BLACKLIST = "blacklist"
    WHITELIST = "whitelist"

class CustomListStatus(str, Enum):
    ACTIVE = "active"
    PENDING = "pending"
    REJECTED = "rejected"

class CustomList(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    customer_id: str
    license_key: str = Field(default="CLOUD") # Added to match DB schema
    list_type: ListType
    ioc_value: str # IP or Domain
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=get_istanbul_time)
    shared_with_cloud: bool = False
    status: str = Field(default="active")

class IOCType(str, Enum):
    IP = "ip"
    DOMAIN = "domain"
    HASH = "hash"

class AggregatedIOC(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ioc_value: str = Field(index=True)
    ioc_type: IOCType
    first_seen: datetime
    last_seen: datetime
    reputation_score: int = 0
    sources: str # JSON string of sources
    hit_count: int = 1

class Settings(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    customer_id: str = "a839ce9b-e887-4093-90bd-6504892699b7"
    smtp_server: Optional[str] = None
    smtp_port: Optional[str] = "587"
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    alert_email: Optional[str] = None
    # EDL Source selections (stored as JSON or individual bools - using bools for simplicity)
    edl_iplist: bool = True
    edl_domainlist: bool = True
    edl_usomip: bool = True
    edl_custom_blacklist: bool = True
    edl_custom_whitelist: bool = False
    
    # Alert Settings
    allowed_syslog_ips: str = "*" # Comma separated IPs or * for all
    
    # Source Filtering
    include_paid_sources: bool = True
    include_free_sources: bool = True
    
    # SSH Tunnel Settings
    ssh_host: str = "172.16.102.24"
    ssh_port: int = 22
    ssh_username: str = "s3e"
    ssh_password: Optional[str] = "Qaz12345"
    ssh_key_path: Optional[str] = None
    cloud_api_port: int = 9000 # Port of the Cloud API on the remote server
    
    # Sync State
    last_synced_log_id: int = 0
    
    log_retention_months: int = 3 # Default 3 months


class FalsePositiveStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class FalsePositiveReport(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ioc_value: str
    customer_id: str
    reason: str
    reported_at: datetime = Field(default_factory=datetime.utcnow)
    status: FalsePositiveStatus = FalsePositiveStatus.PENDING
    admin_notes: Optional[str] = None

class SourceType(str, Enum):
    PAID = "Paid"
    FREE = "Free"

class OSINTSource(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    url: str
    is_paid: bool = False
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    active: bool = True

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    hashed_password: str
    role: str = "user" # admin, user, cloud_admin
    is_active: bool = True
    api_url: Optional[str] = None
    api_key: Optional[str] = Field(default=None, index=True, unique=True)
    customer_id: Optional[str] = None

# --- New Models for Cloud Plan ---

class QuarantineReason(str, Enum):
    TURKEY_RULE = "turkey_rule"  # Source Country == Turkey
    HIGH_VOLUME = "high_volume"  # Volume anomaly detected
    MANUAL = "manual"  # Manually quarantined

class QuarantinedIOC(SQLModel, table=True):
    """IOCs routed to quarantine for manual review before adding to Global list."""
    id: Optional[int] = Field(default=None, primary_key=True)
    ioc_value: str = Field(index=True)
    ioc_type: IOCType
    source_country: Optional[str] = None
    source_id: Optional[str] = None  # Customer/Source identifier
    reason: QuarantineReason
    volume_at_ingestion: Optional[int] = None  # For volume anomaly detection
    created_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed: bool = False
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None
    action_taken: Optional[str] = None  # "approved" or "rejected"

class CustomListRule(SQLModel, table=True):
    """Dynamic custom list rules - filter criteria that auto-update list contents."""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    description: Optional[str] = None
    # Filter criteria stored as JSON
    filter_ioc_type: Optional[str] = None  # ip, domain, hash
    filter_min_reputation: Optional[int] = None
    filter_max_reputation: Optional[int] = None
    filter_source_country: Optional[str] = None
    filter_search: Optional[str] = None
    is_blocking: bool = False  # If checked, block traffic matching IOCs in this list
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    is_active: bool = True

class SourceVolumeLog(SQLModel, table=True):
    """Track hourly volume per source for anomaly detection."""
    id: Optional[int] = Field(default=None, primary_key=True)
    source_id: str = Field(index=True)  # Customer or source identifier
    hour_timestamp: datetime = Field(index=True)  # Truncated to hour
    log_count: int = 0

class ThreatLogRule(SQLModel, table=True):
    """Dynamic smart list rules for filtering ThreatLogs (OnPrem)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    description: Optional[str] = None
    # Filter criteria
    filter_severity: Optional[str] = None  # critical, high, medium, low, info
    filter_log_type: Optional[str] = None  # Vulnerability, Spyware, etc.
    filter_source_country: Optional[str] = None
    filter_source_ip: Optional[str] = None  # IP or CIDR pattern
    filter_threat_name: Optional[str] = None  # Search in threat_id_name
    is_blocking: bool = False  # If checked, block traffic matching logs in this list
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    is_active: bool = True
