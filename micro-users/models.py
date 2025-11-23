"""Database models for micro-users service"""
from sqlalchemy import Boolean, Column, Integer, String
import sys
sys.path.append('..')
from shared.database_utils import Base


class User(Base):
    """User model"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
