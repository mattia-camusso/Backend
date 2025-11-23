"""Shared Redis utilities for microservice communication"""
import json
import uuid
import asyncio
from typing import Any, Dict, Optional
import redis.asyncio as redis


class RedisClient:
    """Async Redis client for pub/sub communication between microservices"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self.client: Optional[redis.Redis] = None
        self.pubsub: Optional[redis.client.PubSub] = None
        
    async def connect(self):
        """Establish connection to Redis"""
        self.client = await redis.from_url(
            self.redis_url,
            encoding="utf-8",
            decode_responses=True
        )
        
    async def disconnect(self):
        """Close Redis connection"""
        if self.client:
            await self.client.close()
            
    async def publish_request(
        self,
        channel: str,
        request_data: Dict[str, Any],
        timeout: int = 30
    ) -> Optional[Dict[str, Any]]:
        """
        Publish a request to a service channel and wait for response
        
        Args:
            channel: Target service channel name
            request_data: Request payload
            timeout: Timeout in seconds for response
            
        Returns:
            Response data or None if timeout
        """
        request_id = str(uuid.uuid4())
        response_channel = f"response:{request_id}"
        
        # Add request ID to payload
        message = {
            "request_id": request_id,
            "response_channel": response_channel,
            **request_data
        }
        
        # Subscribe to response channel before publishing request
        pubsub = self.client.pubsub()
        await pubsub.subscribe(response_channel)
        
        try:
            # Publish request
            await self.client.publish(channel, json.dumps(message))
            
            # Wait for response with timeout
            async def get_response():
                async for msg in pubsub.listen():
                    if msg["type"] == "message":
                        return json.loads(msg["data"])
            
            response = await asyncio.wait_for(get_response(), timeout=timeout)
            return response
            
        except asyncio.TimeoutError:
            return None
        finally:
            await pubsub.unsubscribe(response_channel)
            await pubsub.close()
            
    async def publish_response(
        self,
        response_channel: str,
        response_data: Dict[str, Any]
    ):
        """
        Publish response back to the requesting service
        
        Args:
            response_channel: Response channel from the request
            response_data: Response payload
        """
        await self.client.publish(response_channel, json.dumps(response_data))
        
    async def subscribe_to_channel(self, channel: str):
        """
        Subscribe to a service channel
        
        Args:
            channel: Channel name to subscribe to
            
        Returns:
            PubSub instance
        """
        pubsub = self.client.pubsub()
        await pubsub.subscribe(channel)
        return pubsub
        
    async def listen_for_requests(self, channel: str):
        """
        Generator that yields incoming requests from a channel
        
        Args:
            channel: Channel name to listen on
            
        Yields:
            Parsed request messages
        """
        pubsub = await self.subscribe_to_channel(channel)
        
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                        yield data
                    except json.JSONDecodeError:
                        continue
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()


def serialize_request(method: str, path: str, headers: dict = None, body: Any = None) -> Dict[str, Any]:
    """
    Serialize HTTP request for Redis transmission
    
    Args:
        method: HTTP method (GET, POST, etc.)
        path: Request path
        headers: Request headers
        body: Request body
        
    Returns:
        Serialized request dict
    """
    return {
        "method": method,
        "path": path,
        "headers": headers or {},
        "body": body
    }


def deserialize_response(response_data: Dict[str, Any]) -> tuple:
    """
    Deserialize response from Redis
    
    Args:
        response_data: Response data from Redis
        
    Returns:
        Tuple of (status_code, body, headers)
    """
    return (
        response_data.get("status_code", 200),
        response_data.get("body"),
        response_data.get("headers", {})
    )
