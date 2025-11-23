"""Add working_hours column to machines table"""
import asyncio
from sqlalchemy import text
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine

async def add_working_hours_column():
    engine = create_database_engine(echo=False)
    
    async with engine.begin() as conn:
        # Check if column exists first
        result = await conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='machines' AND column_name='working_hours'
        """))
        
        if not result.scalar():
            print("Adding working_hours column to machines table...")
            await conn.execute(text("""
                ALTER TABLE machines 
                ADD COLUMN working_hours FLOAT NOT NULL DEFAULT 10.0
            """))
            print("✅ working_hours column added successfully")
        else:
            print("ℹ️ working_hours column already exists")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(add_working_hours_column())
