"""Database configuration for micro-machines service"""
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine, create_session_maker, get_db_session

engine = create_database_engine()
SessionLocal = create_session_maker(engine)

async def get_db():
    async for session in get_db_session(SessionLocal):
        yield session
