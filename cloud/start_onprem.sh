#!/bin/bash
cd /home/s3e/threat-intel
source venv/bin/activate

# Load environment variables - Use OnPrem database
export DATABASE_URL="postgresql://user:password@localhost/threat_intel_onprem"
export SECRET_KEY="onprem_secret_key"
export ALGORITHM="HS256"
export ACCESS_TOKEN_EXPIRE_MINUTES="30"


# Start backend on port 9001 (Cloud is on 9000)
uvicorn backend.onprem.main:app --host 0.0.0.0 --port 9001 --workers 2
