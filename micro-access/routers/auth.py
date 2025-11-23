"""Authentication router for micro-access service"""
from datetime import timedelta
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
import sys
sys.path.append('..')

from schemas import Token
from shared.auth_utils import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from shared.redis_utils import RedisClient, serialize_request

router = APIRouter(tags=["authentication"])

# Redis client for communicating with micro-users
redis_client = RedisClient()


async def verify_user_credentials(email: str, password: str) -> dict:
    """Verify credentials via micro-users service"""
    await redis_client.connect()
    
    request_data = serialize_request(
        method="POST",
        path="/users/verify",
        body={"email": email, "password": password}
    )
    
    response = await redis_client.publish_request(
        channel="micro-users",
        request_data=request_data
    )
    
    await redis_client.disconnect()
    
    if response and response.get("status_code") == 200:
        return response.get("body")
    return None


@router.post("/token", response_model=Token)
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
):
    """Login endpoint - authenticates user and returns JWT token"""
    # Verify credentials via micro-users service
    user = await verify_user_credentials(form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.get("email")},
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}
