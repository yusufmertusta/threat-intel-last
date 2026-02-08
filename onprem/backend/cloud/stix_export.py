import uuid
from datetime import datetime
from typing import List, Dict, Any
from backend.shared.models import AggregatedIOC, IOCType

def generate_stix_bundle(iocs: List[AggregatedIOC]) -> Dict[str, Any]:
    """
    Generates a STIX 2.1 Bundle containing Indicator objects for the given IOCs.
    """
    bundle_id = f"bundle--{uuid.uuid4()}"
    objects = []
    
    for ioc in iocs:
        # Determine STIX pattern
        pattern = ""
        if ioc.ioc_type == IOCType.IP:
            pattern = f"[ipv4-addr:value = '{ioc.ioc_value}']"
        elif ioc.ioc_type == IOCType.DOMAIN:
            pattern = f"[domain-name:value = '{ioc.ioc_value}']"
        elif ioc.ioc_type == IOCType.HASH:
            pattern = f"[file:hashes.'SHA-256' = '{ioc.ioc_value}']"
            
        if not pattern:
            continue
            
        indicator_id = f"indicator--{uuid.uuid4()}"
        indicator = {
            "type": "indicator",
            "spec_version": "2.1",
            "id": indicator_id,
            "created": ioc.first_seen.isoformat() + "Z",
            "modified": ioc.last_seen.isoformat() + "Z",
            "name": f"Malicious {ioc.ioc_type.value.upper()}",
            "description": f"Detected by {ioc.sources}. Reputation: {ioc.reputation_score}",
            "pattern": pattern,
            "pattern_type": "stix",
            "valid_from": ioc.first_seen.isoformat() + "Z",
            "labels": ["malicious-activity"],
            "confidence": ioc.reputation_score
        }
        objects.append(indicator)
        
    return {
        "type": "bundle",
        "id": bundle_id,
        "objects": objects
    }
