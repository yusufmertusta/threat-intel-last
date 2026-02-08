from datetime import datetime, timedelta
from typing import List, Dict

def calculate_reputation_score(sources: List[str], first_seen: datetime, last_seen: datetime, report_count: int) -> int:
    """
    Calculates a reputation score (0-100) for an IOC.
    
    Factors:
    1. Source Reliability (40%): Paid sources have higher weight.
    2. Recency (30%): Newer threats are more critical.
    3. Frequency (30%): More reports imply higher certainty.
    """
    
    # 1. Source Reliability
    score_source = 0
    paid_sources = ["AbuseIPDB", "VirusTotal"] # Example paid sources
    
    for source in sources:
        if any(ps in source for ps in paid_sources):
            score_source += 20 # High trust
        elif "Customer-" in source or "Customer Blacklist" in source:
             score_source += 15 # Medium-High trust for customer reports (crowdsourcing)
        else:
            score_source += 10 # Medium trust
            
    score_source = min(score_source, 40) # Cap at 40
    
    # 2. Recency
    score_recency = 0
    now = datetime.utcnow()
    age_days = (now - last_seen).days
    
    if age_days < 1:
        score_recency = 30
    elif age_days < 7:
        score_recency = 20
    elif age_days < 30:
        score_recency = 10
    else:
        score_recency = 5
        
    # 3. Frequency
    score_freq = 0
    if report_count > 10:
        score_freq = 30
    elif report_count > 5:
        score_freq = 20
    elif report_count > 1:
        score_freq = 10
    else:
        score_freq = 5
        
    total_score = score_source + score_recency + score_freq
    return min(total_score, 100)
