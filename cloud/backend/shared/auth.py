from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, select
from .models import User

# Secret key for JWT (should be in env vars in production)
SECRET_KEY = "supersecretkey_change_this_in_production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt



import os
from sqlmodel import create_engine
from backend.cloud.database import get_session

# Validates X-Customer-ID header against the user's customer_id if present
from fastapi import Header

def get_current_user(
    token: str = Depends(oauth2_scheme), 
    x_customer_id: Optional[str] = Header(None, alias="X-Customer-ID"),
    session: Session = Depends(get_session)
):
    print("DEBUG: get_current_user called")
    """
    Dependency to get current authenticated user from JWT token OR API Key.
    Returns the User object (not just username) to allow access to customer_id.
    """
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # CASE 1: Try JWT
    username = None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
    except JWTError:
        # JWT failed, maybe it's an API Key?
        pass

    user = None
    
    # We need a session to check DB for User
    # session is passed as dependency
    if username:
        user = session.exec(select(User).where(User.username == username)).first()
    else:
        # CASE 2: API Key
        # Treat the 'token' as an API Key
        user = session.exec(select(User).where(User.api_key == token)).first()
        
    if user is None:
        raise credentials_exception
        
    # Validate Customer ID Hardening
    if x_customer_id and user.customer_id:
        if x_customer_id != user.customer_id:
            # Log spoofing attempt here
            raise HTTPException(status_code=403, detail="Customer ID mismatch.")

    return user
