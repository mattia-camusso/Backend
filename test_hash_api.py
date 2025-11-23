"""Simple FastAPI test for password hashing"""
from fastapi import FastAPI
import sys
sys.path.append('..')
from shared.auth_utils import get_password_hash

app = FastAPI()

@app.post("/test-hash")
async def test_hash(password: str):
    try:
        hashed = get_password_hash(password)
        return {"success": True, "hash": hashed[:50]}
    except Exception as e:
        return {"success": False, "error": str(e), "type": type(e).__name__}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9000)
