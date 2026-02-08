import os

def load_env():
    if os.path.exists(".env"):
        with open(".env") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"): continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    os.environ[key] = value

load_env()

from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import User
from backend.shared.auth import get_password_hash

def create_admin():
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == "admin")).first()
        if not user:
            print("Creating admin user...")
            admin_user = User(
                username="admin",
                hashed_password=get_password_hash("password"),
                role="admin"
            )
            session.add(admin_user)
            session.commit()
            print("Admin user created.")
        else:
            print("Admin user already exists. Resetting password...")
            user.hashed_password = get_password_hash("password")
            session.add(user)
            session.commit()
            print("Admin password reset to 'password'.")

if __name__ == "__main__":
    create_admin()
