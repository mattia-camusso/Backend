"""Direct database test"""
import asyncio
import sys
sys.path.append('.')

from shared.database_utils import create_database_engine
from shared.auth_utils import get_password_hash
from sqlalchemy import text

async def test_db_insert():
    engine = create_database_engine()
    
    password = "test123"
    print(f"Password: {password}")
    
    # Hash the password
    hashed = get_password_hash(password)
    print(f"Hashed: {hashed[:50]}...")
    
    # Try to insert directly into database
    async with engine.begin() as conn:
        await conn.execute(
            text("INSERT INTO users (email, hashed_password, is_active) VALUES (:email, :hashed, :active)"),
            {"email": "dbtest@example.com", "hashed": hashed, "active": True}
        )
        print("User inserted successfully!")
        
        # Query it back
        result = await conn.execute(
            text("SELECT * FROM users WHERE email = :email"),
            {"email": "dbtest@example.com"}
        )
        row = result.fetchone()
        if row:
            print(f"User found: ID={row.id}, Email={row.email}")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(test_db_insert())
