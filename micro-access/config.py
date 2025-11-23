"""Configuration for micro-access service"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Access service configuration"""
    REDIS_URL: str = "redis://localhost:6379"
    
    # Service channel mappings for forwarding
    SERVICES: dict = {
        "users": "micro-users",
        "products": "micro-products",
        "machines": "micro-machines",
        "demand": "micro-demand"
    }
    
    # Route mappings: path prefix -> service channel
    # Single source of truth for routing
    ROUTE_MAP: dict = {
        "/bom": "micro-products",
        "/bop": "micro-products",
        "/products": "micro-products",
        "/machines": "micro-machines",
        "/demand": "micro-demand",
        "/users": "micro-users",
        "/planner": "micro-planner",
    }
    
    class Config:
        env_file = ".env"


settings = Settings()
