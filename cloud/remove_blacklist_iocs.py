#!/usr/bin/env python3
"""
Script to remove blacklist items from AggregatedIOC table
"""
import os
import psycopg2

DB_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/threat_intel_cloud")

def remove_blacklist_iocs():
    """Remove IOCs that have 'Blacklist' or 'Manual' in their sources"""
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    
    # Count before deletion
    cur.execute("SELECT COUNT(*) FROM aggregatedioc WHERE sources LIKE '%Blacklist%' OR sources LIKE '%Manual%'")
    count_before = cur.fetchone()[0]
    print(f"Found {count_before} IOCs with Blacklist/Manual sources")
    
    # Delete blacklist items
    cur.execute("DELETE FROM aggregatedioc WHERE sources LIKE '%Blacklist%' OR sources LIKE '%Manual%'")
    deleted = cur.rowcount
    print(f"Deleted {deleted} IOCs")
    
    conn.commit()
    cur.close()
    conn.close()
    
    return deleted

if __name__ == "__main__":
    print("Removing Blacklist items from AggregatedIOC...")
    deleted = remove_blacklist_iocs()
    print(f"Done! Removed {deleted} items.")
