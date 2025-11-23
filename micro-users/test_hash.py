#!/usr/bin/env python3
import sys
sys.path.append('..')

from shared.auth_utils import get_password_hash, verify_password

# Test password hashing
test_password = "simple"
print(f"Testing password: {test_password}")
print(f"Password length: {len(test_password)} bytes")

try:
    hashed = get_password_hash(test_password)
    print(f"Hashed successfully: {hashed[:50]}...")
    
    # Test verification
    is_valid = verify_password(test_password, hashed)
    print(f"Verification result: {is_valid}")
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
