from sqlmodel import Session, select
from backend.onprem.database import engine
from backend.shared.models import CustomList, ListType
import os

def debug():
    with Session(engine) as session:
        # 1. Check Whitelist in DB
        print("Checking Whitelist in DB...")
        whitelist = session.exec(select(CustomList).where(CustomList.list_type == ListType.WHITELIST)).all()
        whitelisted_ips = set()
        found = False
        target_ip = "162.13.58.107"
        
        for item in whitelist:
            val = item.ioc_value.strip().lower()
            whitelisted_ips.add(val)
            print(f" - Whitelisted: '{val}'")
            if val == target_ip:
                found = True
        
        if found:
            print(f"SUCCESS: Target IP '{target_ip}' found in Whitelist DB.")
        else:
            print(f"FAILURE: Target IP '{target_ip}' NOT found in Whitelist DB.")

        # 2. Check File Content
        filepath = "downloads/iplist.txt"
        if os.path.exists(filepath):
            print(f"\nReading {filepath}...")
            with open(filepath, "r") as f:
                lines = f.readlines()
                
            raw_count = len(lines)
            print(f"Total lines in file: {raw_count}")
            
            # Check raw presence
            file_found = False
            for line in lines:
                if target_ip in line:
                    print(f"TARGET IP FOUND IN RAW FILE: '{line.strip()}'")
                    file_found = True
                    break
            
            if not file_found:
                print("Target IP NOT found in raw iplist.txt. (So it shouldn't be in the output regardless of whitelist)")
            
            # 3. Test Filter Logic
            print("\nTesting Filter Logic...")
            filtered_list = [line.strip() for line in lines if line.strip() and line.strip().lower() not in whitelisted_ips]
            
            if target_ip in filtered_list:
                 print(f"FAILURE: Logic Test Failed. '{target_ip}' is STILL in the filtered list.")
            else:
                 print(f"SUCCESS: Logic Test Passed. '{target_ip}' was successfully filtered out.")
                 
        else:
            print(f"File {filepath} does not exist.")

if __name__ == "__main__":
    debug()
