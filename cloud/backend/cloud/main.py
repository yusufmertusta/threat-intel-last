from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from backend.cloud.database import create_db_and_tables
from backend.cloud.api import router
from backend.cloud.worker import OSINTWorker

worker = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global worker
    create_db_and_tables()
    
    # Start OSINT Worker
    worker = OSINTWorker(interval_seconds=300) # Run every 5 minutes
    worker.daemon = True
    worker.start()
    print("OSINT Worker started.")
    
    yield
    
    if worker:
        worker.stop()
        print("OSINT Worker stopped.")

app = FastAPI(title="Cyber Threat Intelligence - Cloud", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles
import os
from fastapi.responses import FileResponse

app.include_router(router, prefix="/api")

# Mount static files
if os.path.exists("frontend/dist"):
    app.mount("/assets", StaticFiles(directory="frontend/dist/assets"), name="assets")

@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    print(f"DEBUG: serve_spa caught request for path: '{full_path}'") # Debug print
    
    # Check if file exists in dist (e.g. vite.svg, favicon.ico)
    file_path = os.path.join("frontend/dist", full_path)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return FileResponse(file_path)
    
    # Otherwise return index.html for SPA routing
    index_path = os.path.join("frontend/dist", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Frontend not found"}
