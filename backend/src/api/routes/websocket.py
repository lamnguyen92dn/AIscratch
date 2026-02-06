"""WebSocket endpoints for real-time updates."""

import logging
import asyncio
import json
from typing import Dict, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.storage.database import AnalysisResult, get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])

# Connection manager for WebSocket connections
class ConnectionManager:
    """Manages WebSocket connections for analysis progress updates."""
    
    def __init__(self):
        """Initialize connection manager."""
        self.active_connections: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, analysis_id: str, websocket: WebSocket):
        """
        Connect a WebSocket client.
        
        Args:
            analysis_id: Analysis ID to subscribe to
            websocket: WebSocket connection
        """
        await websocket.accept()
        
        if analysis_id not in self.active_connections:
            self.active_connections[analysis_id] = set()
        
        self.active_connections[analysis_id].add(websocket)
        logger.info(f"WebSocket connected for analysis {analysis_id}")
    
    def disconnect(self, analysis_id: str, websocket: WebSocket):
        """
        Disconnect a WebSocket client.
        
        Args:
            analysis_id: Analysis ID
            websocket: WebSocket connection
        """
        if analysis_id in self.active_connections:
            self.active_connections[analysis_id].discard(websocket)
            
            # Clean up empty sets
            if not self.active_connections[analysis_id]:
                del self.active_connections[analysis_id]
        
        logger.info(f"WebSocket disconnected for analysis {analysis_id}")
    
    async def send_message(self, analysis_id: str, message: dict):
        """
        Send message to all connected clients for an analysis.
        
        Args:
            analysis_id: Analysis ID
            message: Message to send
        """
        if analysis_id not in self.active_connections:
            return
        
        # Send to all connected clients
        disconnected = set()
        for websocket in self.active_connections[analysis_id]:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.warning(f"Failed to send message: {e}")
                disconnected.add(websocket)
        
        # Remove disconnected clients
        for websocket in disconnected:
            self.disconnect(analysis_id, websocket)
    
    async def broadcast(self, message: dict):
        """
        Broadcast message to all connected clients.
        
        Args:
            message: Message to broadcast
        """
        for analysis_id in list(self.active_connections.keys()):
            await self.send_message(analysis_id, message)


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/analysis/{analysis_id}")
async def websocket_analysis_progress(
    websocket: WebSocket,
    analysis_id: str,
):
    """
    WebSocket endpoint for real-time analysis progress updates.
    
    Args:
        websocket: WebSocket connection
        analysis_id: Analysis ID to monitor
    """
    await manager.connect(analysis_id, websocket)
    
    try:
        # Send initial status
        from src.storage.database import db_manager
        
        async with db_manager.get_session() as session:
            query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
            result = await session.execute(query)
            analysis = result.scalar_one_or_none()
            
            if analysis:
                await websocket.send_json({
                    "type": "status",
                    "data": {
                        "analysis_id": analysis_id,
                        "status": analysis.status,
                        "started_at": analysis.started_at.isoformat() if analysis.started_at else None,
                    }
                })
        
        # Keep connection alive and send periodic updates
        while True:
            try:
                # Wait for messages from client (ping/pong)
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0
                )
                
                # Handle ping
                if data == "ping":
                    await websocket.send_json({"type": "pong"})
                
            except asyncio.TimeoutError:
                # Send periodic status update
                async with db_manager.get_session() as session:
                    query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
                    result = await session.execute(query)
                    analysis = result.scalar_one_or_none()
                    
                    if analysis:
                        # Get progress from analysis module
                        from src.api.routes.analysis import analysis_progress
                        progress_data = analysis_progress.get(analysis_id, {})
                        
                        await websocket.send_json({
                            "type": "progress",
                            "data": {
                                "analysis_id": analysis_id,
                                "status": analysis.status,
                                "progress": progress_data.get("progress", 0),
                                "stage": progress_data.get("stage"),
                                "current_file": progress_data.get("current_file"),
                            }
                        })
                        
                        # If analysis is complete, close connection
                        if analysis.status in ["completed", "failed", "cancelled"]:
                            await websocket.send_json({
                                "type": "complete",
                                "data": {
                                    "analysis_id": analysis_id,
                                    "status": analysis.status,
                                }
                            })
                            break
            
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket error: {e}", exc_info=True)
                break
    
    finally:
        manager.disconnect(analysis_id, websocket)


async def send_progress_update(analysis_id: str, progress: int, stage: str, current_file: str = None):
    """
    Send progress update to all connected clients.
    
    Args:
        analysis_id: Analysis ID
        progress: Progress percentage (0-100)
        stage: Current stage name
        current_file: Current file being processed
    """
    await manager.send_message(analysis_id, {
        "type": "progress",
        "data": {
            "analysis_id": analysis_id,
            "progress": progress,
            "stage": stage,
            "current_file": current_file,
        }
    })


@router.websocket("/ws/training/{job_id}")
async def websocket_training_progress(
    websocket: WebSocket,
    job_id: str,
):
    """
    WebSocket endpoint for real-time training progress updates.
    
    Args:
        websocket: WebSocket connection
        job_id: Training job ID to monitor
        
    Messages sent to client:
    
    Progress Update:
    {
        "type": "progress",
        "data": {
            "epoch": 23,
            "total_epochs": 50,
            "progress": 46,
            "train_loss": 0.234,
            "train_accuracy": 0.892,
            "val_loss": 0.267,
            "val_accuracy": 0.876,
            "learning_rate": 0.00008,
            "time_elapsed": 3600,
            "time_remaining": 4200
        }
    }
    
    Epoch Complete:
    {
        "type": "epoch_complete",
        "data": {
            "epoch": 23,
            "metrics": {...},
            "checkpoint_saved": true
        }
    }
    
    Training Complete:
    {
        "type": "training_complete",
        "data": {
            "final_metrics": {...},
            "model_path": "checkpoints/final_model.pt",
            "duration": 7200
        }
    }
    
    Error:
    {
        "type": "error",
        "data": {
            "message": "Training failed: Out of memory",
            "error_type": "MemoryError"
        }
    }
    """
    await websocket.accept()
    
    try:
        # Get training service
        from src.core.training_service import get_training_service
        training_service = get_training_service()
        
        # Stream progress updates
        async for update in training_service.stream_progress(job_id):
            try:
                await websocket.send_json(update)
                
                # If training is complete, cancelled, or failed, close connection
                if update.get("type") in ["training_complete", "training_cancelled", "error"]:
                    break
            
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for training job {job_id}")
                break
            except Exception as e:
                logger.error(f"Error sending training update: {e}", exc_info=True)
                break
    
    except ValueError as e:
        # Job not found
        await websocket.send_json({
            "type": "error",
            "data": {
                "message": str(e),
                "error_type": "ValueError"
            }
        })
        await websocket.close()
    
    except Exception as e:
        logger.error(f"Training WebSocket error: {e}", exc_info=True)
        await websocket.send_json({
            "type": "error",
            "data": {
                "message": f"Internal server error: {str(e)}",
                "error_type": type(e).__name__
            }
        })
        await websocket.close()

