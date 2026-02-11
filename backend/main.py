"""
AI Code Analyzer - Main Application Entry Point
"""
import os
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

# Load environment variables from .env file
from dotenv import load_dotenv

# Get the backend directory path
backend_dir = Path(__file__).parent
env_file = backend_dir / ".env"

# Load .env file if it exists
if env_file.exists():
    load_dotenv(env_file)
    logging.info(f"Loaded environment variables from {env_file}")
else:
    logging.warning(f".env file not found at {env_file}")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting AI Code Analyzer API...")
    
    # Initialize database
    from src.storage.bootstrap import ensure_database_initialized
    
    logger.info("Initializing database...")
    db_initialized = await ensure_database_initialized()
    if not db_initialized:
        logger.error("Failed to initialize database. Application may not function correctly.")
    
    # Initialize and start training worker
    from src.core.training_service import get_training_service
    from src.core.training_worker import get_training_worker
    
    training_service = get_training_service()
    await training_service.initialize()
    
    training_worker = get_training_worker(training_service)
    await training_worker.start()
    
    logger.info("Training worker started")
    
    # Initialize and start scheduler service
    from src.core.dataset_service import DatasetService
    from src.core.scheduler_service import SchedulerService
    from src.api.routes import schedules
    
    logger.info("Initializing scheduler service...")
    dataset_service = DatasetService()
    scheduler_service = SchedulerService(dataset_service)
    
    # Set scheduler service for API routes
    schedules.set_scheduler_service(scheduler_service)
    
    # Start scheduler
    scheduler_service.start()
    logger.info("Scheduler service started")
    
    logger.info("✓ AI Code Analyzer API started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down AI Code Analyzer API...")
    
    # Stop scheduler service
    scheduler_service.shutdown(wait=True)
    logger.info("Scheduler service stopped")
    
    # Stop training worker
    await training_worker.stop()
    logger.info("Training worker stopped")
    
    # Close database connections
    from src.storage.database import db_manager
    await db_manager.close()
    logger.info("Database connections closed")


app = FastAPI(
    title="AI Code Analyzer",
    description="Intelligent code analysis tool using custom AI/ML models",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip compression middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Include routers
from src.api.routes import projects, analysis, websocket, reports, settings, models, statistics, training, datasets, schedules

app.include_router(projects.router)
app.include_router(analysis.router)
app.include_router(websocket.router)
app.include_router(reports.router)
app.include_router(settings.router)
app.include_router(models.router)
app.include_router(statistics.router)
app.include_router(training.router)
app.include_router(datasets.router)
app.include_router(schedules.router)


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint"""
    return {"message": "AI Code Analyzer API", "version": "0.1.0"}


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint"""
    return {"status": "healthy", "version": "0.1.0"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
