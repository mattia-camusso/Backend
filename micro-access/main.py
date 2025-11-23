"""Main application for micro-access service (API Gateway + Auth)"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import asyncio
import sys
sys.path.append('..')

from routers import auth
from redis_handler import AccessRedisHandler
from shared.redis_utils import RedisClient, serialize_request
from config import settings

redis_client = RedisClient(redis_url=settings.REDIS_URL)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[micro-access] Starting up...")
    await redis_client.connect()
    redis_handler = AccessRedisHandler(redis_client, app)
    listener_task = asyncio.create_task(redis_handler.start_listening())
    print("[micro-access] Service ready on port 8000 (API Gateway + Auth)")
    print(f"[micro-access] Route mappings: {settings.ROUTE_MAP}")
    yield
    print("[micro-access] Shutting down...")
    listener_task.cancel()
    await redis_client.disconnect()

app = FastAPI(
    title="Micro-Access Service (API Gateway + Auth)",
    description="Authentication & API Gateway",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include auth router for /token endpoint (handled directly)
app.include_router(auth.router)


def get_service_for_path(path: str) -> str:
    """
    Determine which service to route to based on path
    
    Args:
        path: Request path
        
    Returns:
        Service channel name or None
    """
    for prefix, service in settings.ROUTE_MAP.items():
        if path.startswith(prefix):
            return service
    return None


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "micro-access (gateway + auth)",
        "services": list(settings.SERVICES.keys())
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "micro-access (API Gateway + Auth)",
        "version": "1.0.0",
        "services": settings.SERVICES,
        "endpoints": {
            "/health": "Health check",
            "/token": "Authentication (handled directly)",
            "/users": "User management (micro-users)",
            "/products": "Product management (micro-products)",
            "/machines": "Machine management (micro-machines)",
            "/demand": "Demand management (micro-demand)"
        }
    }


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def gateway_route(request: Request, path: str):
    """
    Gateway route handler - forwards requests to appropriate microservices via Redis
    Excludes /token and /health which are handled directly by this service
    
    Args:
        request: FastAPI request object
        path: Request path
        
    Returns:
        Response from microservice
    """
    # Skip routing for paths handled directly by this service
    if path in ["token", "health", ""]:
        return await health_check() if path == "health" else None 
        # Actually, since this is catch-all, if we are here it means no other route matched?
        # No, if defined last, it only matches if others didn't.
        # So we don't need the check if path in ["token", "health", ""] anymore if we move it to the end.
    
    # Reconstruct full path with query parameters
    full_path = f"/{path}"
    if request.url.query:
        full_path = f"{full_path}?{request.url.query}"
    
    # Determine target service
    service_channel = get_service_for_path(f"/{path}")
    
    if not service_channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No service found for path: /{path}"
        )
    
    # Get request body if present
    body = None
    if request.method in ["POST", "PUT", "PATCH"]:
        try:
            body = await request.json()
        except:
            body = None
    
    # Prepare request data for Redis
    request_data = serialize_request(
        method=request.method,
        path=full_path,
        headers=dict(request.headers),
        body=body
    )
    
    print(f"[micro-access] Routing {request.method} {full_path} -> {service_channel}")
    
    # Forward request to service via Redis
    try:
        response = await redis_client.publish_request(
            channel=service_channel,
            request_data=request_data,
            timeout=30
        )
        
        if response is None:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail=f"Service {service_channel} did not respond"
            )
        
        # Return response from service
        return JSONResponse(
            content=response.get("body"),
            status_code=response.get("status_code", 200),
            headers=response.get("headers", {})
        )
        
    except Exception as e:
        print(f"[micro-access] Error forwarding request: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error communicating with service: {str(e)}"
        )
