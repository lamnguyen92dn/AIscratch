#!/usr/bin/env python3
"""Test script to verify .env file loading"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Get the backend directory path
backend_dir = Path(__file__).parent
env_file = backend_dir / ".env"

print(f"Backend directory: {backend_dir}")
print(f".env file path: {env_file}")
print(f".env file exists: {env_file.exists()}")
print()

# Load .env file
if env_file.exists():
    load_dotenv(env_file)
    print("✓ Loaded .env file")
else:
    print("✗ .env file not found")

print()
print("Environment variables:")
print(f"DATABASE_URL: {os.getenv('DATABASE_URL', 'NOT SET')[:50]}...")
print(f"REDIS_URL: {os.getenv('REDIS_URL', 'NOT SET')}")
print(f"SECRET_KEY: {os.getenv('SECRET_KEY', 'NOT SET')[:20]}...")
print(f"ENCRYPTION_KEY: {os.getenv('ENCRYPTION_KEY', 'NOT SET')[:20]}...")
print(f"DEBUG: {os.getenv('DEBUG', 'NOT SET')}")
print()

if os.getenv('ENCRYPTION_KEY'):
    print("✓ ENCRYPTION_KEY is loaded successfully!")
else:
    print("✗ ENCRYPTION_KEY is NOT loaded!")
