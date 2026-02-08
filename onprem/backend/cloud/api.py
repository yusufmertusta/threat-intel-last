from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select, func, SQLModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from fastapi.responses import JSONResponse, Response

from backend.cloud.database import get_session
from backend.shared.models import AggregatedIOC, IOCType, FalsePositiveReport, FalsePositiveStatus, OSINTSource, CustomList, ListType, User, SourceFlag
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
def ingest_data(data: List[dict], session: Session = Depends(get_session)):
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
            
        # Check if exists
        existing = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == ioc_value)).first()
        
        if existing:
            existing.last_seen = datetime.utcnow()
            # Update reputation (simple increment for now)
            existing.reputation_score = min(existing.reputation_score + 5, 100)
            session.add(existing)
        else:
            new_ioc = AggregatedIOC(
                ioc_value=ioc_value,
                ioc_type=IOCType.IP, # Defaulting to IP for now
                first_seen=datetime.utcnow(),
                last_seen=datetime.utcnow(),
                reputation_score=50, # Initial score
                sources="On-Prem Collector",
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

# --- Dashboard ---

@router.get("/dashboard/stats")
def get_stats(current_user: str = Depends(get_current_user), session: Session = Depends(get_session)):
    total_iocs = session.exec(select(func.count(AggregatedIOC.id))).one()
    
    # On-Prem instances count (in real app, we'd track registered agents)
    onprem_instances = 1 
    
    osint_sources = session.exec(select(func.count(OSINTSource.id))).one()
    
    fp_queue = session.exec(select(func.count(FalsePositiveReport.id)).where(FalsePositiveReport.status == FalsePositiveStatus.PENDING)).one()

    return {
        "total_iocs": total_iocs,
        "onprem_instances": onprem_instances,
        "osint_sources": osint_sources,
        "fp_queue": fp_queue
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
    return session.exec(select(CustomList)).all()

class CloudCustomListItemCreate(SQLModel):
    customer_id: str
    ioc_value: str
    list_type: str = "blacklist"
    description: Optional[str] = None

@router.post("/lists/custom")
def add_cloud_custom_list_item(
    item_data: CloudCustomListItemCreate,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Validation
    val = item_data.ioc_value.strip()
    ip_pattern = r"^(\d{1,3}\.){3}\d{1,3}$"
    domain_pattern = r"^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
    
    is_ip = re.match(ip_pattern, val)
    is_domain = re.match(domain_pattern, val)
    
    if is_ip:
        parts = val.split(".")
        if any(int(p) > 255 for p in parts):
            is_ip = False
            
    if not is_ip and not is_domain:
         raise HTTPException(status_code=400, detail="Invalid IP or Domain format.")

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

    item = CustomList(
        customer_id=item_data.customer_id,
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

@router.post("/ingest/custom-list")
def ingest_custom_list(items: List[dict], session: Session = Depends(get_session)):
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
            
            new_item = CustomList(
                customer_id=item_data.get("customer_id", "UNKNOWN"),
                list_type=list_type,
                ioc_value=ioc_value,
                description=item_data.get("description"),
                shared_with_cloud=True
            )
            session.add(new_item)
            
            # Also add to AggregatedIOC if not exists -- BUT ONLY IF BLACKLIST
            # Requirement: "Whitelist neden IOC liste eklendi yalnızca blacklisttekileri ekle"
            
            if list_type == ListType.BLACKLIST:
                agg_ioc = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == ioc_value)).first()
                if not agg_ioc:
                    agg_ioc = AggregatedIOC(
                        ioc_value=ioc_value,
                        ioc_type=IOCType.IP, # Default, should infer
                        first_seen=datetime.utcnow(),
                        last_seen=datetime.utcnow(),
                        reputation_score=0, # User Requirement: "reputation kontrolü olmadan ana listeye eklenmeyecek" (Wait for Verification)
                        hit_count=1,
                        sources=json.dumps([{"name": "Customer Manual", "type": "Manual", "trusted": True}]), # Mark as M source text
                        source_flag=SourceFlag.MANUAL # 'M' for Manual Blacklist
                    )
                    session.add(agg_ioc)
                    count += 1
                
    session.commit()
    return {"status": "success", "imported": count}

@router.post("/ingest/false-positive")
def ingest_false_positives(reports: List[dict], session: Session = Depends(get_session)):
    """
    Ingests False Positive reports from On-Prem.
    """
    count = 0
    for report_data in reports:
        # Check if already exists
        ioc_value = report_data.get("ioc_value")
        customer_id = report_data.get("customer_id")
        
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
