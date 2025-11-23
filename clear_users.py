import asyncio
from sqlalchemy import text
from shared.database_utils import create_database_engine

async def clear():
    engine = create_database_engine(echo=False)
    async with engine.begin() as conn:
        await conn.execute(text('DELETE FROM users'))
        print('Users cleared')
    await engine.dispose()

asyncio.run(clear())
