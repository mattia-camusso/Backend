"""Pydantic schemas for micro-users service"""
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional


class UserBase(BaseModel):
    """Base user schema"""
    email: EmailStr


class UserCreate(UserBase):
    """Schema for creating a user"""
    password: str = Field(..., min_length=1)


class UserLogin(BaseModel):
    """Schema for user login"""
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserUpdate(BaseModel):
    """Schema for updating a user"""
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=1)
    is_active: Optional[bool] = None


class User(UserBase):
    """User response schema"""
    id: int
    is_active: bool
    
    class Config:
        from_attributes = True


class UserInDB(User):
    """User schema including hashed password"""
    hashed_password: str
