"""
Quarantine API endpoints for Cloud.
Handles quarantined IOCs that need manual review before going to Global list.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select, func
from datetime import datetime
from typing import Optional
from backend.cloud.database import get_session
from backend.shared.models import (
    QuarantinedIOC, QuarantineReason, AggregatedIOC, IOCType
)
from backend.shared.auth import get_current_user

router = APIRouter(prefix="/quarantine", tags=["Quarantine"])

@router.get("/")
def get_quarantined_iocs(
    reviewed: Optional[bool] = False,
    reason: Optional[str] = None,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get quarantined IOCs, optionally filtered by review status and reason."""
    query = select(QuarantinedIOC)
    
    if reviewed is not None:
        query = query.where(QuarantinedIOC.reviewed == reviewed)
    if reason:
        query = query.where(QuarantinedIOC.reason == reason)
    
    results = session.exec(query.order_by(QuarantinedIOC.created_at.desc())).all()
    return results

@router.get("/stats")
def get_quarantine_stats(
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get quarantine queue statistics."""
    pending = session.exec(
        select(func.count(QuarantinedIOC.id)).where(QuarantinedIOC.reviewed == False)
    ).one()
    
    turkey_count = session.exec(
        select(func.count(QuarantinedIOC.id)).where(
            QuarantinedIOC.reviewed == False,
            QuarantinedIOC.reason == QuarantineReason.TURKEY_RULE
        )
    ).one()
    
    volume_count = session.exec(
        select(func.count(QuarantinedIOC.id)).where(
            QuarantinedIOC.reviewed == False,
            QuarantinedIOC.reason == QuarantineReason.HIGH_VOLUME
        )
    ).one()
    
    return {
        "pending_review": pending,
        "turkey_rule": turkey_count,
        "high_volume": volume_count
    }

@router.post("/{quarantine_id}/approve")
def approve_quarantined_ioc(
    quarantine_id: int,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Approve a quarantined IOC - moves it to the Global AggregatedIOC list."""
    item = session.get(QuarantinedIOC, quarantine_id)
    if not item:
        raise HTTPException(status_code=404, detail="Quarantined IOC not found")
    
    if item.reviewed:
        raise HTTPException(status_code=400, detail="Item already reviewed")
    
    # Move to AggregatedIOC
    existing = session.exec(
        select(AggregatedIOC).where(AggregatedIOC.ioc_value == item.ioc_value)
    ).first()
    
    if not existing:
        new_ioc = AggregatedIOC(
            ioc_value=item.ioc_value,
            ioc_type=item.ioc_type,
            first_seen=item.created_at,
            last_seen=datetime.utcnow(),
            reputation_score=50,  # Default score for approved quarantined
            sources=f'["quarantine_approved:{item.source_id}"]',
            hit_count=1
        )
        session.add(new_ioc)
    else:
        existing.last_seen = datetime.utcnow()
        existing.hit_count += 1
        session.add(existing)
    
    # Mark as reviewed
    item.reviewed = True
    item.reviewed_at = datetime.utcnow()
    item.reviewed_by = current_user
    item.action_taken = "approved"
    session.add(item)
    session.commit()
    
    return {"status": "approved", "id": quarantine_id}

@router.post("/{quarantine_id}/reject")
def reject_quarantined_ioc(
    quarantine_id: int,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Reject a quarantined IOC - marks as reviewed without adding to Global list."""
    item = session.get(QuarantinedIOC, quarantine_id)
    if not item:
        raise HTTPException(status_code=404, detail="Quarantined IOC not found")
    
    if item.reviewed:
        raise HTTPException(status_code=400, detail="Item already reviewed")
    
    # Mark as reviewed (rejected)
    item.reviewed = True
    item.reviewed_at = datetime.utcnow()
    item.reviewed_by = current_user
    item.action_taken = "rejected"
    session.add(item)
    session.commit()
    
    return {"status": "rejected", "id": quarantine_id}

@router.delete("/{quarantine_id}")
def delete_quarantined_ioc(
    quarantine_id: int,
    current_user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Delete a quarantined IOC permanently."""
    item = session.get(QuarantinedIOC, quarantine_id)
    if not item:
        raise HTTPException(status_code=404, detail="Quarantined IOC not found")
    
    session.delete(item)
    session.commit()
    return {"status": "deleted", "id": quarantine_id}
