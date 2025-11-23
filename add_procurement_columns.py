"""Add procurement columns to products table"""
import asyncio
from sqlalchemy import text
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine

async def add_procurement_columns():
    engine = create_database_engine(echo=False)
    
    async with engine.begin() as conn:
        # Check if columns exist first
        result = await conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='products' AND column_name='on_hand'
        """))
        
        if not result.scalar():
            print("Adding procurement columns to products table...")
            await conn.execute(text("""
                ALTER TABLE products 
                ADD COLUMN on_hand INTEGER NOT NULL DEFAULT 0,
                ADD COLUMN lead_time INTEGER
            """))
            print("✅ Procurement columns added successfully")
        else:
            print("ℹ️ Procurement columns already exist")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(add_procurement_columns())
