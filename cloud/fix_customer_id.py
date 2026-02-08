#!/usr/bin/env python3
"""
Script to fix customer_id in ThreatLog (OnPrem) and IOC sources (Cloud)
"""
import os
import json

# Database URLs - same database for both OnPrem and Cloud tables in this setup
DB_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/threat_intel_cloud")

def fix_onprem_customer_id():
    """Update ThreatLog records to use correct customer_id from Settings"""
    import psycopg2
    
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    
    # Get customer_id from Settings
    cur.execute("SELECT customer_id FROM settings LIMIT 1")
    result = cur.fetchone()
    
    if result:
        customer_id = result[0]
        print(f"Found customer_id in Settings: {customer_id}")
    else:
        customer_id = "CUST-001"
        print(f"No settings found, using default: {customer_id}")
    
    # Update ThreatLog records with DEFAULT_CUST
    cur.execute("""
        UPDATE threatlog 
        SET customer_id = %s 
        WHERE customer_id = 'DEFAULT_CUST' OR customer_id = 'DEFAULT-CUST'
    """, (customer_id,))
    
    updated_count = cur.rowcount
    print(f"Updated {updated_count} ThreatLog records to customer_id: {customer_id}")
    
    conn.commit()
    cur.close()
    conn.close()
    
    return customer_id

def fix_cloud_ioc_sources(customer_id):
    """Update AggregatedIOC sources to use correct customer_id"""
    import psycopg2
    
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    
    # Get all IOCs with DEFAULT_CUST in sources
    cur.execute("SELECT id, sources FROM aggregatedioc WHERE sources LIKE '%DEFAULT_CUST%' OR sources LIKE '%DEFAULT-CUST%'")
    rows = cur.fetchall()
    
    updated_count = 0
    for row in rows:
        ioc_id, sources_str = row
        try:
            # Replace DEFAULT_CUST with actual customer_id
            new_sources = sources_str.replace("DEFAULT_CUST", customer_id).replace("DEFAULT-CUST", customer_id)
            cur.execute("UPDATE aggregatedioc SET sources = %s WHERE id = %s", (new_sources, ioc_id))
            updated_count += 1
        except Exception as e:
            print(f"Error updating IOC {ioc_id}: {e}")
    
    print(f"Updated {updated_count} AggregatedIOC records with correct customer_id: {customer_id}")
    
    conn.commit()
    cur.close()
    conn.close()

if __name__ == "__main__":
    print("=" * 50)
    print("Fixing Customer ID in OnPrem and Cloud databases")
    print("=" * 50)
    
    # Step 1: Fix OnPrem ThreatLog records
    print("\n[1] Fixing OnPrem ThreatLog records...")
    customer_id = fix_onprem_customer_id()
    
    # Step 2: Fix Cloud AggregatedIOC sources
    print("\n[2] Fixing Cloud AggregatedIOC sources...")
    fix_cloud_ioc_sources(customer_id)
    
    print("\n" + "=" * 50)
    print("Done!")
    print("=" * 50)
