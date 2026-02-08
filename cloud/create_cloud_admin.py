from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import User
from backend.shared.auth import get_password_hash

def create_admin():
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == "admin")).first()
        if not user:
            print("Creating admin user...")
            user = User(
                username="admin",
                hashed_password=get_password_hash("admin"),
                role="admin"
            )
            session.add(user)
            session.commit()
            print("Admin user created.")
        else:
            print("Admin user already exists.")

if __name__ == "__main__":
    create_admin()
