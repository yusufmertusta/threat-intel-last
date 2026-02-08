#!/usr/bin/env python3
"""Manuel USOM veri çekme scripti"""
import os
from dotenv import load_dotenv
load_dotenv('/home/s3e/threat-intel/.env')

import sys
sys.path.insert(0, '/home/s3e/threat-intel')

from backend.cloud.osint_client import USOMClient
from backend.cloud.database import engine
from backend.shared.models import AggregatedIOC, IOCType
from backend.shared.reputation import calculate_reputation_score
from sqlmodel import Session, select
from datetime import datetime

def fetch_usom():
    print("USOM verisi çekiliyor (son 1 yıl)...")
    client = USOMClient()
    iocs = client.fetch_iocs()
    
    print(f"İşlenen satır sayısı: {len(iocs)}")
    
    if not iocs:
        print("⚠️ USOM'dan veri alınamadı!")
        return
    
    # İlk 5'i göster
    print("\nÖrnek veriler:")
    for i, ioc in enumerate(iocs[:5]):
        print(f"  {i+1}. {ioc['ioc_value']} ({ioc['ioc_type']})")
    
    # DB'ye kaydet
    print("\nVeritabanına kaydediliyor...")
    total_new = 0
    
    with Session(engine) as session:
        for ioc_data in iocs:
            existing = session.exec(
                select(AggregatedIOC).where(
                    AggregatedIOC.ioc_value == ioc_data['ioc_value']
                )
            ).first()
            
            if existing:
                existing.last_seen = datetime.utcnow()
                existing.sources = "USOMClient"
                session.add(existing)
            else:
                try:
                    itype = IOCType(ioc_data['ioc_type'])
                except:
                    itype = IOCType.DOMAIN
                
                initial_score = calculate_reputation_score(
                    ["USOMClient"],
                    ioc_data['first_seen'],
                    ioc_data['last_seen'],
                    1
                )
                
                new_ioc = AggregatedIOC(
                    ioc_value=ioc_data['ioc_value'],
                    ioc_type=itype,
                    first_seen=ioc_data['first_seen'],
                    last_seen=ioc_data['last_seen'],
                    reputation_score=initial_score,
                    sources="USOMClient"
                )
                session.add(new_ioc)
                total_new += 1
        
        session.commit()
    
    print(f"\n✅ İşlem tamamlandı!")
    print(f"   Yeni kayıt: {total_new}")
    print(f"   Güncellenen: {len(iocs) - total_new}")

if __name__ == "__main__":
    fetch_usom()
