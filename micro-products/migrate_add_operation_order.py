"""
Migration script to add operation_order column to bill_of_operations table
Run this script once to update existing database with the new column
"""

import asyncio
import sys
sys.path.append('..')
from database import engine
from shared.database_utils import Base
from sqlalchemy import text

async def run_migration():
    """Add operation_order column to existing bill_of_operations table"""
    async with engine.begin() as conn:
        # Check if column exists
        result = await conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='bill_of_operations' 
            AND column_name='operation_order';
        """))
        
        column_exists = result.first() is not None
        
        if not column_exists:
            print("Adding operation_order column to bill_of_operations table...")
            
            # Add the column with default value 0
            await conn.execute(text("""
                ALTER TABLE bill_of_operations 
                ADD COLUMN operation_order INTEGER NOT NULL DEFAULT 0;
            """))
            
            # Update existing rows to have sequential order based on their ID
            # This ensures existing BOPs get ordered by creation order
            await conn.execute(text("""
                WITH ranked_bops AS (
                    SELECT id, 
                           ROW_NUMBER() OVER (PARTITION BY product_id ORDER BY id) as row_num
                    FROM bill_of_operations
                )
                UPDATE bill_of_operations 
                SET operation_order = ranked_bops.row_num
                FROM ranked_bops
                WHERE bill_of_operations.id = ranked_bops.id;
            """))
            
            print("✓ operation_order column added successfully")
            print("✓ Existing BOP entries assigned sequential order numbers")
        else:
            print("Column operation_order already exists, skipping migration")

if __name__ == "__main__":
    print("Running BOP migration...")
    asyncio.run(run_migration())
    print("Migration complete!")
