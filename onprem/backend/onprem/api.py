from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import PlainTextResponse
from fastapi.encoders import jsonable_encoder
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select, func
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import requests
import json
import pandas as pd
import io
import re
import uuid

from backend.onprem.database import get_session, engine
from backend.shared.models import CustomList, ListType, Settings, ThreatLog, AggregatedIOC, IOCType, FalsePositiveReport, FalsePositiveStatus, User, SourceFlag, Severity, LogType
from backend.shared.auth import get_password_hash, verify_password, create_access_token, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES
from backend.onprem.state import system_status
from backend.shared.utils import get_istanbul_time

from pydantic import BaseModel

router = APIRouter()

# --- Auth ---

@router.post("/auth/login")
@router.post("/auth/token")
def login(form_data: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.username == form_data.username)).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/users/me")
def read_users_me(current_user: str = Depends(get_current_user)):
    return {"username": current_user, "role": "admin"} # Mock role

# --- Settings ---

class SettingsUpdate(BaseModel):
    customer_id: Optional[str] = None
    smtp_server: Optional[str] = None
    smtp_port: Optional[str] = None
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    alert_email: Optional[str] = None
    log_retention_months: Optional[int] = None

@router.get("/settings")
def get_settings(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    settings = session.exec(select(Settings)).first()
    
    # Initialize if missing
    if not settings:
        settings = Settings(customer_id=str(uuid.uuid4()))
        session.add(settings)
        session.commit()
        session.refresh(settings)
    
    # Access default checks (migration from CUST-001)
    # If explicitly "CUST-001" (default in model), replace with UUID
    if settings.customer_id == "CUST-001":
        settings.customer_id = str(uuid.uuid4())
        session.add(settings)
        session.commit()
        session.refresh(settings)
        
    return settings

@router.post("/settings")
def update_settings(
    settings_data: SettingsUpdate,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    settings = session.exec(select(Settings)).first()
    if not settings:
        settings = Settings()
        session.add(settings)
        session.commit()
        session.refresh(settings)
    
    # Update only provided fields
    update_data = settings_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            setattr(settings, key, value)
    
    session.add(settings)
    session.commit()
    session.refresh(settings)
    return settings

# --- Custom Lists ---

class CustomListItemCreate(BaseModel):
    ioc_value: str
    list_type: str = "blacklist"
    description: Optional[str] = None
    shared_with_cloud: bool = False

@router.get("/lists/custom")
def get_custom_lists(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    return session.exec(select(CustomList)).all()

@router.post("/lists/custom")
def add_custom_list_item(
    item_data: CustomListItemCreate,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # 1. Validation: Check IP, CIDR, or Domain format using the helper function
    val = item_data.ioc_value.strip()
    
    is_valid, error_msg = validate_ioc_value(val)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # 2. Validation: Check valid list type
    list_type_str = item_data.list_type.lower()
    if list_type_str not in ["blacklist", "whitelist"]:
        list_type_str = "blacklist" # Fallback or error? Let's fallback but user said "whitelist eklemede sorun var", so ensure we capture it.
    
    list_type = ListType.BLACKLIST if list_type_str == "blacklist" else ListType.WHITELIST

    # Check for duplicate
    existing = session.exec(select(CustomList).where(CustomList.ioc_value == val)).first()
    if existing:
        raise HTTPException(status_code=400, detail="IP already exists in a list.")

    settings = session.exec(select(Settings)).first()
    customer_id = settings.customer_id if settings else "UNKNOWN"

    item = CustomList(
        customer_id=customer_id,
        list_type=list_type,
        ioc_value=val,
        description=item_data.description,
        shared_with_cloud=item_data.shared_with_cloud
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    
    # If Shared, we should trigger a sync?
    # Or rely on the manual sync / periodic sync.
    # Requirement: "Blacklist Başlığının hemen altında bu listeyi paylaş checkbox ı olacak. İşaretlenirse bu liste de Cloud sunucuya iletilecek"
    # We will let the `trigger_sync` handle the actual upload, but we just ensured it's saved correctly.
    
    return item

@router.delete("/lists/custom/{item_id}")
def delete_custom_list_item(item_id: int, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    item = session.get(CustomList, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    session.delete(item)
    session.commit()
    return {"status": "deleted"}

# --- Import/Export ---

def validate_ioc_value(val: str) -> tuple:
    """Validate IP, CIDR, or Domain format. Returns (is_valid, error_message)"""
    val = val.strip()
    
    # IP pattern (simple IPv4)
    ip_pattern = r"^(\d{1,3}\.){3}\d{1,3}$"
    # CIDR pattern (IPv4/prefix)
    cidr_pattern = r"^(\d{1,3}\.){3}\d{1,3}/\d{1,2}$"
    # Domain pattern
    domain_pattern = r"^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
    
    if re.match(ip_pattern, val):
        parts = val.split(".")
        if all(0 <= int(p) <= 255 for p in parts):
            return (True, None)
        return (False, f"Invalid IP address: {val} (octets must be 0-255)")
    
    if re.match(cidr_pattern, val):
        ip_part, prefix = val.rsplit("/", 1)
        parts = ip_part.split(".")
        if all(0 <= int(p) <= 255 for p in parts) and 0 <= int(prefix) <= 32:
            return (True, None)
        return (False, f"Invalid CIDR: {val}")
    
    if re.match(domain_pattern, val):
        return (True, None)
    
    return (False, f"Invalid format: {val}. Must be IP, CIDR (e.g., 10.0.0.0/24), or domain.")

@router.post("/lists/custom/import")
async def import_custom_list(
    file: UploadFile = File(...),
    target_list: Optional[str] = Query("blacklist", description="Target list type: blacklist or whitelist"),
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    contents = await file.read()
    filename = file.filename.lower()
    
    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(contents))
        elif filename.endswith((".xls", ".xlsx")):
            df = pd.read_excel(io.BytesIO(contents))
        elif filename.endswith(".json"):
            data = json.loads(contents)
            df = pd.DataFrame(data)
        else:
             raise HTTPException(status_code=400, detail="Unsupported file format. Use CSV, Excel, or JSON.")
             
        # Normalize columns
        df.columns = [c.lower().strip() for c in df.columns]
        
        # Check for required column
        value_col = None
        for col in ['value', 'ip', 'domain', 'ioc', 'ioc_value']:
            if col in df.columns:
                value_col = col
                break
        
        if not value_col:
             raise HTTPException(status_code=400, detail="Missing required column: 'value', 'ip', or 'domain'")

        # Use target_list from form, default to blacklist
        list_type = ListType.WHITELIST if 'white' in target_list.lower() else ListType.BLACKLIST

        count = 0
        skipped = 0
        errors = []
        
        settings = session.exec(select(Settings)).first()
        customer_id = settings.customer_id if settings else "UNKNOWN"
        
        for idx, row in df.iterrows():
            val = str(row[value_col]).strip()
            if not val or val.lower() == 'nan': 
                continue
            
            # Strict validation
            is_valid, error_msg = validate_ioc_value(val)
            if not is_valid:
                errors.append(error_msg)
                skipped += 1
                continue
            
            desc = row.get('description', None)
            if pd.isna(desc): desc = None
            
            # Check duplicate
            existing = session.exec(select(CustomList).where(CustomList.ioc_value == val)).first()
            if not existing:
                new_item = CustomList(
                    customer_id=customer_id,
                    list_type=list_type,
                    ioc_value=val,
                    description=desc,
                    shared_with_cloud=False
                )
                session.add(new_item)
                count += 1
            else:
                skipped += 1
        
        session.commit()
        
        result = {"status": "success", "imported_count": count, "skipped_count": skipped}
        if errors and len(errors) <= 5:
            result["validation_errors"] = errors
        elif errors:
            result["validation_errors"] = errors[:5] + [f"... and {len(errors) - 5} more"]
        
        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Import failed: {str(e)}")


# --- EDL ---
# EDL endpoints are PUBLIC (no auth) - accessed by firewalls
@router.get("/edl/{list_name}")
def get_edl(list_name: str, session: Session = Depends(get_session)):
    # ... (Same as before) ...
    # Parse extension
    list_type_param = list_name
    fmt = "txt"
    if list_name.endswith(".json"):
        list_type_param = list_name[:-5]
        fmt = "json"
    elif list_name.endswith(".txt"):
        list_type_param = list_name[:-4]
        fmt = "txt"
        
    settings = session.exec(select(Settings)).first()
    if not settings:
        settings = Settings() 

    # Check if enabled
    enabled = False
    if list_type_param == "iplist" and settings.edl_iplist: enabled = True
    elif list_type_param == "domainlist" and settings.edl_domainlist: enabled = True
    elif list_type_param == "usomip" and settings.edl_usomip: enabled = True
    elif list_type_param == "hashlist": enabled = True
    elif list_type_param == "CustomBlackList" and settings.edl_custom_blacklist: enabled = True
    elif list_type_param == "CustomWhiteList" and settings.edl_custom_whitelist: enabled = True
    
    if not enabled:
        return [] if fmt == "json" else PlainTextResponse("")



    # Whitelist Logic: Load all whitelisted items (Normalized)
    whitelisted_items = set()
    whitelist_objs = session.exec(select(CustomList).where(CustomList.list_type == ListType.WHITELIST)).all()
    for w in whitelist_objs:
        if w.ioc_value:
            whitelisted_items.add(w.ioc_value.strip().lower())

    items_list = []
    
    if list_type_param == "CustomBlackList":
        items = session.exec(select(CustomList).where(CustomList.list_type == ListType.BLACKLIST)).all()
        # Filter out whitelisted items (Case-insensitive)
        items_list = [item.ioc_value for item in items if item.ioc_value and item.ioc_value.strip().lower() not in whitelisted_items]
    elif list_type_param == "CustomWhiteList":
        items = session.exec(select(CustomList).where(CustomList.list_type == ListType.WHITELIST)).all()
        items_list = [item.ioc_value for item in items]
    elif list_type_param in ["iplist", "domainlist", "usomip", "hashlist"]:
        try:
            with open(f"downloads/{list_type_param}.txt", "r") as f:
                # Filter out whitelisted items (Case-insensitive)
                items_list = [line.strip() for line in f.readlines() if line.strip() and line.strip().lower() not in whitelisted_items]
        except FileNotFoundError:
            items_list = []

    
    if fmt == "json":
        return items_list
    else:
        return PlainTextResponse("\n".join(items_list))

@router.get("/firewall/stats")
def get_firewall_stats(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    return {"edl_iplist_hits": 120, "edl_domainlist_hits": 45, "edl_custom_blacklist_hits": 10}

@router.post("/sync")
def trigger_sync(session: Session = Depends(get_session)):
    """
    Computes pending sync items and manually pushes them to Cloud via SyncService logic.
    Note: For simplicity, this endpoint just triggers a 'Download' flag for now, 
    since direct upload is handled by the background SyncService.
    
    If we want immediate upload, we should invoke SyncService methods directly here.
    """
    # Trigger download
    system_status.trigger_download = True

    # Use SyncService logic for immediate push?
    # Ideally we'd reuse the service but it's running in a thread.
    # We'll just return success and let the background service or next poll handle it.
    # OR we can manually do a single pass here.
    
    # Simple pass re-using the logic (optional but useful for 'Sync Now' button)
    # We would need to instantiate SyncService or refactor it to static methods.
    # checking imports...
    from backend.onprem.sync_service import SyncService
    svc = SyncService()
    svc.sync_data() # This runs synchronously here
    
    return {"status": "success", "details": "Sync cycle triggered manually."}

@router.get("/warnings")
def get_warnings(current_user: str = Depends(get_current_user)):
    return system_status.active_warnings

# --- Restored Dashboard Endpoints ---

@router.get("/dashboard/stats")
def get_dashboard_stats(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    total_logs = session.exec(select(func.count(ThreatLog.id))).one()
    
    yesterday = get_istanbul_time() - timedelta(hours=24)
    logs_24h = session.exec(select(func.count(ThreatLog.id)).where(ThreatLog.log_datetime >= yesterday)).one()
    
    threats = session.exec(select(func.count(ThreatLog.id)).where(ThreatLog.severity.in_(["high", "critical"]))).one()
    
    # Unique countries. SQLite distinct count fix
    try:
        countries = session.exec(select(ThreatLog.source_country).distinct()).all()
        unique_countries = len([c for c in countries if c])
    except:
        unique_countries = 0

    return {
        "total_logs": total_logs,
        "logs_24h": logs_24h,
        "threats_detected": threats,
        "unique_countries": unique_countries,
        "last_cloud_sync": system_status.last_cloud_download.isoformat() if system_status.last_cloud_download else None
    }

@router.get("/dashboard/charts/{chart_type}")
def get_chart_data(
    chart_type: str, 
    period: Optional[str] = "daily",
    session: Session = Depends(get_session), 
    current_user: str = Depends(get_current_user)
):
    data = []
    
    if chart_type == "severity":
        results = session.exec(select(ThreatLog.severity, func.count(ThreatLog.id)).group_by(ThreatLog.severity)).all()
        # Frontend expects 'name' and 'value'
        data = [{"name": r[0], "value": r[1]} for r in results]
        if not data: data = [{"name": "info", "value": 0}]

    elif chart_type == "attack_type":
        results = session.exec(select(ThreatLog.type, func.count(ThreatLog.id)).group_by(ThreatLog.type)).all()
        data = [{"name": r[0] if r[0] else "Unknown", "value": r[1]} for r in results]

    elif chart_type == "country":
        results = session.exec(select(ThreatLog.source_country, func.count(ThreatLog.id)).group_by(ThreatLog.source_country)).all()
        data = [{"name": r[0] if r[0] else "Unknown", "value": r[1]} for r in results]

    elif chart_type == "log_volume":
        period = period.lower() if period else "daily"
        
        if period == "monthly":
            # Last 6 months aggregation
            since = get_istanbul_time() - timedelta(days=180)
            # Optimization: Use SQL count if possible, but SQLite date functions can be tricky across environments
            # For robustness in this MVP, we stick to Python-side aggr but optimize query to only fetch datetime
            logs = session.exec(select(ThreatLog.log_datetime).where(ThreatLog.log_datetime >= since)).all()
            
            counts = {}
            # Initialize last 6 months
            for i in range(6):
                d = get_istanbul_time() - timedelta(days=30*i)
                key = f"{d.year}-{d.month:02d}"
                # Month name
                counts[key] = {"name": d.strftime("%b"), "logs": 0, "sort": key}
            
            for log_dt in logs:
                # Convert to Istanbul Time before bucketing
                local_dt = log_dt + timedelta(hours=3)
                month_key = f"{local_dt.year}-{local_dt.month:02d}"
                if month_key in counts:
                    counts[month_key]["logs"] += 1
            
            data = sorted(counts.values(), key=lambda x: x["sort"])
            data = [{"name": d["name"], "logs": d["logs"]} for d in data]

        else:
            # Daily - last 7 days aggregation
            since = get_istanbul_time().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=6)
            logs = session.exec(select(ThreatLog.log_datetime).where(ThreatLog.log_datetime >= since)).all()
            
            counts = {}
            # Initialize last 7 days
            for i in range(7):
                d = since + timedelta(days=i)
                key = d.strftime("%Y-%m-%d")
                counts[key] = {"name": d.strftime("%a"), "logs": 0, "sort": key}

            for log_dt in logs:
                # Convert to Istanbul Time before bucketing
                local_dt = log_dt + timedelta(hours=3)
                day_key = local_dt.strftime("%Y-%m-%d")
                if day_key in counts:
                    counts[day_key]["logs"] += 1
            
            data = sorted(counts.values(), key=lambda x: x["sort"])
            data = [{"name": d["name"], "logs": d["logs"]} for d in data]

    return data


# --- Smart Lists (ThreatLog Rules) ---

class ThreatLogRuleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    filter_severity: Optional[str] = None  # critical, high...
    filter_log_type: Optional[str] = None
    filter_source_country: Optional[str] = None
    filter_source_ip: Optional[str] = None
    filter_threat_name: Optional[str] = None
    is_blocking: bool = False

@router.get("/lists/rules")
def get_smart_lists(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    from backend.shared.models import ThreatLogRule
    import re
    rules = session.exec(select(ThreatLogRule)).all()
    # Augment with file URL using actual rule name
    result = []
    for r in rules:
        r_dict = r.model_dump()
        # Sanitize name for filename (replace non-alphanumeric with underscore)
        safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', r.name or f"smart_{r.id}")[:50]
        r_dict["file_url"] = f"http://172.16.102.22:9000/txt/{safe_name}.txt"
        
        # Regenerate file to ensure it exists with correct name
        try:
            _regenerate_smart_list_file(r, session)
        except:
            pass
            
        result.append(r_dict)
    return result

def _regenerate_smart_list_file(rule, session):
    """Helper to regenerate smart list file for a rule"""
    import os
    import re as regex
    
    # Build query based on rule filters
    query = select(ThreatLog.source_ip).distinct()
    
    if rule.filter_severity:
        query = query.where(ThreatLog.severity == rule.filter_severity)
    if rule.filter_log_type:
        query = query.where(ThreatLog.type == rule.filter_log_type)
    if rule.filter_source_country:
        query = query.where(ThreatLog.source_country == rule.filter_source_country)
    if rule.filter_threat_name:
        query = query.where(ThreatLog.threat_id_name.contains(rule.filter_threat_name))
    if rule.filter_source_ip:
        query = query.where(ThreatLog.source_ip.contains(rule.filter_source_ip))
    
    ips = session.exec(query).all()
    
    # Write to file with sanitized rule name
    safe_name = regex.sub(r'[^a-zA-Z0-9_-]', '_', rule.name or f"smart_{rule.id}")[:50]
    filename = f"{safe_name}.txt"
    filepath = os.path.join(os.getcwd(), "downloads", filename)
    
    with open(filepath, "w") as f:
        f.write("\n".join(str(ip) for ip in ips))
    
    return filepath

@router.get("/lists/rules/{rule_id}")
def get_smart_list_with_logs(
    rule_id: int,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get a smart list rule with matching threat logs"""
    from backend.shared.models import ThreatLogRule
    
    rule = session.get(ThreatLogRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Build query based on rule filters
    query = select(ThreatLog)
    
    if rule.filter_severity:
        query = query.where(ThreatLog.severity == rule.filter_severity)
    if rule.filter_log_type:
        query = query.where(ThreatLog.type == rule.filter_log_type)
    if rule.filter_source_country:
        query = query.where(ThreatLog.source_country == rule.filter_source_country)
    if rule.filter_threat_name:
        query = query.where(ThreatLog.threat_id_name.contains(rule.filter_threat_name))
    if rule.filter_source_ip:
        query = query.where(ThreatLog.source_ip.contains(rule.filter_source_ip))
    
    logs = session.exec(query.order_by(ThreatLog.log_datetime.desc()).limit(100)).all()
    
    return {
        "rule": rule,
        "logs": logs
    }

@router.post("/lists/rules")
def create_smart_list(
    rule_data: ThreatLogRuleCreate,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    from backend.shared.models import ThreatLogRule
    
    # Create Rule
    rule = ThreatLogRule(
        name=rule_data.name,
        description=rule_data.description,
        filter_severity=rule_data.filter_severity,
        filter_log_type=rule_data.filter_log_type,
        filter_source_country=rule_data.filter_source_country,
        filter_source_ip=rule_data.filter_source_ip,
        filter_threat_name=rule_data.filter_threat_name,
        is_blocking=rule_data.is_blocking,
        created_by=current_user
    )
    session.add(rule)
    session.commit()
    session.refresh(rule)
    
    # Generate Logic
    # 1. Query Logs matching logic
    query = select(ThreatLog.source_ip).distinct()
    
    if rule.filter_severity:
        query = query.where(ThreatLog.severity == rule.filter_severity)
    if rule.filter_log_type:
        query = query.where(ThreatLog.type == rule.filter_log_type)
    if rule.filter_source_country:
        query = query.where(ThreatLog.source_country == rule.filter_source_country)
    if rule.filter_threat_name:
        query = query.where(ThreatLog.threat_id_name.contains(rule.filter_threat_name))
    if rule.filter_source_ip:
        # Simple contains or exact match? 'contains' is safer for now
        query = query.where(ThreatLog.source_ip.contains(rule.filter_source_ip))
        
    ips = session.exec(query).all()
    
    # 2. Write to File with sanitized rule name
    import os
    import re as regex
    safe_name = regex.sub(r'[^a-zA-Z0-9_-]', '_', rule.name or f"smart_{rule.id}")[:50]
    filename = f"{safe_name}.txt"
    filepath = os.path.join(os.getcwd(), "downloads", filename)
    
    try:
        with open(filepath, "w") as f:
            f.write("\n".join(ips))
    except Exception as e:
        print(f"Failed to write Smart List file: {e}")
        # Non-blocking error, but good to know
    
    return rule

@router.delete("/lists/rules/{rule_id}")
def delete_smart_list(
    rule_id: int,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    from backend.shared.models import ThreatLogRule
    import os
    import re as regex

    rule = session.get(ThreatLogRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")

    # Delete the generated file if it exists
    safe_name = regex.sub(r'[^a-zA-Z0-9_-]', '_', rule.name or f"smart_{rule.id}")[:50]
    filename = f"{safe_name}.txt"
    filepath = os.path.join(os.getcwd(), "downloads", filename)
    
    if os.path.exists(filepath):
        try:
            os.remove(filepath)
        except OSError:
            pass

    session.delete(rule)
    session.commit()
    return {"status": "deleted"}

@router.get("/dashboard/edl_stats")
def get_edl_stats(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    """Get EDL file paths and entry counts for Published EDLs widget"""
    import os
    import re as regex
    from backend.shared.models import ThreatLogRule
    
    base_url = "http://172.16.102.22:9000"  # Full server URL
    edl_lists = [
        {"name": "IP Blacklist", "path": "/edl/iplist.txt", "file": "downloads/iplist.txt", "type": "Static"},
        {"name": "Domain Blacklist", "path": "/edl/domainlist.txt", "file": "downloads/domainlist.txt", "type": "Static"},
        {"name": "USOM IP List", "path": "/edl/usomip.txt", "file": "downloads/usomip.txt", "type": "Static"},
        {"name": "Custom Blacklist", "path": "/edl/CustomBlackList", "file": None, "list_type": "blacklist", "type": "Static"},
        {"name": "Custom Whitelist", "path": "/edl/CustomWhiteList", "file": None, "list_type": "whitelist", "type": "Static"},
    ]
    
    # Add Smart Lists (ThreatLogRules)
    smart_lists = session.exec(select(ThreatLogRule)).all()
    for sl in smart_lists:
        safe_name = regex.sub(r'[^a-zA-Z0-9_-]', '_', sl.name or f"smart_{sl.id}")[:50]
        # Check if file exists to get count
        filename = f"{safe_name}.txt"
        filepath = os.path.join(os.getcwd(), "downloads", filename)
        count = 0
        if os.path.exists(filepath):
             with open(filepath, "r") as f:
                  count = len([line for line in f.readlines() if line.strip()])
                  
        edl_lists.append({
            "name": f"Smart List: {sl.name}",
            "path": f"/txt/{safe_name}.txt",
            "file": None, # Handled above
            "count": count,
            "type": "Dynamic"
        })

    result = []
    for edl in edl_lists:
        count = edl.get("count", 0)
        if "count" not in edl: # If not set above (for standard static lists)
            if edl.get("file"):
                try:
                    if os.path.exists(edl["file"]):
                        with open(edl["file"], "r") as f:
                            count = len([line for line in f.readlines() if line.strip()])
                except:
                    count = 0
            elif edl.get("list_type"):
                lt = ListType.BLACKLIST if edl["list_type"] == "blacklist" else ListType.WHITELIST
                count = session.exec(select(func.count(CustomList.id)).where(CustomList.list_type == lt)).one()
        
        result.append({
            "name": edl["name"],
            "path": f"{base_url}{edl['path']}",
            "url": f"{base_url}{edl['path']}",
            "count": count,
            "type": edl.get("type", "Static")
        })
    
    # Strictly sort by name
    result.sort(key=lambda x: x["name"].lower())
    
    return result

@router.get("/dashboard/top_attacks")
def get_top_attacks(session: Session = Depends(get_session), current_user: str = Depends(get_current_user)):
    results = session.exec(select(ThreatLog.threat_id_name, func.count(ThreatLog.id)).group_by(ThreatLog.threat_id_name).order_by(func.count(ThreatLog.id).desc()).limit(5)).all()
    # Handle potentially bad data
    data = [{"attackId": r[0] or "Unknown", "name": r[0] or "Unknown", "count": r[1]} for r in results]
    return data

@router.get("/system/status")
def get_system_status(current_user: str = Depends(get_current_user)):
    return {
        "tunnel_active": True, # Pending frontend removal, just hardcode true or ignore
        "last_cloud_download": system_status.last_cloud_download.isoformat() if system_status.last_cloud_download else None,
        "last_cloud_sync": system_status.last_cloud_download.isoformat() if system_status.last_cloud_download else None, 
        "integration_status": system_status.integration_status
    }

@router.get("/logs/threats")
def get_threat_logs(
    search: Optional[str] = None,
    filter: Optional[str] = "all",  # 'all', 'local', 'gip', 'gdomain'
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Special Handling for Global Feeds (Rich Metadata + Exclusion)
    if filter in ["gip", "gdomain"]:
        logs = []
        try:
            with open("downloads/global_feeds.json", "r") as f:
                feed_data = json.load(f)
                
            # Pre-fetch Local IPs for Exclusion (Only for GIP)
            local_ips = set()
            if filter == "gip":
                # Get IPs from ThreatLog (Manual/Auto)
                local_threats = session.exec(select(ThreatLog.source_ip).distinct()).all()
                for ip in local_threats:
                    if ip: local_ips.add(ip)
                
                # Get IPs from Custom Lists
                custom_items = session.exec(select(CustomList.ioc_value)).all()
                for item in custom_items:
                     if item: local_ips.add(item)

            # Filter and Parse
            filtered_feed = []
            target_type = "ip" if filter == "gip" else "domain"
            
            for item in feed_data:
                if item.get("ioc_type") != target_type:
                    continue
                
                val = item.get("ioc_value")
                if not val: continue
                
                # EXCLUSION RULE: If it's a GIP and we have it locally, skip it.
                if filter == "gip" and val in local_ips:
                    continue
                    
                filtered_feed.append(item)

            # Pagination / Slicing (Top 500)
            if search:
                filtered_feed = [x for x in filtered_feed if search in x.get("ioc_value", "")]
            
            for idx, item in enumerate(filtered_feed[:500]):
                val = item.get("ioc_value")
                
                # Parse Sources (Double encoded JSON)
                sources_raw = item.get("sources", "[]")
                source_names = []
                try:
                    if isinstance(sources_raw, str):
                        s_list = json.loads(sources_raw)
                        if isinstance(s_list, list):
                            source_names = [s.get("name") for s in s_list if s.get("name")]
                except:
                    pass
                
                if not source_names:
                     # Fallback if parsing failed or empty
                     source_names = ["Global Feed"]

                source_str = ", ".join(source_names)
                
                # Parse Times
                last_seen_str = item.get("last_seen")
                first_seen_str = item.get("first_seen")
                last_seen_dt = get_istanbul_time()
                first_seen_dt = get_istanbul_time()
                
                try:
                    if last_seen_str: last_seen_dt = datetime.fromisoformat(last_seen_str)
                    if first_seen_str: first_seen_dt = datetime.fromisoformat(first_seen_str)
                except:
                    pass # Keep default
                
                # Determine Severity based on Reputation or Sources
                rep_score = item.get("reputation_score", 0)
                sev = Severity.MEDIUM
                if rep_score >= 80 or "USOM" in source_names: sev = Severity.CRITICAL
                elif rep_score >= 50: sev = Severity.HIGH
                elif rep_score < 20: sev = Severity.LOW

                log_entry = ThreatLog(
                    id=idx + 100000, # Offset ID
                    source_ip=val, # Map Value (IP or Domain) to Source IP for visibility
                    malicious_domain=val if filter == "gdomain" else None,
                    threat_id_name=source_str, 
                    severity=sev,
                    type=LogType.OTHER,
                    source_country="Global",
                    last_seen=last_seen_dt,
                    log_datetime=first_seen_dt,
                    source_flag=SourceFlag.AUTO,
                    count=item.get("hit_count", 1),
                    customer_id="CLOUD",
                    device_id="CLOUD"
                )
                logs.append(log_entry)
                
        except (FileNotFoundError, json.JSONDecodeError):
            pass # Return empty list if file missing or corrupt
            
        return logs

    query = select(ThreatLog).order_by(ThreatLog.last_seen.desc())
    
    if search:
        query = query.where(
            (ThreatLog.source_ip.contains(search)) | 
            (ThreatLog.threat_id_name.contains(search))
        )
    
    # Apply filter based on source_flag and type
    if filter == "local":
        # Local logs from this customer's devices (Manual / Blacklist) - AGGREGATED VIEW
        # Group by Source IP, Threat Name, Severity, Type, Country
        query = select(
            ThreatLog.source_ip,
            ThreatLog.threat_id_name,
            ThreatLog.severity,
            ThreatLog.type,
            ThreatLog.source_country,
            ThreatLog.malicious_domain,
            func.sum(ThreatLog.count).label("count"),
            func.max(ThreatLog.last_seen).label("last_seen"),
            func.min(ThreatLog.log_datetime).label("log_datetime"), # First seen
            func.max(ThreatLog.id).label("id") # Valid ID for key
        ).where(
            (ThreatLog.source_flag == SourceFlag.MANUAL) | (ThreatLog.source_flag == SourceFlag.AUTO)
        )
        
        if search:
             query = query.where(
                (ThreatLog.source_ip.contains(search)) | 
                (ThreatLog.threat_id_name.contains(search))
            )
            
        query = query.group_by(
            ThreatLog.source_ip,
            ThreatLog.threat_id_name,
            ThreatLog.severity,
            ThreatLog.type,
            ThreatLog.source_country,
            ThreatLog.malicious_domain
        ).order_by(func.max(ThreatLog.last_seen).desc())
        
        results = session.exec(query).all()
        
        # Convert to list of dicts that match the frontend expectation
        logs = []
        for r in results:
            logs.append(ThreatLog(
                id=r.id,
                source_ip=r.source_ip,
                threat_id_name=r.threat_id_name,
                severity=r.severity,
                type=r.type,
                source_country=r.source_country,
                malicious_domain=r.malicious_domain,
                count=r.count,
                last_seen=r.last_seen,
                log_datetime=r.log_datetime,
                source_flag=SourceFlag.MANUAL,
                customer_id="AGGREGATED", # Dummy
                device_id="AGGREGATED" # Dummy
            ))
        return logs

    elif filter == "gip":
        # Global IP logs (Auto from devices, IP-based)
        query = query.where(
            (ThreatLog.source_flag == SourceFlag.AUTO) & 
            (ThreatLog.source_ip.isnot(None))
        )
    elif filter == "gdomain":
        # Global Domain logs (Auto from devices, Domain-based)
        query = query.where(
            (ThreatLog.source_flag == SourceFlag.AUTO) & 
            (ThreatLog.malicious_domain.isnot(None))
        )
    # 'all' - no additional filter
        
    logs = session.exec(query).all()
    return logs

class FPReportCreate(BaseModel):
    ioc_value: str
    reason: str

@router.post("/false-positive")
def report_false_positive(
    report: FPReportCreate,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    settings = session.exec(select(Settings)).first()
    customer_id = settings.customer_id if settings else "UNKNOWN"

    new_report = FalsePositiveReport(
        ioc_value=report.ioc_value,
        reason=report.reason,
        customer_id=customer_id,
        status=FalsePositiveStatus.PENDING
    )
    session.add(new_report)
    session.commit()
    session.refresh(new_report)
    return new_report
