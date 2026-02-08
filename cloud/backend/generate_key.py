
import os
import secrets
import sys
from sqlmodel import Session, create_engine, select
from backend.shared.models import User

# USAGE: python3 backend/generate_key.py <username> [customer_id]

database_url = os.getenv("DATABASE_URL")
if not database_url:
    print("Error: DATABASE_URL environment variable not set.")
    sys.exit(1)

engine = create_engine(database_url)

def generate_key(username: str, customer_id: str = None):
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == username)).first()
        if not user:
            print(f"User '{username}' not found.")
            return

        api_key = f"ak_{secrets.token_urlsafe(32)}"
        user.api_key = api_key
        if customer_id:
            user.customer_id = customer_id
            
        session.add(user)
        session.commit()
        session.refresh(user)
        
        print(f"SUCCESS: Generated API Key for user '{username}':")
        print(f"API Key: {user.api_key}")
        print(f"Customer ID: {user.customer_id}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 backend/generate_key.py <username> [customer_id]")
        sys.exit(1)
        
    username = sys.argv[1]
    cust_id = sys.argv[2] if len(sys.argv) > 2 else None
    generate_key(username, cust_id)
