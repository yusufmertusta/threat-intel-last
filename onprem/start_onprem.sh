#!/bin/bash
cd /home/user1/threat-intel
source venv/bin/activate
export $(grep -v '^#' .env | xargs)
exec uvicorn backend.onprem.main:app --host 0.0.0.0 --port 9000
