from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import User

def list_users():
    with Session(engine) as session:
        users = session.exec(select(User)).all()
        
        if not users:
            print("No users found in database!")
        else:
            print(f"Found {len(users)} user(s):")
            for user in users:
                print(f"  - ID: {user.id}, Username: {user.username}, Role: {user.role}")
                print(f"    Hashed Password: {user.hashed_password[:50]}...")

if __name__ == "__main__":
    list_users()
