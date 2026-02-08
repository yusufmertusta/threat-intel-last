import os
import shutil
import sys
from pathlib import Path

def create_prod_build():
    root = Path.cwd()
    prod_dir = root / "prod"
    
    # Clean prod dir
    if prod_dir.exists():
        shutil.rmtree(prod_dir)
    prod_dir.mkdir()
    
    # --- Build On-Prem ---
    print("Building On-Prem Production Artifact...")
    onprem_dir = prod_dir / "onprem"
    onprem_dir.mkdir()
    
    # 1. Backend Code
    # Copy backend/onprem -> prod/onprem/backend/onprem
    # Copy backend/shared -> prod/onprem/backend/shared
    # Copy backend/__init__.py
    (onprem_dir / "backend").mkdir()
    (onprem_dir / "backend" / "onprem").mkdir()
    (onprem_dir / "backend" / "shared").mkdir()
    
    # Copy files function
    def copy_dir(src, dst):
        if src.exists():
            shutil.copytree(src, dst, dirs_exist_ok=True)
            
    copy_dir(root / "backend" / "onprem", onprem_dir / "backend" / "onprem")
    copy_dir(root / "backend" / "shared", onprem_dir / "backend" / "shared")
    shutil.copy2(root / "backend" / "__init__.py", onprem_dir / "backend" / "__init__.py")
    
    # 2. Frontend Dist (Assuming already built for OnPrem)
    # If we had separate builds, we'd pick the right one. 
    # For now, we assume frontend/dist is the current build.
    if (root / "frontend" / "dist").exists():
        shutil.copytree(root / "frontend" / "dist", onprem_dir / "frontend" / "dist")
    else:
        print("Warning: frontend/dist not found. Please build frontend first.")

    # 3. Requirements & Scripts
    shutil.copy2(root / "requirements.txt", onprem_dir / "requirements.txt")
    if (root / ".env").exists():
        shutil.copy2(root / ".env", onprem_dir / ".env")
        
    # Copy startup script specially modified? 
    # Or we just create a new one.
    with open(onprem_dir / "start.sh", "w") as f:
        f.write("#!/bin/bash\n")
        f.write("cd " + str(onprem_dir) + "\n")
        # Assuming venv is external or we re-create it. 
        # Typically in prod we might use a global python or a specific venv.
        # User's service file points to /home/user1/threat-intel/venv
        # We can reuse that venv path or create a new one.
        # Ideally, we should symlink the venv or expect one in the prod dir.
        # Let's assume we use the central venv for simplicity, or we should create one.
        f.write("source /home/user1/threat-intel/venv/bin/activate\n") 
        f.write("exec uvicorn backend.onprem.main:app --host 0.0.0.0 --port 9000\n")
    os.chmod(onprem_dir / "start.sh", 0o755)

    print("On-Prem Build Complete at prod/onprem")

    # --- Build Cloud ---
    print("Building Cloud Production Artifact...")
    cloud_dir = prod_dir / "cloud"
    cloud_dir.mkdir()
    
    (cloud_dir / "backend").mkdir()
    (cloud_dir / "backend" / "cloud").mkdir()
    (cloud_dir / "backend" / "shared").mkdir()
    
    copy_dir(root / "backend" / "cloud", cloud_dir / "backend" / "cloud")
    copy_dir(root / "backend" / "shared", cloud_dir / "backend" / "shared")
    shutil.copy2(root / "backend" / "__init__.py", cloud_dir / "backend" / "__init__.py")
    
    # Cloud likely needs a different frontend build (cloud mode), but sticky to current dist if generic.
    # Ideally we should rebuild frontend for cloud.
    # For this task, we skip rebuilding frontend to avoid nodejs usage unless requested.
    # We just copy dist if exists.
    if (root / "frontend" / "dist").exists():
        shutil.copytree(root / "frontend" / "dist", cloud_dir / "frontend" / "dist")

    shutil.copy2(root / "requirements.txt", cloud_dir / "requirements.txt")
    if (root / ".env.cloud").exists():
        shutil.copy2(root / ".env.cloud", cloud_dir / ".env")
        
    print("Cloud Build Complete at prod/cloud")
    
    print("\nProduction Separation Complete.")
    print("You can now run the On-Prem server from: prod/onprem")
    print("You can deploy the Cloud folder from: prod/cloud")

if __name__ == "__main__":
    create_prod_build()
