"""Pydantic schemas for micro-access service"""
from pydantic import BaseModel


class Token(BaseModel):
    """Token response schema"""
    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Token data schema"""
    email: str | None = None


class LoginRequest(BaseModel):
    """Login request schema"""
    username: str  # OAuth2 uses 'username' field
    password: str
