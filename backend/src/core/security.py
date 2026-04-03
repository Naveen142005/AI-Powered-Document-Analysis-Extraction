import logging
from fastapi import Header, HTTPException
from src.core.config import settings

logger = logging.getLogger(__name__)

def verify_api_key(x_api_key: str = Header(None, description="Secret API Key")):
    """
    FastAPI Dependency to enforce strict header-based authentication.
    Returns 401 Unauthorized if the header is missing or incorrect.
    """
    
    # We compare against the validated Pydantic settings from config.py
    if not x_api_key or x_api_key != settings.api_key:
        logger.warning(f"Unauthorized access attempt with key: {x_api_key}")
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Missing or invalid API Key"
        )
    return x_api_key