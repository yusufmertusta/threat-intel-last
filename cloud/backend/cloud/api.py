from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select, func, SQLModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from fastapi.responses import JSONResponse, Response

from backend.cloud.database import get_session
from backend.shared.models import AggregatedIOC, IOCType, FalsePositiveReport, FalsePositiveStatus, OSINTSource, CustomList, ListType, User, SourceFlag, CustomListRule, CustomListStatus
from backend.shared.auth import get_password_hash, verify_password, create_access_token, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES
from backend.cloud.stix_export import generate_stix_bundle
from backend.cloud.reputation_worker import ReputationWorker
import json
import re

# Start Worker
worker = ReputationWorker(interval_seconds=300) # 5 mins for demo
worker.start()

router = APIRouter()

@router.post("/auth/register")
def register(username: str, password: str, role: str = "cloud_admin", session: Session = Depends(get_session)):
    # Check if user exists
    existing_user = session.exec(select(User).where(User.username == username)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # Create user with hashed password
    user = User(
        username=username,
        hashed_password=get_password_hash(password),
        role=role
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"status": "registered", "username": user.username}

@router.post("/auth/login")
@router.post("/auth/token")
def login(form_data: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.username == form_data.username)).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# --- Ingestion ---

@router.post("/ingest")
@router.post("/ingest")
def ingest_data(data: List[dict], current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    """
    Ingests ThreatLogs from On-Prem and aggregates them into AggregatedIOCs.
    """
    count = 0
    for log in data:
        # Extract IOC (IP or Domain)
        # Simplified logic: assume 'threat_id_name' contains the IOC or 'source_ip' is the IOC
        # For this system, let's assume we are aggregating Source IPs that are malicious
        
        ioc_value = log.get("source_ip")
        if not ioc_value:
            continue
            

        # Extract Timestamp
        log_time_val = log.get("log_datetime") or log.get("last_seen")
        last_seen_dt = datetime.utcnow()
        if log_time_val:
            try:
                if isinstance(log_time_val, str):
                    # Handle typical ISO strings
                    last_seen_dt = datetime.fromisoformat(log_time_val.replace('Z', '+00:00'))
                elif isinstance(log_time_val, datetime):
                    last_seen_dt = log_time_val
            except:
                pass

        # Validate/Override Customer ID
        # If authenticated via API Key, trust the key's customer_id if available
        if current_user.customer_id:
            customer_id = current_user.customer_id
        else:
            customer_id = log.get("customer_id", "UNKNOWN")
            
        source_name = f"ThreatLog-{customer_id}"
        
        # Check if exists
        existing = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == ioc_value)).first()
        
        if existing:
            # Update last_seen only if new log is newer
            if last_seen_dt > existing.last_seen:
                existing.last_seen = last_seen_dt
            
            # Update reputation (simple increment for now)
            existing.reputation_score = min(existing.reputation_score + 5, 100)
            
            # Update Sources
            try:
                current_sources = json.loads(existing.sources) if existing.sources else []
            except:
                current_sources = []
            
            # Check if this source exists
            # Requirement: "Sources can only take a single value"
            # So we effectively overwrite the sources with the current one, 
            # ensuring it's always just the latest single source.
            
            new_sources = [{"name": source_name, "type": "OnPrem", "trusted": True}]
            existing.sources = json.dumps(new_sources)
            
            session.add(existing)
        else:
            # Determine Type
            ioc_type = IOCType.IP
            if re.match(r"^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$", ioc_value) and not re.match(r"^(\d{1,3}\.){3}\d{1,3}$", ioc_value):
                 ioc_type = IOCType.DOMAIN
            # Hash check (simple length check for MD5/SHA)
            elif len(ioc_value) in [32, 40, 64]:
                 ioc_type = IOCType.HASH

            new_ioc = AggregatedIOC(
                ioc_value=ioc_value,
                ioc_type=ioc_type, 
                first_seen=last_seen_dt,
                last_seen=last_seen_dt,
                reputation_score=50, # Initial score
                sources=json.dumps([{"name": source_name, "type": "OnPrem", "trusted": True}]),
                source_flag=SourceFlag.AUTO # 'A' for Device Logs
            )
            session.add(new_ioc)
        count += 1
    
    session.commit()
    return {"status": "received", "processed_count": count}

# --- IOC Management ---

@router.get("/iocs")
def get_iocs(
    skip: int = 0,
    limit: int = 50,
    ioc_type: str = None,
    min_reputation: int = None,
    max_reputation: int = None,
    search: str = None,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Return paginated aggregated IOCs with filtering"""
    query = select(AggregatedIOC).order_by(AggregatedIOC.last_seen.desc())
    
    # Apply filters
    if ioc_type:
        try:
            type_enum = IOCType(ioc_type.lower())
            query = query.where(AggregatedIOC.ioc_type == type_enum)
        except ValueError:
            pass
    
    if min_reputation is not None:
        query = query.where(AggregatedIOC.reputation_score >= min_reputation)
    
    if max_reputation is not None:
        query = query.where(AggregatedIOC.reputation_score <= max_reputation)
    
    if search:
        query = query.where(AggregatedIOC.ioc_value.contains(search))
    
    # Get total count
    total = session.exec(select(func.count()).select_from(AggregatedIOC)).one()
    
    # Apply pagination
    query = query.offset(skip).limit(limit)
    iocs = session.exec(query).all()
    
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "iocs": [ioc.model_dump() for ioc in iocs]
    }

@router.delete("/iocs/{ioc_id}")
def delete_ioc(ioc_id: int, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    ioc = session.get(AggregatedIOC, ioc_id)
    if not ioc:
        raise HTTPException(status_code=404, detail="IOC not found")
    
    session.delete(ioc)
    session.commit()
    session.delete(ioc)
    session.commit()
    return {"status": "deleted", "id": ioc_id}

@router.get("/iocs/export/csv")
def export_iocs_csv(
    ioc_type: str = None,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    query = select(AggregatedIOC)
    if ioc_type:
        try:
            type_enum = IOCType(ioc_type.lower())
            query = query.where(AggregatedIOC.ioc_type == type_enum)
        except ValueError: pass
        
    iocs = session.exec(query).all()
    
    # Generate CSV
    import csv
    from io import StringIO
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['ioc_value', 'ioc_type', 'reputation_score', 'first_seen', 'last_seen', 'sources'])
    
    for ioc in iocs:
        writer.writerow([
            ioc.ioc_value,
            ioc.ioc_type,
            ioc.reputation_score,
            ioc.first_seen,
            ioc.last_seen,
            ioc.sources
        ])
        
    output.seek(0)
    return Response(content=output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=iocs.csv"})

@router.get("/iocs/export/json")
def export_iocs_json(
    ioc_type: str = None,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    query = select(AggregatedIOC)
    if ioc_type:
        try:
            type_enum = IOCType(ioc_type.lower())
            query = query.where(AggregatedIOC.ioc_type == type_enum)
        except ValueError: pass
        
    iocs = session.exec(query).all()
    data = [ioc.model_dump(mode='json') for ioc in iocs]
    
    return Response(content=json.dumps(data, indent=2), media_type="application/json", headers={"Content-Disposition": "attachment; filename=iocs.json"})

@router.get("/iocs/export/txt")
def export_iocs_txt(
    ioc_type: str = None,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    query = select(AggregatedIOC)
    if ioc_type:
        try:
            type_enum = IOCType(ioc_type.lower())
            query = query.where(AggregatedIOC.ioc_type == type_enum)
        except ValueError: pass
        
    iocs = session.exec(query).all()
    content = "\n".join([ioc.ioc_value for ioc in iocs])
    
    return Response(content=content, media_type="text/plain", headers={"Content-Disposition": "attachment; filename=iocs.txt"})

# --- Dashboard ---

@router.get("/dashboard/stats")
def get_stats(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    total_iocs = session.exec(select(func.count(AggregatedIOC.id))).one()
    
    # On-Prem instances count (in real app, we'd track registered agents)
    onprem_instances = 1 
    
    osint_sources = session.exec(select(func.count(OSINTSource.id))).one()
    
    fp_queue = session.exec(select(func.count(FalsePositiveReport.id)).where(FalsePositiveReport.status == FalsePositiveStatus.PENDING)).one()

    # Calculate Breakdown
    total_ip = session.exec(select(func.count(AggregatedIOC.id)).where(AggregatedIOC.ioc_type == IOCType.IP)).one()
    total_domain = session.exec(select(func.count(AggregatedIOC.id)).where(AggregatedIOC.ioc_type == IOCType.DOMAIN)).one()
    total_hash = session.exec(select(func.count(AggregatedIOC.id)).where(AggregatedIOC.ioc_type == IOCType.HASH)).one()

    return {
        "total_iocs": total_iocs,
        "onprem_instances": onprem_instances,
        "osint_sources": osint_sources,
        "fp_queue": fp_queue,
        "total_ip": total_ip,
        "total_domain": total_domain,
        "total_hash": total_hash
    }

@router.get("/dashboard/charts/{chart_type}")
def get_chart_data(chart_type: str, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    # Mock data for charts
    if chart_type == "attack_type":
        return [
            {"name": "Malware", "value": 400},
            {"name": "Phishing", "value": 300},
            {"name": "DDoS", "value": 300},
            {"name": "Ransomware", "value": 200},
        ]
    elif chart_type == "severity":
        return [
            {"name": "Critical", "value": 100},
            {"name": "High", "value": 300},
            {"name": "Medium", "value": 200},
            {"name": "Low", "value": 150},
        ]
    elif chart_type == "source_distribution":
        # Real Distribution from DB
        # Group by 'sources' string
        results = session.exec(select(AggregatedIOC.sources, func.count(AggregatedIOC.id)).group_by(AggregatedIOC.sources)).all()
        
        osint_count = 0
        onprem_count = 0
        
        for source_str, count in results:
            # Simple heuristic matching
            s = source_str.lower()
            if "usom" in s or "abuseipdb" in s or "alienvault" in s or "threatfox" in s or "osint" in s:
                osint_count += count
            elif "threatlog" in s or "on-prem" in s or "customer" in s:
                onprem_count += count
            else:
                # Default to OSINT if unknown for now, or track as others
                osint_count += count
                
        return [
            {"name": "OSINT", "value": osint_count},
            {"name": "On-Prem", "value": onprem_count},
        ]
    return []

@router.get("/intelligence/export")
def export_intelligence(format: str = "json", session: Session = Depends(get_session)):
    iocs = session.exec(select(AggregatedIOC)).all()
    
    if format.lower() == "stix":
        bundle = generate_stix_bundle(iocs)
        return JSONResponse(content=bundle, media_type="application/stix+json")
    elif format.lower() == "txt":
        # Return plain text list of IOC values
        content = "\n".join([ioc.ioc_value for ioc in iocs])
        return Response(content=content, media_type="text/plain")
        
    # Return list of dicts including sources
    return [ioc.model_dump() for ioc in iocs]

# --- False Positives ---

@router.get("/false-positive")
def get_false_positives(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    return session.exec(select(FalsePositiveReport).order_by(FalsePositiveReport.reported_at.desc())).all()

@router.post("/false-positive")
def report_false_positive(
    ioc_value: str,
    customer_id: str,
    reason: str,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    report = FalsePositiveReport(
        ioc_value=ioc_value,
        customer_id=customer_id,
        reason=reason,
        status=FalsePositiveStatus.PENDING
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return {"status": "reported", "id": report.id}

@router.put("/false-positive/{report_id}/status")
def update_false_positive_status(report_id: int, status: FalsePositiveStatus, admin_notes: str = None, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    report = session.get(FalsePositiveReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    report.status = status
    if admin_notes:
        report.admin_notes = admin_notes
        
    session.add(report)
    session.commit()
    session.refresh(report)
    
    # If approved, we might want to remove the IOC from AggregatedIOC
    if status == FalsePositiveStatus.APPROVED:
        # Logic to remove IOC
        pass
        
    return report

# --- OSINT Sources ---

@router.get("/osint/sources")
def get_osint_sources(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    sources = session.exec(select(OSINTSource)).all()
    if not sources:
        # Seed default sources if empty
        defaults = [
            OSINTSource(name="AbuseIPDB", url="https://www.abuseipdb.com/", is_paid=True, active=True),
            OSINTSource(name="AlienVault OTX", url="https://otx.alienvault.com/", is_paid=False, active=True),
            OSINTSource(name="Threat Fox", url="https://threatfox.abuse.ch/", is_paid=False, active=True),
            OSINTSource(name="VirusTotal", url="https://www.virustotal.com/", is_paid=True, active=True),
        ]
        for s in defaults:
            session.add(s)
        session.commit()
        sources = session.exec(select(OSINTSource)).all()
    return sources


# --- Cloud Custom Lists ---

@router.get("/lists/custom")
def get_cloud_custom_lists(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    # Cloud only has Blacklists usually, but reusing model
    return session.exec(select(CustomList).order_by(CustomList.created_at.desc())).all()

class CloudCustomListItemCreate(SQLModel):
    customer_id: Optional[str] = None
    ioc_value: str
    list_type: str = "blacklist"
    description: Optional[str] = None

@router.post("/lists/custom")
def add_cloud_custom_list_item(
    item_data: CloudCustomListItemCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    print(f"DEBUG: add_cloud_custom_list_item called with: {item_data}")
    # Validation
    val = item_data.ioc_value.strip()
    ip_pattern = r"^(\d{1,3}\.){3}\d{1,3}$"
    domain_pattern = r"^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
    
    is_ip = re.match(ip_pattern, val)
    # Relaxed domain: at least one char, dot, one char. (e.g. "a.b") OR "localhost"
    is_domain = re.match(domain_pattern, val) or val == "localhost"
    
    if is_ip:
        parts = val.split(".")
        if any(int(p) > 255 for p in parts):
            is_ip = False
            
    if not is_ip and not is_domain:
         print(f"Validation Warning: value '{val}' does not match strict IP/Domain regex. Allowing anyway.")
         # raise HTTPException(status_code=400, detail=f"Invalid IP or Domain format: {val}")

    # In Cloud, we might want to allow Whitelisting too if the UI supports it.
    # The UI sends 'type' but our Pydantic model 'CloudCustomListItemCreate' is defined below:
    # class CloudCustomListItemCreate(SQLModel):
    #     customer_id: str
    #     ioc_value: str
    #     description: Optional[str] = None
    # It misses 'list_type'. I need to update the model too.
    # But first let's fix the Model definition in the code I'm replacing?
    # Wait, the model is defined above this function. I should update the model definition first or in a separate call.
    # For now, I will assume I can't access list_type from item_data if it's not in the model.
    # I will stick to Blacklist if strict, OR strict to 'val' validation for now.
    
    # Use the list_type from the request
    list_type_str = str(getattr(item_data, "list_type", "blacklist")).strip().lower()
    list_type = ListType.BLACKLIST if list_type_str == "blacklist" else ListType.WHITELIST

    # Determine Customer ID
    final_customer_id = item_data.customer_id
    if not final_customer_id:
        final_customer_id = current_user.customer_id if current_user.customer_id else "CLOUD"

    item = CustomList(
        customer_id=final_customer_id,
        license_key="CLOUD-ADMIN", # Hardcoded for Cloud additions
        list_type=list_type, 
        ioc_value=val,
        description=item_data.description,
        shared_with_cloud=False
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item.model_dump()

@router.delete("/lists/custom/{item_id}")
def delete_cloud_custom_list_item(item_id: int, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    item = session.get(CustomList, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    session.delete(item)
    session.commit()
    return {"status": "deleted"}

@router.post("/lists/custom/{item_id}/approve")
def approve_custom_list_item(item_id: int, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    item = session.get(CustomList, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    if item.status == CustomListStatus.ACTIVE:
         return {"status": "already_active"}

    item.status = CustomListStatus.ACTIVE
    session.add(item)
    session.commit()
    session.refresh(item)
    
    # Add to AggregatedIOC if Blacklist
    if item.list_type == ListType.BLACKLIST:
        agg_ioc = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == item.ioc_value)).first()
        if not agg_ioc:
            agg_ioc = AggregatedIOC(
                ioc_value=item.ioc_value,
                ioc_type=IOCType.IP, # Default, should infer
                first_seen=datetime.utcnow(),
                last_seen=datetime.utcnow(),
                reputation_score=0,
                hit_count=1,
                sources=json.dumps([{"name": "Customer Manual", "type": "Manual", "trusted": True}]),
                source_flag=SourceFlag.MANUAL
            )
            
            # Infer type better if possible (copy logic from ingest)
            if re.match(r"^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$", item.ioc_value) and not re.match(r"^(\d{1,3}\.){3}\d{1,3}$", item.ioc_value):
                 agg_ioc.ioc_type = IOCType.DOMAIN
            
            session.add(agg_ioc)
            session.commit()

    return {"status": "approved", "item": item}

@router.post("/lists/custom/{item_id}/reject")
def reject_custom_list_item(item_id: int, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    item = session.get(CustomList, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    item.status = CustomListStatus.REJECTED
    session.add(item)
    session.commit()
    return {"status": "rejected", "item": item}

# --- Smart Lists (Custom List Rules) ---

class CustomListRuleCreate(SQLModel):
    name: str
    description: Optional[str] = None
    filter_ioc_type: Optional[str] = None
    filter_min_reputation: Optional[int] = None
    filter_max_reputation: Optional[int] = None
    filter_source_country: Optional[str] = None
    filter_search: Optional[str] = None
    is_blocking: bool = False

@router.get("/lists/rules")
def get_custom_list_rules(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    return session.exec(select(CustomListRule).where(CustomListRule.is_active == True)).all()

@router.post("/lists/rules")
def create_custom_list_rule(
    rule_data: CustomListRuleCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    rule = CustomListRule(
        name=rule_data.name,
        description=rule_data.description,
        filter_ioc_type=rule_data.filter_ioc_type,
        filter_min_reputation=rule_data.filter_min_reputation,
        filter_max_reputation=rule_data.filter_max_reputation,
        filter_source_country=rule_data.filter_source_country,
        filter_search=rule_data.filter_search,
        is_blocking=rule_data.is_blocking,
        created_by=current_user.username
    )
    session.add(rule)
    session.commit()
    session.refresh(rule)
    return rule

@router.get("/lists/rules/{rule_id}")
def get_custom_list_rule(rule_id: int, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    rule = session.get(CustomListRule, rule_id)
    if not rule or not rule.is_active:
        raise HTTPException(status_code=404, detail="Rule not found")
        
    # Execute Logic to get IOCs
    query = select(AggregatedIOC)
    
    if rule.filter_ioc_type:
         try:
            type_enum = IOCType(rule.filter_ioc_type.lower())
            query = query.where(AggregatedIOC.ioc_type == type_enum)
         except ValueError: pass
         
    if rule.filter_min_reputation is not None:
        query = query.where(AggregatedIOC.reputation_score >= rule.filter_min_reputation)
        
    if rule.filter_max_reputation is not None:
        query = query.where(AggregatedIOC.reputation_score <= rule.filter_max_reputation)
        
    if rule.filter_search:
        query = query.where(AggregatedIOC.ioc_value.contains(rule.filter_search))
        
    # Limit to avoid huge payload
    iocs = session.exec(query.limit(100)).all()
    
    return {
        "rule": rule,
        "iocs": iocs
    }

@router.put("/lists/rules/{rule_id}/blocking")
def toggle_custom_list_rule_blocking(
    rule_id: int, 
    is_blocking: bool = Query(..., description="Enable or disable blocking"),
    current_user: str = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    rule = session.get(CustomListRule, rule_id)
    if not rule or not rule.is_active:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    rule.is_blocking = is_blocking
    session.add(rule)
    session.commit()
    session.refresh(rule)
    return rule

@router.delete("/lists/rules/{rule_id}")
def delete_custom_list_rule(rule_id: int, current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    rule = session.get(CustomListRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Soft delete or hard delete? Let's do hard delete for now to keep it simple, or soft if model supports it (it has is_active)
    # Model has is_active, let's use that if we want soft delete, but for simplicity/cleanliness in this demo:
    session.delete(rule)
    session.commit()
    return {"status": "deleted"}

@router.post("/ingest/custom-list")
def ingest_custom_list(items: List[dict], current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    """
    Ingests Custom List items from On-Prem.
    """
    count = 0
    for item_data in items:
        ioc_value = item_data.get("ioc_value")
        if not ioc_value: continue
        
        # Check if exists in CustomList (Cloud side)
        existing = session.exec(select(CustomList).where(CustomList.ioc_value == ioc_value)).first()
        if not existing:
            # Respect list type from source
            list_type_str = str(item_data.get("list_type", "blacklist")).strip().lower()
            list_type = ListType.BLACKLIST if list_type_str == "blacklist" else ListType.WHITELIST
            
            # Determine Customer ID
            if current_user.customer_id:
                final_customer_id = current_user.customer_id
            else:
                final_customer_id = item_data.get("customer_id", "UNKNOWN")

            new_item = CustomList(
                customer_id=final_customer_id,
                list_type=list_type,
                ioc_value=ioc_value,
                description=item_data.get("description"),
                shared_with_cloud=True,
                status=CustomListStatus.PENDING # Default to Pending for shared items
            )
            session.add(new_item)
            count += 1
            
            # NOTE: We do NOT add to AggregatedIOC here anymore. 
            # It requires manual approval via /lists/custom/{id}/approve
                
    session.commit()
    return {"status": "success", "imported": count}

@router.post("/ingest/false-positive")
def ingest_false_positives(reports: List[dict], current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    """
    Ingests False Positive reports from On-Prem.
    """
    count = 0
    for report_data in reports:
        # Check if already exists
        ioc_value = report_data.get("ioc_value")
        
        # Determine Customer ID
        if current_user.customer_id:
            customer_id = current_user.customer_id
        else:
            customer_id = report_data.get("customer_id", "UNKNOWN")
        
        if not ioc_value or not customer_id:
            continue
            
        existing = session.exec(select(FalsePositiveReport).where(
            FalsePositiveReport.ioc_value == ioc_value,
            FalsePositiveReport.customer_id == customer_id
        )).first()
        
        if not existing:
            new_report = FalsePositiveReport(
                ioc_value=ioc_value,
                customer_id=customer_id,
                reason=report_data.get("reason", "No reason provided"),
                status=FalsePositiveStatus(report_data.get("status", "pending"))
            )
            session.add(new_report)
            count += 1
            
    session.commit()
    return {"status": "synced", "count": count}

# --- Cloud EDL ---

@router.get("/edl/status")
def get_edl_status(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    """Return status of published EDLs"""
    # 1. IP List
    ip_count = session.exec(select(func.count(AggregatedIOC.id)).where(AggregatedIOC.ioc_type == IOCType.IP)).one()
    
    # 2. Domain List
    domain_count = session.exec(select(func.count(AggregatedIOC.id)).where(AggregatedIOC.ioc_type == IOCType.DOMAIN)).one()
    
    # 3. Hash List
    hash_count = session.exec(select(func.count(AggregatedIOC.id)).where(AggregatedIOC.ioc_type == IOCType.HASH)).one()

    # 4. Custom Blacklist
    custom_bl_count = session.exec(select(func.count(CustomList.id)).where(CustomList.list_type == ListType.BLACKLIST)).one()
    
    # 5. Custom Whitelist
    custom_wl_count = session.exec(select(func.count(CustomList.id)).where(CustomList.list_type == ListType.WHITELIST)).one()

    edl_list = [
        {"name": "Global IP Blocklist", "type": "Dynamic", "count": ip_count, "token": "global_ip"},
        {"name": "Global Domain Blocklist", "type": "Dynamic", "count": domain_count, "token": "global_domain"},
        {"name": "Global Hash Blocklist", "type": "Dynamic", "count": hash_count, "token": "global_hash"},
        {"name": "Custom Blacklist", "type": "Static", "count": custom_bl_count, "token": "custom_blacklist"},
        {"name": "Custom Whitelist", "type": "Static", "count": custom_wl_count, "token": "custom_whitelist"},
    ]

    # 6. Smart Lists (Custom List Rules)
    smart_lists = session.exec(select(CustomListRule).where(CustomListRule.is_active == True)).all()
    
    for rule in smart_lists:
        # Calculate count for this rule
        query = select(func.count(AggregatedIOC.id))
        
        # Apply Filters (Reuse logic in get_cloud_edl if possible, but duplication for count is safer for now)
        if rule.filter_ioc_type:
             try:
                type_enum = IOCType(rule.filter_ioc_type.lower())
                query = query.where(AggregatedIOC.ioc_type == type_enum)
             except ValueError: pass
             
        if rule.filter_min_reputation is not None:
            query = query.where(AggregatedIOC.reputation_score >= rule.filter_min_reputation)
            
        if rule.filter_max_reputation is not None:
            query = query.where(AggregatedIOC.reputation_score <= rule.filter_max_reputation)
            
        if rule.filter_search:
            query = query.where(AggregatedIOC.ioc_value.contains(rule.filter_search))
            
        # Note: Country filter requires join or JSON parsing, skipping for MVP as per plan note.
            
        count = session.exec(query).one()
        
        edl_list.append({
            "name": f"Smart List: {rule.name}",
            "type": "Dynamic (Smart)",
            "count": count,
            "token": f"smart_list_{rule.id}"
        })

    return edl_list

@router.get("/edl/{token}")
def get_cloud_edl(token: str, format: str = "txt", session: Session = Depends(get_session)):
    """Serve the EDL content"""
    """Serve the EDL content"""
    
    # Handle Custom Lists
    if token == "custom_blacklist":
        iocs = session.exec(select(CustomList).where(CustomList.list_type == ListType.BLACKLIST)).all()
        content = "\n".join([ioc.ioc_value for ioc in iocs])
        if format == "json": return [ioc.ioc_value for ioc in iocs]
        return Response(content=content, media_type="text/plain")
        
    if token == "custom_whitelist":
        iocs = session.exec(select(CustomList).where(CustomList.list_type == ListType.WHITELIST)).all()
        content = "\n".join([ioc.ioc_value for ioc in iocs])
        if format == "json": return [ioc.ioc_value for ioc in iocs]
        return Response(content=content, media_type="text/plain")

    # Handle Smart Lists
    if token.startswith("smart_list_"):
        try:
            rule_id = int(token.replace("smart_list_", ""))
            rule = session.get(CustomListRule, rule_id)
            if not rule:
                 raise HTTPException(status_code=404, detail="Smart List not found")
        except ValueError:
             raise HTTPException(status_code=400, detail="Invalid token format")
             
        query = select(AggregatedIOC)
        
        # Apply Filters
        if rule.filter_ioc_type:
             try:
                type_enum = IOCType(rule.filter_ioc_type.lower())
                query = query.where(AggregatedIOC.ioc_type == type_enum)
             except ValueError: pass
             
        if rule.filter_min_reputation is not None:
            query = query.where(AggregatedIOC.reputation_score >= rule.filter_min_reputation)
            
        if rule.filter_max_reputation is not None:
            query = query.where(AggregatedIOC.reputation_score <= rule.filter_max_reputation)
            
        if rule.filter_search:
            query = query.where(AggregatedIOC.ioc_value.contains(rule.filter_search))
            
        iocs = session.exec(query).all()
        if format == "json": return [ioc.ioc_value for ioc in iocs]
        content = "\n".join([ioc.ioc_value for ioc in iocs])
        return Response(content=content, media_type="text/plain")


    # Whitelist Exclusion Logic
    # 1. Fetch all whitelisted IOCs
    whitelisted_iocs = session.exec(select(CustomList.ioc_value).where(CustomList.list_type == ListType.WHITELIST)).all()
    
    query = select(AggregatedIOC)
    
    # Apply Whitelist Filter
    if whitelisted_iocs:
        query = query.where(AggregatedIOC.ioc_value.notin_(whitelisted_iocs))

    if token == "global_ip":
        query = query.where(AggregatedIOC.ioc_type == IOCType.IP)
    elif token == "global_domain":
        query = query.where(AggregatedIOC.ioc_type == IOCType.DOMAIN)
    elif token == "global_hash":
        query = query.where(AggregatedIOC.ioc_type == IOCType.HASH)
    else:
        raise HTTPException(status_code=404, detail="EDL not found")
        
    iocs = session.exec(query).all()
    
    if format == "json":
        return [ioc.ioc_value for ioc in iocs]
        
    # Text format (one per line)
    content = "\n".join([ioc.ioc_value for ioc in iocs])
    return Response(content=content, media_type="text/plain")
