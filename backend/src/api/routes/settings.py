"""Settings API endpoints."""

import logging
import json
from pathlib import Path
from typing import Dict, Any

from fastapi import APIRouter, HTTPException

from src.api.schemas import SettingsResponse, SettingsUpdate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])

# Default settings
DEFAULT_SETTINGS = {
    "general": {
        "default_language": "python",
        "auto_delete_projects": True,
        "theme": "light",
    },
    "analysis": {
        "confidence_threshold": 0.5,
        "max_analysis_time": 300,
        "enable_ai_detection": True,
        "enable_rule_based_detection": True,
    },
    "performance": {
        "use_gpu": True,
        "max_vram_gb": 8,
        "enable_caching": True,
        "batch_size": 32,
    },
    "privacy": {
        "offline_mode": False,
        "encrypt_data": True,
        "auto_cleanup": True,
        "retention_days": 30,
    },
}

# Settings file path
SETTINGS_FILE = Path("backend/.settings.json")


def _load_settings() -> Dict[str, Any]:
    """Load settings from file or return defaults."""
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load settings: {e}")
    
    return DEFAULT_SETTINGS.copy()


def _save_settings(settings: Dict[str, Any]) -> None:
    """Save settings to file."""
    try:
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(settings, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save settings: {e}")
        raise HTTPException(status_code=500, detail="Failed to save settings")


@router.get("", response_model=SettingsResponse)
async def get_settings() -> SettingsResponse:
    """
    Get current settings.
    
    Returns:
        Current settings configuration
    """
    settings = _load_settings()
    return SettingsResponse(**settings)


@router.put("", response_model=SettingsResponse)
async def update_settings(
    settings_update: SettingsUpdate,
) -> SettingsResponse:
    """
    Update settings.
    
    Args:
        settings_update: Settings to update
        
    Returns:
        Updated settings configuration
    """
    # Load current settings
    current_settings = _load_settings()
    
    # Update settings
    update_data = settings_update.model_dump(exclude_unset=True)
    
    for category, values in update_data.items():
        if values is not None:
            if category not in current_settings:
                current_settings[category] = {}
            current_settings[category].update(values)
    
    # Validate settings
    _validate_settings(current_settings)
    
    # Save settings
    _save_settings(current_settings)
    
    logger.info("Settings updated successfully")
    
    return SettingsResponse(**current_settings)


def _validate_settings(settings: Dict[str, Any]) -> None:
    """
    Validate settings values.
    
    Args:
        settings: Settings to validate
        
    Raises:
        HTTPException: If settings are invalid
    """
    # Validate analysis settings
    if "analysis" in settings:
        threshold = settings["analysis"].get("confidence_threshold")
        if threshold is not None and not (0 <= threshold <= 1):
            raise HTTPException(
                status_code=400,
                detail="confidence_threshold must be between 0 and 1"
            )
        
        max_time = settings["analysis"].get("max_analysis_time")
        if max_time is not None and max_time < 1:
            raise HTTPException(
                status_code=400,
                detail="max_analysis_time must be at least 1 second"
            )
    
    # Validate performance settings
    if "performance" in settings:
        max_vram = settings["performance"].get("max_vram_gb")
        if max_vram is not None and max_vram < 1:
            raise HTTPException(
                status_code=400,
                detail="max_vram_gb must be at least 1 GB"
            )
        
        batch_size = settings["performance"].get("batch_size")
        if batch_size is not None and batch_size < 1:
            raise HTTPException(
                status_code=400,
                detail="batch_size must be at least 1"
            )
    
    # Validate privacy settings
    if "privacy" in settings:
        retention = settings["privacy"].get("retention_days")
        if retention is not None and retention < 1:
            raise HTTPException(
                status_code=400,
                detail="retention_days must be at least 1 day"
            )
