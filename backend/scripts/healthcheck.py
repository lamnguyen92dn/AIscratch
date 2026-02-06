#!/usr/bin/env python3
"""
Health check script for backend container.
Used by Docker HEALTHCHECK instruction.
"""

import sys
import requests
from requests.exceptions import RequestException


def check_health() -> bool:
    """
    Check if the backend service is healthy.
    
    Returns:
        bool: True if healthy, False otherwise
    """
    try:
        response = requests.get(
            "http://localhost:8000/health",
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Check if all required services are connected
            if data.get("status") == "healthy":
                return True
            
            print(f"Service unhealthy: {data}", file=sys.stderr)
            return False
        
        print(f"Unexpected status code: {response.status_code}", file=sys.stderr)
        return False
        
    except RequestException as e:
        print(f"Health check failed: {e}", file=sys.stderr)
        return False


if __name__ == "__main__":
    if check_health():
        sys.exit(0)
    else:
        sys.exit(1)
