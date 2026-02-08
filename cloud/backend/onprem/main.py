import os
import threading
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from backend.onprem.database import create_db_and_tables
from backend.onprem.api import router
from backend.onprem.syslog_collector import SyslogCollector
from backend.onprem.tunnel import tunnel_manager
from backend.onprem.cloud_poller import CloudPoller
from backend.onprem.warning_service import WarningService
from backend.onprem.sync_service import SyncService

collector = None
poller = None
warning_service = None
sync_service = None


collector = None
poller = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global collector, poller, warning_service, sync_service


    # Check if running in main process (for reloaders)
    is_main_process = os.getenv("RUN_MAIN") == "true" or True # Simplified for now

    # DB setup
    create_db_and_tables()

    # Start components
    if is_main_process:
        # Start Syslog Collector
        try:
            if collector is None:
                collector = SyslogCollector()
                collector.daemon = True
                collector.start()
                print("Syslog Collector started.")
        except Exception as e:
            print(f"Warning: Could not start Syslog Collector: {e}")
            collector = None
        
        # Start Cloud Poller
        try:
            if poller is None:
                # Ensure downloads dir exists
                download_dir = os.path.join(os.getcwd(), "downloads")
                if not os.path.exists(download_dir):
                    os.makedirs(download_dir)
                    
                poller = CloudPoller(download_dir=download_dir)
                poller.daemon = True
                poller.start()
                print("Cloud Poller started.")
        except Exception as e:
            print(f"Warning: Could not start Cloud Poller: {e}")
            poller = None
        
        # Start SSH Tunnel
        try:
            tunnel_manager.start()
        except Exception as e:
            print(f"Warning: Could not start SSH Tunnel: {e}")


        # Start Warning Service
        try:
            if warning_service is None:
                warning_service = WarningService()
                warning_service.daemon = True
                warning_service.start()
                print("Warning Service started.")
        except Exception as e:
            print(f"Warning: Could not start Warning Service: {e}")

        # Start Sync Service
        try:
            if sync_service is None:
                sync_service = SyncService()
                sync_service.daemon = True
                sync_service.start()
                print("Sync Service started.")
        except Exception as e:
            print(f"Warning: Could not start Sync Service: {e}")

    yield

    # Shutdown
    if is_main_process:
        if collector:
            collector.stop()
            print("Syslog Collector stopped.")
        
        if poller:
            poller.stop()
            print("Cloud Poller stopped.")
        
        tunnel_manager.stop()
        
        if warning_service:
            warning_service.stop()
            print("Warning Service stopped.")
            
        if sync_service:
            sync_service.stop()
            print("Sync Service stopped.")


# FastAPI app
app = FastAPI(title="Cyber Threat Intelligence - On-Prem", lifespan=lifespan)
import sys
print("DEBUG: Router routes:", [r.path for r in router.routes])
sys.stdout.flush()
app.include_router(router)

# Mount downloads directory for EDL access
# Access via http://localhost:9000/txt/iplist.txt
download_path = os.path.join(os.getcwd(), "downloads")
if not os.path.exists(download_path):
    os.makedirs(download_path)
app.mount("/txt", StaticFiles(directory=download_path), name="txt")

@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "On-Prem Service is running"}

@app.post("/api/trigger-sync")
def trigger_sync():
    if sync_service:
        # Run sync in a separate thread to avoid blocking
        threading.Thread(target=sync_service.sync_data).start()
        return {"status": "ok", "message": "Sync triggered"}
    return {"status": "error", "message": "Sync service not available"}

# Mount assets
if os.path.exists("frontend/dist/assets"):
    app.mount("/assets", StaticFiles(directory="frontend/dist/assets"), name="assets")

from fastapi.responses import FileResponse

@app.get("/{full_path:path}")
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    # Prevent SPA catch-all from serving HTML for missing API endpoints
    # This helps debugging and prevents "unexpected token <" or ".map is not a function" errors
    api_prefixes = ["dashboard/", "auth/", "logs/", "system/", "lists/", "settings", "firewall/", "edl/", "false-positive"]
    if any(full_path.startswith(prefix) for prefix in api_prefixes):
        return {"error": f"API Endpoint not found: {full_path}"}
        
    print(f"DEBUG: serve_spa hit for {full_path}")
    # Check if file exists in dist (e.g. vite.svg, favicon.ico)
    file_path = os.path.join("frontend/dist", full_path)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return FileResponse(file_path)
    
    # Default to index.html for SPA routing
    index_path = "frontend/dist/index.html"
    if os.path.exists(index_path):
        return FileResponse(index_path)
    
    return {"error": "Frontend not found. Please build the frontend."}
