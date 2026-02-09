"""Test script to check model fields."""
import asyncio
from src.storage.database import db_manager, ModelVersion
from sqlalchemy import select

async def test():
    db_manager.initialize()
    async with db_manager.get_session() as session:
        result = await session.execute(
            select(ModelVersion).where(ModelVersion.version == '1.0.0')
        )
        model = result.scalar_one()
        print(f"Model ID: {model.id}")
        print(f"Version: {model.version}")
        print(f"Accuracy: {model.accuracy}")
        print(f"FPR: {model.false_positive_rate}")
        print(f"VRAM: {model.vram_usage_gb}")
        print(f"Inference Time: {model.inference_time_ms}")

if __name__ == "__main__":
    asyncio.run(test())
