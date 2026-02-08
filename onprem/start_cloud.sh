#!/bin/bash
cd /home/s3e/threat-intel
source venv/bin/activate

# Load environment variables
export $(cat .env | xargs)

# Start backend
python3 -m backend.cloud.main
