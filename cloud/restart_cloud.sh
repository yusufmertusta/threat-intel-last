#!/bin/bash
cd /home/s3e/threat-intel

echo "Stopping Cloud Backend..."
pkill -f "uvicorn backend.cloud.main:app"
pkill -f "backend.cloud.worker"

echo "Waiting for processes to exit..."
sleep 3

echo "Starting Cloud Backend..."
# We use nohup to ensure it keeps running
nohup ./start_cloud.sh > cloud.log 2>&1 &

echo "Backend restarted. Check cloud.log for details."
