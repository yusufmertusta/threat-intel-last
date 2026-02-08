#!/bin/bash
cd /home/s3e/threat-intel
source venv/bin/activate

# Load environment variables
export $(cat .env | xargs)

# Start Worker in background
python3 -m backend.cloud.worker &

# Start backend (Port 9000 - Production)
uvicorn backend.cloud.main:app --host 0.0.0.0 --port 9000 --workers 4
