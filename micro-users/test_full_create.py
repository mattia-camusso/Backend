#!/usr/bin/env python3
"""Test the full create_user flow"""
import asyncio
import sys
sys.path.append('..')

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

from database import get_db
from models import User as UserModel
from schemas import UserCreate
from shared.auth_utils import get_password_hash

async def test_create_user():
    # Create database session
    from shared.database_utils import create_database_engine, create_session_maker
    engine = create_database_engine()
    SessionLocal = create_session_maker(engine)
    
    async with SessionLocal() as db:
        # Test user data
        user_data = UserCreate(email="testdirect@example.com", password="test123")
        
        print(f"Email: {user_data.email}")
        print(f"Password: {user_data.password}")
        print(f"Password type: {type(user_data.password)}")
        print(f"Password length: {len(user_data.password)}")
        
        # Check if user exists
        result = await db.execute(
            select(UserModel).filter(UserModel.email == user_data.email)
        )
        existing_user = result.scalars().first()
        
        if existing_user:
            print("User already exists, skipping...")
            return
        
        # Hash password
        try:
            print("Hashing password...")
            hashed_password = get_password_hash(user_data.password)
            print(f"Hash successful: {hashed_password[:50]}...")
        except Exception as e:
            print(f"Hash error: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            return
        
        # Create user
        new_user = UserModel(
            email=user_data.email,
            hashed_password=hashed_password
        )
        
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        
        print(f"User created: {new_user.email} (ID: {new_user.id})")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(test_create_user())
