import re
from datetime import datetime, timedelta

def get_istanbul_time():
    """Returns current time in UTC+3 (Istanbul) as naive datetime."""
    return datetime.utcnow() + timedelta(hours=3)

from typing import Dict, Any

def parse_cef(message: str) -> Dict[str, Any]:
    """
    Parses a CEF formatted syslog message into a dictionary.
    This is a simplified parser for the MVP.
    Example CEF: CEF:0|Vendor|Product|Version|ID|Name|Sev|Extension
    """
    # Preprocess: Remove syslog-specific escape sequences
    # #012 is octal representation of newline (\n) that can appear in syslog
    message = message.replace('#012', ' ').replace('#015', ' ')
    
    # Basic CEF header parsing
    # CEF:Version|Device Vendor|Device Product|Device Version|Device Event Class ID|Name|Severity|Extension
    
    # Split by pipe, but be careful about escaped pipes (not handling escaped pipes for MVP simplicity)
    parts = message.split('|')
    
    if len(parts) < 7:
        return {} # Invalid CEF


    header = {
        "version": parts[0],
        "device_vendor": parts[1],
        "device_product": parts[2],
        "device_version": parts[3],
        "device_event_class_id": parts[4],
        "name": parts[5],
        "severity": parts[6]
    }
    
    # Parse Extension (Key=Value pairs)
    extension_str = "|".join(parts[7:])
    extensions = {}
    
    # Regex to match key=value pairs, handling spaces in values
    # This is a naive regex, production would need a robust parser
    pattern = re.compile(r'(\w+)=([^=]+)(?:\s|$)')
    
    # A better approach for MVP: Split by space and try to reconstruct k=v
    # But CEF extensions can have spaces in values. 
    # Let's use a simple split and look for =
    
    # For MVP, let's assume standard key=value format
    # We will look for known keys we care about
    known_keys = ["src", "dst", "spt", "dpt", "shost", "dhost", "cs1", "cs2", "msg"]
    
    # Simple string find for MVP
    tokens = extension_str.split(' ')
    current_key = None
    current_value = []
    
    for token in tokens:
        if '=' in token:
            if current_key:
                extensions[current_key] = " ".join(current_value)
            
            k, v = token.split('=', 1)
            current_key = k
            current_value = [v]
        else:
            if current_key:
                current_value.append(token)
                
    if current_key:
        extensions[current_key] = " ".join(current_value)

    return {**header, **extensions}

import ipaddress

def is_internal_ip(ip: str) -> bool:
    """
    Checks if an IP address is internal (private).
    """
    try:
        ip_obj = ipaddress.ip_address(ip)
        return ip_obj.is_private
    except ValueError:
        return False

def extract_threat_category(threat_name: str) -> str:
    """
    Extracts the threat category from the raw threat name.
    Example: "Suspicious DNS Query: google.com (12345)" -> "Suspicious DNS Query"
    Example: "SQL Injection (1001)" -> "SQL Injection"
    """
    if not threat_name:
        return "Unknown"
        
    # Remove content in parenthesis (e.g., the ID)
    name_clean = re.sub(r'\s*\([^)]*\)', '', threat_name)
    
    # If there is a colon, the category is usually before the colon
    if ':' in name_clean:
        return name_clean.split(':')[0].strip()
        
    return name_clean.strip()

def extract_threat_domain(threat_name: str) -> str:
    """
    Extracts the domain/value from the raw threat name.
    Requirement: "2 noktadan sonraki yer alan domain adı alınır parantez içindeki id silinir"
    Example:Generic:Malicious_NRD:dga:example.com (123) -> example.com
    If format doesn't match, falls back to best effort.
    """
    if not threat_name:
        return ""
        
    # Remove content in parenthesis
    name_clean = re.sub(r'\s*\([^)]*\)', '', threat_name).strip()
    
    # Check for at least 2 colons (Generic:Malicious_NRD:dga:domain)
    # The user rule says "after 2nd colon".
    # Colon count analysis:
    # 0 colons: "Threat" -> No domain
    # 1 colon: "Cat:Threat" -> Domain might be the threat? Or no domain.
    # 2 colons: "Cat:Type:Domain" -> After 2nd colon is domain.
    # 3 colons: "Cat:Type:Sub:Domain" -> After 2nd colon is "Sub:Domain" or explicitly after 3rd?
    # Let's try splitting.
    parts = name_clean.split(':')
    if len(parts) > 2:
        # Return everything after the 2nd colon joined back (in case domain has port or extra colons?)
        # Actually usually domain is just the last part or the part immediately following.
        # But per user instruction "after 2nd colon":
        return ":".join(parts[2:]).strip()
    elif len(parts) == 2:
        # Fallback for simpler cases "Threat: Domain"
        return parts[1].strip()
            
    return ""

def extract_threat_category(threat_name: str) -> str:
    """
    Extracts the high-level category/name.
    """
    if not threat_name:
        return "Unknown"
    
    # Remove ID
    name_clean = re.sub(r'\s*\([^)]*\)', '', threat_name).strip()
    
    # If complex format with colons, usually the first 1-2 parts are the Category/Type.
    parts = name_clean.split(':')
    if len(parts) > 1:
        # Return the first 2 parts as the "Name" or just the first?
        # Standard: "Suspicious DNS: google.com" -> Name="Suspicious DNS"
        # User Format: "Generic:Malicious_NRD:dga:example.com" -> Name="Generic:Malicious_NRD:dga" or just "Generic:Malicious_NRD"?
        # Let's keep the prefix parts (before the domain).
        # If we extract domain after 2nd colon, the name is likely the first 2 parts.
        if len(parts) > 2:
            return ":".join(parts[:2]).strip()
        else:
            return parts[0].strip()

    return name_clean
