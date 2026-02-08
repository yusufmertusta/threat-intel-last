from sqlmodel import SQLModel, create_engine, Session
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

from backend.shared.models import *
from backend.shared.auth import get_password_hash

database_url = os.getenv("DATABASE_URL")
if not database_url:
    print("DATABASE_URL not set")
    sys.exit(1)

engine = create_engine(database_url)

# Create all tables
SQLModel.metadata.create_all(engine)
print("Database tables created.")

# Create default users
with Session(engine) as session:
    # Admin user
    admin = User(
        username="admin",
        hashed_password=get_password_hash("admin123"),
        role="admin",
        is_active=True
    )
    
    # Cloud admin user  
    cloud_admin = User(
        username="cloud_admin",
        hashed_password=get_password_hash("cloud123"),
        role="cloud_admin",
        is_active=True
    )
    
    # Regular user
    user = User(
        username="user",
        hashed_password=get_password_hash("user123"),
        role="user",
        is_active=True
    )
    
    session.add(admin)
    session.add(cloud_admin)
    session.add(user)
    session.commit()
    
    print("✓ Default users created:")
    print("  - admin / admin123 (role: admin)")
    print("  - cloud_admin / cloud123 (role: cloud_admin)")
    print("  - user / user123 (role: user)")

print("\nDatabase initialization complete!")
