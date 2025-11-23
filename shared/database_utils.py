"""Shared database utilities for microservices"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from pydantic_settings import BaseSettings
from typing import AsyncGenerator



class DatabaseSettings(BaseSettings):
    """Common database settings"""
    DATABASE_URL: str = "postgresql+asyncpg://postgres:admin@localhost/fastapi_db"
    
    model_config = {"extra": "ignore", "env_file": ".env"}


def create_database_engine(database_url: str = None, echo: bool = True):
    """
    Create async database engine
    
    Args:
        database_url: Database connection URL
        echo: Whether to echo SQL statements
        
    Returns:
        SQLAlchemy async engine
    """
    if database_url is None:
        settings = DatabaseSettings()
        database_url = settings.DATABASE_URL
        
    return create_async_engine(database_url, echo=echo)


def create_session_maker(engine) -> sessionmaker:
    """
    Create async session maker
    
    Args:
        engine: SQLAlchemy engine
        
    Returns:
        Session maker configured for async
    """
    return sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        class_=AsyncSession
    )


async def get_db_session(session_maker) -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting database sessions
    
    Args:
        session_maker: SQLAlchemy session maker
        
    Yields:
        Database session
    """
    async with session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


# Common base for all models
Base = declarative_base()
