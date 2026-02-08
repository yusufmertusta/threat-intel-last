from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import User
from backend.shared.auth import get_password_hash

def update_pwd():
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == "admin")).first()
        if user:
            print("Updating admin password...")
            user.hashed_password = get_password_hash("password123")
            session.add(user)
            session.commit()
            print("Password updated to 'password123'.")
        else:
            print("Admin user not found.")

if __name__ == "__main__":
    update_pwd()
