from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import User
from backend.shared.auth import get_password_hash

def set_specific_password(password):
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == "admin")).first()
        if user:
            print(f"Updating admin password to '{password}'...")
            user.hashed_password = get_password_hash(password)
            session.add(user)
            session.commit()
            print("Password updated successfully.")
        else:
            print("Admin user not found.")

if __name__ == "__main__":
    set_specific_password("admin123")
