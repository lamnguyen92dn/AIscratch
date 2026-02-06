"""Database initialization and management utilities."""

import asyncio
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(backend_dir))

from src.storage.database import DatabaseManager, Base, db_manager


async def init_database():
    """Initialize database with tables."""
    print("Initializing database...")
    
    try:
        # Initialize the database manager
        db_manager.initialize()
        
        # Create all tables
        print("Creating tables...")
        db_manager.create_tables()
        
        print("✓ Database initialized successfully!")
        print(f"  Database URL: {db_manager.database_url}")
        print(f"  Tables created: {', '.join(Base.metadata.tables.keys())}")
        
    except Exception as e:
        print(f"✗ Error initializing database: {e}")
        raise
    finally:
        await db_manager.close()


async def drop_database():
    """Drop all database tables."""
    print("WARNING: This will drop all tables and data!")
    response = input("Are you sure? (yes/no): ")
    
    if response.lower() != "yes":
        print("Aborted.")
        return
    
    try:
        # Initialize the database manager
        db_manager.initialize()
        
        # Drop all tables
        print("Dropping tables...")
        db_manager.drop_tables()
        
        print("✓ All tables dropped successfully!")
        
    except Exception as e:
        print(f"✗ Error dropping tables: {e}")
        raise
    finally:
        await db_manager.close()


async def check_database():
    """Check database connection and tables."""
    print("Checking database connection...")
    
    try:
        # Initialize the database manager
        db_manager.initialize()
        
        # Try to connect
        async with db_manager.get_session() as session:
            # Execute a simple query
            result = await session.execute("SELECT 1")
            result.fetchone()
        
        print("✓ Database connection successful!")
        print(f"  Database URL: {db_manager.database_url}")
        print(f"  Tables: {', '.join(Base.metadata.tables.keys())}")
        
    except Exception as e:
        print(f"✗ Error connecting to database: {e}")
        raise
    finally:
        await db_manager.close()


def main():
    """Main entry point for database management."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Database management utilities")
    parser.add_argument(
        "command",
        choices=["init", "drop", "check"],
        help="Command to execute"
    )
    
    args = parser.parse_args()
    
    if args.command == "init":
        asyncio.run(init_database())
    elif args.command == "drop":
        asyncio.run(drop_database())
    elif args.command == "check":
        asyncio.run(check_database())


if __name__ == "__main__":
    main()
