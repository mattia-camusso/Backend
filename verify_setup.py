import asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text
from database import engine, Base
from main import app

# We need to create tables for the test
# Ideally we would use a separate test DB, but for this quick verification we'll use the configured one.
# WARNING: This might affect data in the local DB.

async def verify_api_flow():
    print("Verifying API flow...")
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Signup
        email = "testuser_async@example.com"
        password = "testpassword"
        
        print(f"Registering user {email}...")
        response = await client.post("/users/", json={"email": email, "password": password})
        if response.status_code == 200:
            print("Registration successful!")
        elif response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding...")
        else:
            print(f"Registration failed: {response.text}")
            return False

        # 2. Login
        print("Logging in...")
        response = await client.post("/token", data={"username": email, "password": password})
        if response.status_code == 200:
            token = response.json()["access_token"]
            print("Login successful! Token received.")
        else:
            print(f"Login failed: {response.text}")
            return False

        # 3. Protected Route
        print("Accessing protected route /users/me...")
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.get("/users/me", headers=headers)
        if response.status_code == 200:
            user_data = response.json()
            print(f"Protected route accessed! User: {user_data['email']}")
            return True
        else:
            print(f"Protected route failed: {response.text}")
            return False

async def main():
    # Ensure tables exist
    # We do this inside the same loop
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    await verify_api_flow()

if __name__ == "__main__":
    asyncio.run(main())
