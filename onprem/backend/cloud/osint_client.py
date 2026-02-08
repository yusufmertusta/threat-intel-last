from abc import ABC, abstractmethod
from typing import List, Dict, Any
import requests
import os
import logging
import time
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class OSINTClient(ABC):
    @abstractmethod
    def fetch_iocs(self) -> List[Dict[str, Any]]:
        """
        Fetches IOCs from the source.
        Returns a list of dicts with keys: ioc_value, ioc_type, first_seen, last_seen, confidence, raw_data
        """
        pass

class AbuseIPDBClient(OSINTClient):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.abuseipdb.com/api/v2"

    def fetch_iocs(self) -> List[Dict[str, Any]]:
        # Mock implementation for MVP if no key provided, or real if key exists
        if not self.api_key or self.api_key == "mock_key":
            return self._get_mock_data()
            
        headers = {
            'Key': self.api_key,
            'Accept': 'application/json'
        }
        params = {
            'count': 100,
            'confidenceMinimum': 90
        }
        try:
            response = requests.get(f"{self.base_url}/blacklist", headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            
            iocs = []
            for item in data.get('data', []):
                iocs.append({
                    "ioc_value": item.get('ipAddress'),
                    "ioc_type": "ip",
                    "first_seen": datetime.utcnow(), # AbuseIPDB blacklist doesn't always give first seen in this endpoint
                    "last_seen": datetime.strptime(item.get('lastReportedAt'), "%Y-%m-%dT%H:%M:%S+00:00") if item.get('lastReportedAt') else datetime.utcnow(),
                    "confidence": item.get('confidenceScore', 0),
                    "raw_data": str(item)
                })
            return iocs
        except Exception as e:
            logger.error(f"AbuseIPDB fetch failed: {e}")
            return []

    def _get_mock_data(self):
        return [
            {"ioc_value": "1.2.3.4", "ioc_type": "ip", "first_seen": datetime.utcnow(), "last_seen": datetime.utcnow(), "confidence": 100, "raw_data": "mock"},
            {"ioc_value": "5.6.7.8", "ioc_type": "ip", "first_seen": datetime.utcnow(), "last_seen": datetime.utcnow(), "confidence": 95, "raw_data": "mock"}
        ]

class AlienVaultOTXClient(OSINTClient):
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("OTX_API_KEY")
        
    def fetch_iocs(self) -> List[Dict[str, Any]]:
        if not self.api_key:
            return []
            
        iocs = []
        try:
            # Example: Get subscribed pulses (simplified)
            url = "https://otx.alienvault.com/api/v1/pulses/subscribed"
            headers = {"X-OTX-API-KEY": self.api_key}
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                for pulse in data.get("results", []):
                    for indicator in pulse.get("indicators", []):
                        iocs.append({
                            "ioc_value": indicator["indicator"],
                            "ioc_type": indicator["type"], # Needs mapping
                            "first_seen": datetime.utcnow(), # OTX has created dates, simplified here
                            "last_seen": datetime.utcnow()
                        })
        except Exception as e:
            logging.error(f"OTX Fetch Error: {e}")
            
        return iocs

class ThreatFoxClient(OSINTClient):
    def __init__(self):
        self.url = "https://threatfox-api.abuse.ch/api/v1/"
        
    def fetch_iocs(self) -> List[Dict[str, Any]]:
        payload = {
            "query": "get_iocs",
            "days": 1
        }
        try:
            response = requests.post(self.url, json=payload)
            response.raise_for_status()
            data = response.json()
            
            if data.get("query_status") != "ok":
                return []
                
            iocs = []
            for item in data.get("data", []):
                ioc_type = "ip" if item.get("ioc_type") in ["ip:port", "ip"] else "domain" if item.get("ioc_type") == "domain" else "hash"
                if ioc_type == "hash" and item.get("ioc_type") not in ["md5", "sha256"]:
                     continue # Skip complex types for now
                     
                iocs.append({
                    "ioc_value": item.get("ioc"),
                    "ioc_type": ioc_type,
                    "first_seen": datetime.strptime(item.get("first_seen_utc"), "%Y-%m-%d %H:%M:%S") if item.get("first_seen_utc") else datetime.utcnow(),
                    "last_seen": datetime.utcnow(), # ThreatFox gives first seen mostly
                    "confidence": item.get("confidence_level", 50),
                    "raw_data": str(item)
                })
            return iocs
        except Exception as e:
            logger.error(f"ThreatFox fetch failed: {e}")
            return []

class USOMClient(OSINTClient):
    def __init__(self):
        self.url = "https://www.usom.gov.tr/api/address/index"

    def fetch_iocs(self) -> List[Dict[str, Any]]:
        try:
            iocs = []
            skip = 0
            limit = 50
            one_year_ago = datetime.utcnow() - timedelta(days=365)
            more_data = True
            
            logger.info("Starting USOM fetch with pagination...")
            
            while more_data:
                # Sleep to avoid rate limiting (429)
                time.sleep(1)
                
                # Fetch batch with retries
                params = {"skip": skip, "limit": limit}
                success = False
                retries = 3
                
                for attempt in range(retries):
                    try:
                        response = requests.get(self.url, params=params, timeout=30)
                        if response.status_code == 429:
                            wait_time = (attempt + 1) * 5 # 5s, 10s, 15s
                            logger.warning(f"USOM Rate Limit (429) at skip={skip}. Retrying in {wait_time}s...")
                            time.sleep(wait_time)
                            continue
                            
                        response.raise_for_status()
                        data = response.json()
                        models = data.get("models", [])
                        success = True
                        break
                    except Exception as e:
                        logger.error(f"USOM batch fetch attempt {attempt+1} failed at skip={skip}: {e}")
                        time.sleep(2) # Short wait for other errors
                
                if not success:
                    logger.error(f"USOM batch fetch failed after {retries} retries at skip={skip}. Skipping batch.")
                    # We could break here, but maybe better to try next batch? 
                    # But if pagination is sequential, missing a batch is weird. 
                    # Let's stop to avoid holes, or just continue? 
                    # If we stop, we lose all subsequent data. If we continue, we miss 50 items.
                    # Let's continue to try to get as much as possible.
                    skip += limit
                    continue

                if not models:
                    break
                
                logger.info(f"Fetched batch: skip={skip}, count={len(models)}")
                
                batch_added = 0
                for item in models:
                    url = item.get("url")
                    if not url:
                        continue
                        
                    # Parse date
                    date_str = item.get("date")
                    first_seen = datetime.utcnow()
                    if date_str:
                        try:
                            # Format: 2025-11-24 23:56:30.485527
                            # USOM dates are likely UTC+3 (TRT), but we parse as naive first
                            first_seen = datetime.strptime(date_str.split('.')[0], "%Y-%m-%d %H:%M:%S")
                        except ValueError:
                            pass

                    # Filter: Only keep items from the last 1 year
                    if first_seen < one_year_ago:
                        more_data = False # Stop fetching if we hit old data (assuming sorted desc)
                        break # Break inner loop

                    # Map type
                    usom_type = item.get("type", "domain").lower()
                    ioc_type = "domain"
                    if usom_type == "ip":
                        ioc_type = "ip"
                    elif usom_type == "url":
                        ioc_type = "domain"
                    
                    # Map criticality to confidence (1-5 -> 20-100)
                    crit = item.get("criticality_level", 3)
                    confidence = crit * 20
                    
                    # Timezone Adjustment for Last Seen: UTC+3
                    last_seen_trt = datetime.utcnow() + timedelta(hours=3)
                    
                    iocs.append({
                        "ioc_value": url,
                        "ioc_type": ioc_type,
                        "first_seen": first_seen,
                        "last_seen": last_seen_trt,
                        "confidence": confidence,
                        "raw_data": str(item)
                    })
                    batch_added += 1
                
                skip += limit
                
                # Safety break to prevent infinite loops if date check fails or data is huge
                if skip > 100000: # Limit to 100k items per cycle
                    logger.warning("USOM fetch hit safety limit (100k items). Stopping.")
                    break
            
            logger.info(f"Returning {len(iocs)} USOM IOCs")
            return iocs
            
        except Exception as e:
            logger.error(f"USOM fetch failed: {e}")
            return []
