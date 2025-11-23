"""
Migration script to create saved_plans tables
Run this script to add plan persistence to the database
"""

import asyncio
import sys
sys.path.append('..')
from database import engine
from models import Base

async def run_migration():
    """Create tables for saved plans"""
    async with engine.begin() as conn:
        # Create all tables defined in models
        await conn.run_sync(Base.metadata.create_all)
        print("✓ Successfully created saved_plans tables")
        print("✓ Tables: saved_plans, saved_production_orders, saved_purchase_orders")

if __name__ == "__main__":
    print("Running saved_plans migration...")
    asyncio.run(run_migration())
    print("Migration complete!")
