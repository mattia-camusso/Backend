"""Create bill_of_operations table"""
import asyncio
from sqlalchemy import text
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine

async def create_bop_table():
    engine = create_database_engine(echo=False)
    
    async with engine.begin() as conn:
        # Create bill_of_operations table
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS bill_of_operations (
                id SERIAL PRIMARY KEY,
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                machine_id INTEGER NOT NULL,
                operation_time DOUBLE PRECISION NOT NULL,
                UNIQUE(product_id, machine_id)
            )
        """))
        
        # Create indexes
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_bop_product ON bill_of_operations(product_id)
        """))
        
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_bop_machine ON bill_of_operations(machine_id)
        """))
        
        print("✅ bill_of_operations table created successfully")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(create_bop_table())
