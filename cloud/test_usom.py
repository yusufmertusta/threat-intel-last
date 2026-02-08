import os

def load_env():
    if os.path.exists(".env"):
        with open(".env") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"): continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    os.environ[key] = value

load_env()

from backend.cloud.osint_client import USOMClient
import logging

logging.basicConfig(level=logging.INFO)

def test_usom():
    print("Initializing USOM Client...")
    client = USOMClient()
    print("Fetching USOM data...")
    try:
        iocs = client.fetch_iocs()
        print(f"Fetched {len(iocs)} IOCs.")
        if len(iocs) > 0:
            print("Sample IOC:", iocs[0])
    except Exception as e:
        print(f"Error fetching USOM data: {e}")

if __name__ == "__main__":
    test_usom()
