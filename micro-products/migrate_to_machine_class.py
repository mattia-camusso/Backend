"""
Migration script to change machine_id to machine_class in bill_of_operations table
Run this script to update the database schema
"""

import asyncio
import sys
sys.path.append('..')
from database import engine
from shared.database_utils import Base
from sqlalchemy import text

async def run_migration():
    """Change machine_id column to machine_class in bill_of_operations table"""
    async with engine.begin() as conn:
        # Check if machine_class column already exists
        result = await conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='bill_of_operations' 
            AND column_name='machine_class';
        """))
        
        column_exists = result.first() is not None
        
        if not column_exists:
            print("Migrating from machine_id to machine_class...")
            
            # First, add the machine_class column as nullable
            await conn.execute(text("""
                ALTER TABLE bill_of_operations 
                ADD COLUMN machine_class VARCHAR;
            """))
            
            # Fetch machines to map IDs to classes
            await conn.execute(text("""
                UPDATE bill_of_operations AS bop
                SET machine_class = m.machine_class
                FROM machines AS m
                WHERE bop.machine_id = m.id;
            """))
            
            # Make machine_class NOT NULL
            await conn.execute(text("""
                ALTER TABLE bill_of_operations 
                ALTER COLUMN machine_class SET NOT NULL;
            """))
            
            # Drop the old machine_id column
            await conn.execute(text("""
                ALTER TABLE bill_of_operations 
                DROP COLUMN machine_id;
            """))
            
            print("✓ Successfully migrated to machine_class")
            print("✓ Old machine_id column removed")
        else:
            print("Column machine_class already exists, skipping migration")

if __name__ == "__main__":
    print("Running BOP machine_class migration...")
    asyncio.run(run_migration())
    print("Migration complete!")
