from sqlmodel import SQLModel, create_engine
import os
import sys

# Load .env manually
try:
    with open(".env", "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key] = value
except Exception as e:
    print(f"Error loading .env: {e}")

# Add current directory to path
sys.path.append(os.getcwd())

from backend.shared.models import * # Import all models

database_url = os.getenv("DATABASE_URL")
if not database_url:
    print("DATABASE_URL not set")
    sys.exit(1)

engine = create_engine(database_url)
SQLModel.metadata.drop_all(engine)
print("Database reset complete.")
