from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select, func
from typing import List, Optional
import json
import re
from datetime import datetime
from backend.cloud.database import get_session
from backend.shared.models import (
    AggregatedIOC, IOCType, FalsePositiveReport, FalsePositiveStatus, 
    OSINTSource, CustomList, User, ListType
)
from backend.shared.auth import get_current_user, create_access_token, verify_password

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
    return {"username": current_user, "role": "admin"} # Mock role for now

# --- Dashboard & Stats ---

@router.get("/dashboard/stats")
def get_stats(session: Session = Depends(get_session)):
    total_iocs = session.exec(select(func.count(AggregatedIOC.id))).one()
    total_fps = session.exec(select(func.count(FalsePositiveReport.id))).one()
    
    return {
        "total_iocs": total_iocs,
        "active_alerts": 0, # Placeholder
        "false_positives": total_fps,
        "system_status": "Healthy"
    }

@router.get("/dashboard/charts/{chart_type}")
def get_chart_data(chart_type: str, session: Session = Depends(get_session)):
    if chart_type == "attack_type":
        # Mock data for cloud view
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
        # Mock STIX generation
        return JSONResponse(content={"type": "bundle", "objects": []}, media_type="application/stix+json")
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

@router.put("/false-positive/{report_id}")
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
        ioc = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == report.ioc_value)).first()
        if ioc:
            session.delete(ioc)
            session.commit()
        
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
    return session.exec(select(CustomList)).all()

@router.get("/iocs")
def get_iocs(
    page: int = 0, 
    limit: int = 50, 
    search: Optional[str] = None, 
    session: Session = Depends(get_session)
):
    query = select(AggregatedIOC)
    if search:
        query = query.where(AggregatedIOC.ioc_value.contains(search))
    
    offset = page * limit
    return session.exec(query.order_by(AggregatedIOC.last_seen.desc()).offset(offset).limit(limit)).all()

from pydantic import BaseModel

class CloudCustomListItemCreate(BaseModel):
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
    
    # Fix: Allow specifying list type
    list_type_str = item_data.list_type.lower() if item_data.list_type else "blacklist"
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
    FIXED: Updates existing IOCs to improve reputation score.
    """
    count = 0
    updated_count = 0
    
    for item_data in items:
        ioc_value = item_data.get("ioc_value")
        customer_id = item_data.get("customer_id", "UNKNOWN")
        if not ioc_value: continue
        
        # 1. Sync to CustomList (Archival/Record)
        existing_list = session.exec(select(CustomList).where(CustomList.ioc_value == ioc_value)).first()
        if not existing_list:
            list_type_str = str(item_data.get("list_type", "blacklist")).strip().lower()
            list_type = ListType.BLACKLIST if list_type_str == "blacklist" else ListType.WHITELIST
            
            new_item = CustomList(
                customer_id=customer_id,
                list_type=list_type,
                ioc_value=ioc_value,
                description=item_data.get("description"),
                shared_with_cloud=True
            )
            session.add(new_item)
            count += 1
            
        # 2. Update AggregatedIOC (Intelligence)
        agg_ioc = session.exec(select(AggregatedIOC).where(AggregatedIOC.ioc_value == ioc_value)).first()
        
        source_name = f"Customer-{customer_id}"
        
        if not agg_ioc:
            # Create New
            agg_ioc = AggregatedIOC(
                ioc_value=ioc_value,
                ioc_type=IOCType.IP, # Default
                first_seen=datetime.utcnow(),
                last_seen=datetime.utcnow(),
                reputation_score=50, 
                sources=json.dumps([source_name])
            )
            # Calc initial
            agg_ioc.reputation_score = calculate_reputation_score(
                [source_name], agg_ioc.first_seen, agg_ioc.last_seen, 1
            )
            session.add(agg_ioc)
        else:
            # Update Existing
            agg_ioc.last_seen = datetime.utcnow()
            
            # Update Sources
            try:
                current_sources = json.loads(agg_ioc.sources)
            except:
                current_sources = [agg_ioc.sources] if agg_ioc.sources else []
                
            if source_name not in current_sources:
                current_sources.append(source_name)
                agg_ioc.sources = json.dumps(current_sources)
            
            # Recalculate Score
            agg_ioc.reputation_score = calculate_reputation_score(
                current_sources, agg_ioc.first_seen, agg_ioc.last_seen, len(current_sources)
            )
            session.add(agg_ioc)
            updated_count += 1
            
    session.commit()
    return {"status": "synced", "added": count, "updated": updated_count}
