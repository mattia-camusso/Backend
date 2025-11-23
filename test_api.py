"""Test direct API call to create user"""
import httpx
import asyncio

async def test_api():
    url = "http://localhost:8001/users/"
    data = {
        "email": "apitest@example.com",
        "password": "simple"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, json=data)
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_api())
