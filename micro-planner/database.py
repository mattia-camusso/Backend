"""Database configuration for micro-planner service"""
import sys
sys.path.append('..')
from shared.database_utils import create_database_engine, create_session_maker, get_db_session

# Create database engine and session maker
engine = create_database_engine()
SessionLocal = create_session_maker(engine)

# Dependency for route handlers
async def get_db():
    """Get database session dependency"""
    async for session in get_db_session(SessionLocal):
        yield session
