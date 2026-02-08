"""
Pydantic schemas for API request/response bodies
Separates SQLModel database models from API request/response models for Pydantic v2 compatibility
"""
from pydantic import BaseModel
from typing import Optional

class SettingsUpdate(BaseModel):
    """Schema for updating settings - separates from SQLModel"""
    customer_id: Optional[str] = None
    smtp_server: Optional[str] = None
    smtp_port: Optional[str] = None
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    alert_email: Optional[str] = None
    edl_iplist: Optional[bool] = None
    edl_domainlist: Optional[bool] = None
    edl_usomip: Optional[bool] = None
    edl_custom_blacklist: Optional[bool] = None
    edl_custom_whitelist: Optional[bool] = None
    ssh_host: Optional[str] = None
    ssh_port: Optional[int] = None
    ssh_username: Optional[str] = None
    ssh_password: Optional[str] = None
    ssh_key_path: Optional[str] = None
    cloud_api_port: Optional[int] = None

class CustomListCreate(BaseModel):
    """Schema for creating custom list items"""
    customer_id: str
    list_type: str  # "blacklist" or "whitelist"
    ioc_value: str
    description: Optional[str] = None
    shared_with_cloud: bool = False

class UserCreate(BaseModel):
    """Schema for user registration"""
    username: str
    password: str  # Will be hashed before storing
    role: Optional[str] = "user"
