"""Create bill_of_materials table"""
import asyncio
from sqlalchemy import text
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine

async def create_bom_table():
    engine = create_database_engine(echo=False)
    
    async with engine.begin() as conn:
        # Create bill_of_materials table
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS bill_of_materials (
                id SERIAL PRIMARY KEY,
                parent_product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                component_product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                quantity DOUBLE PRECISION NOT NULL,
                UNIQUE(parent_product_id, component_product_id)
            )
        """))
        
        # Create indexes
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_bom_parent ON bill_of_materials(parent_product_id)
        """))
        
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_bom_component ON bill_of_materials(component_product_id)
        """))
        
        print("✅ bill_of_materials table created successfully")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(create_bom_table())
