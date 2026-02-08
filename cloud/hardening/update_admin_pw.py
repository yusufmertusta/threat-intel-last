import secrets
import string
from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import User
from backend.shared.auth import get_password_hash

def generate_strong_password(length=16):
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(alphabet) for i in range(length))

def update_admin_password():
    new_password = generate_strong_password()
    
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == "admin")).first()
        if user:
            print("Updating admin password...")
            user.hashed_password = get_password_hash(new_password)
            session.add(user)
            session.commit()
            print("="*60)
            print(f"NEW ADMIN PASSWORD: {new_password}")
            print("="*60)
            print("SAVE THIS PASSWORD IMMEDIATELY. IT WILL NOT BE SHOWN AGAIN.")
        else:
            print("Admin user not found.")

if __name__ == "__main__":
    update_admin_password()
