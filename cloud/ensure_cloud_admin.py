from dotenv import load_dotenv
load_dotenv() # Load env vars first

from sqlmodel import Session, select
from backend.cloud.database import engine, create_db_and_tables
from backend.shared.models import User
from backend.shared.auth import get_password_hash

def ensure_admin():
    create_db_and_tables()
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == "admin")).first()
        if not user:
            print("Creating admin user...")
            user = User(
                username="admin",
                hashed_password=get_password_hash("password123"),
                role="cloud_admin"
            )
            session.add(user)
            session.commit()
            print("Admin created: admin / password123")
        else:
            print("Admin exists.")
            # Optional: Reset password if exists to be sure
            user.hashed_password = get_password_hash("password123")
            session.add(user)
            session.commit()
            print("Admin password reset to: password123")

if __name__ == "__main__":
    ensure_admin()
