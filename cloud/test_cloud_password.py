from sqlmodel import Session, select
from backend.cloud.database import engine
from backend.shared.models import User
from backend.shared.auth import verify_password

def test_password():
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == "admin")).first()
        
        if not user:
            print("User 'admin' not found!")
            return
            
        print(f"User found: {user.username}")
        print(f"Hashed password: {user.hashed_password[:50]}...")
        
        # Test various passwords
        test_passwords = ["admin", "password", "Password", "admin123"]
        
        for pwd in test_passwords:
            result = verify_password(pwd, user.hashed_password)
            print(f"  Testing '{pwd}': {'✓ MATCH' if result else '✗ NO MATCH'}")

if __name__ == "__main__":
    test_password()
