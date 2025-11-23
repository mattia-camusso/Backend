"""Redis handler for micro-machines service"""
import asyncio
import sys
sys.path.append('..')
from shared.redis_utils import RedisClient

class MachinesRedisHandler:
    def __init__(self, redis_client: RedisClient, app):
        self.redis_client = redis_client
        self.app = app
        self.channel = "micro-machines"
        
    async def start_listening(self):
        print(f"[micro-machines] Starting Redis listener on channel: {self.channel}")
        async for request in self.redis_client.listen_for_requests(self.channel):
            asyncio.create_task(self.handle_request(request))
            
    async def handle_request(self, request: dict):
        try:
            method, path, body = request.get("method"), request.get("path"), request.get("body")
            response_channel = request.get("response_channel")
            print(f"[micro-machines] Received request: {method} {path}")
            response_data = await self.route_request(method, path, body)
            if response_channel:
                await self.redis_client.publish_response(response_channel, response_data)
        except Exception as e:
            print(f"[micro-machines] Error handling request: {e}")
            if response_channel:
                await self.redis_client.publish_response(response_channel, {
                    "status_code": 500, "body": {"detail": str(e)}, "headers": {}
                })
                
    async def route_request(self, method: str, path: str, body: dict = None) -> dict:
        from httpx import AsyncClient
        async with AsyncClient(app=self.app, base_url="http://test") as client:
            response = await client.request(method=method, url=path, json=body)
            return {"status_code": response.status_code, "body": response.json() if response.text else None, "headers": dict(response.headers)}
