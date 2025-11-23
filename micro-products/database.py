"""Database configuration for micro-products service"""
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine, create_session_maker, get_db_session


# Create engine and session maker
engine = create_database_engine()
SessionLocal = create_session_maker(engine)


async def get_db():
    """Dependency for getting database sessions"""
    async for session in get_db_session(SessionLocal):
        yield session
