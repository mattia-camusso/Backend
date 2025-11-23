"""
Migration script to add operation-level tracking fields
Run this script to add operation_order and machine_class columns
"""

import asyncio
import sys
sys.path.append('..')
from database import engine
from sqlalchemy import text

async def run_migration():
    """Add operation-level tracking columns to saved_production_orders"""
    async with engine.begin() as conn:
        # Add operation_order column
        await conn.execute(text("""
            ALTER TABLE saved_production_orders 
            ADD COLUMN IF NOT EXISTS operation_order INTEGER
        """))
        
        # Add machine_class column
        await conn.execute(text("""
            ALTER TABLE saved_production_orders 
            ADD COLUMN IF NOT EXISTS machine_class VARCHAR
        """))
        
        print("✓ Successfully added operation-level tracking columns")
        print("✓ Columns: operation_order, machine_class")

if __name__ == "__main__":
    print("Running operation-level tracking migration...")
    asyncio.run(run_migration())
    print("Migration complete!")
