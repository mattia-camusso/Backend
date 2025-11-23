"""Add status column to demand table"""
import asyncio
from sqlalchemy import text
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine

async def add_status_column():
    engine = create_database_engine(echo=False)
    
    async with engine.begin() as conn:
        # Check if column exists first
        result = await conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='demand' AND column_name='status'
        """))
        
        if not result.scalar():
            print("Adding status column to demand table...")
            await conn.execute(text("""
                ALTER TABLE demand 
                ADD COLUMN status VARCHAR NOT NULL DEFAULT 'pending'
            """))
            print("✅ Status column added successfully")
        else:
            print("ℹ️ Status column already exists")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(add_status_column())
