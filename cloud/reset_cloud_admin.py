from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import User
from backend.shared.auth import get_password_hash

def reset_admin():
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == "admin")).first()
        if user:
            print(f"Found user: {user.username}")
            new_hash = get_password_hash("password")
            user.hashed_password = new_hash
            session.add(user)
            session.commit()
            print("Password reset to 'password'.")
        else:
            print("User 'admin' not found! Creating it.")
            user = User(
                username="admin",
                hashed_password=get_password_hash("password"),
                role="admin"
            )
            session.add(user)
            session.commit()
            print("User 'admin' created with password 'password'.")

if __name__ == "__main__":
    reset_admin()
