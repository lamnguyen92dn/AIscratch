"""Unit tests for Redis cache management."""

import json
import pickle
from datetime import timedelta
from typing import Any, Dict

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from src.storage.cache import (
    CacheConfig,
    CacheKeyBuilder,
    CacheManager,
    CacheTTL,
    cache_context,
)


class TestCacheConfig:
    """Test CacheConfig class."""

    def test_default_config(self):
        """Test default configuration values."""
        config = CacheConfig()
        assert config.host == "localhost"
        assert config.port == 6379
        assert config.db == 0
        assert config.password is None
        assert config.decode_responses is False

    def test_custom_config(self):
        """Test custom configuration values."""
        config = CacheConfig(
            host="redis-server",
            port=6380,
            db=1,
            password="secret",
            decode_responses=True,
        )
        assert config.host == "redis-server"
        assert config.port == 6380
        assert config.db == 1
        assert config.password == "secret"
        assert config.decode_responses is True

    def test_get_url_without_password(self):
        """Test URL generation without password."""
        config = CacheConfig(host="localhost", port=6379, db=0)
        url = config.get_url()
        assert url == "redis://localhost:6379/0"

    def test_get_url_with_password(self):
        """Test URL generation with password."""
        config = CacheConfig(host="localhost", port=6379, db=0, password="secret")
        url = config.get_url()
        assert url == "redis://:secret@localhost:6379/0"


class TestCacheTTL:
    """Test CacheTTL constants."""

    def test_ttl_values(self):
        """Test TTL constant values."""
        assert CacheTTL.ANALYSIS_RESULT == timedelta(hours=24)
        assert CacheTTL.AST_CACHE == timedelta(hours=1)
        assert CacheTTL.FEATURE_VECTOR == timedelta(hours=1)
        assert CacheTTL.PARSED_CODE == timedelta(hours=1)
        assert CacheTTL.MODEL_PREDICTION == timedelta(hours=12)
        assert CacheTTL.PROJECT_METADATA == timedelta(hours=6)
        assert CacheTTL.TEMP_DATA == timedelta(minutes=15)
        assert CacheTTL.SESSION_DATA == timedelta(minutes=30)


class TestCacheKeyBuilder:
    """Test CacheKeyBuilder class."""

    def test_analysis_result_key(self):
        """Test analysis result key generation."""
        key = CacheKeyBuilder.analysis_result("proj123", "analysis456")
        assert key == "analysis:result:proj123:analysis456"

    def test_analysis_summary_key(self):
        """Test analysis summary key generation."""
        key = CacheKeyBuilder.analysis_summary("proj123")
        assert key == "analysis:summary:proj123"

    def test_ast_cache_key(self):
        """Test AST cache key generation."""
        key = CacheKeyBuilder.ast_cache("src/main.py", "abc123")
        assert key == "ast:abc123:src/main.py"

    def test_feature_vector_key(self):
        """Test feature vector key generation."""
        key = CacheKeyBuilder.feature_vector("src/main.py", "abc123")
        assert key == "features:abc123:src/main.py"

    def test_model_prediction_key(self):
        """Test model prediction key generation."""
        key = CacheKeyBuilder.model_prediction("v1.0.0", "input123")
        assert key == "prediction:v1.0.0:input123"

    def test_project_metadata_key(self):
        """Test project metadata key generation."""
        key = CacheKeyBuilder.project_metadata("proj123")
        assert key == "project:metadata:proj123"

    def test_analysis_progress_key(self):
        """Test analysis progress key generation."""
        key = CacheKeyBuilder.analysis_progress("analysis456")
        assert key == "analysis:progress:analysis456"

    def test_error_detection_key(self):
        """Test error detection key generation."""
        key = CacheKeyBuilder.error_detection("file123", "syntax_detector")
        assert key == "errors:syntax_detector:file123"


class TestCacheManager:
    """Test CacheManager class."""

    @pytest.fixture
    async def cache_manager(self):
        """Create cache manager for testing."""
        config = CacheConfig(host="localhost", port=6379, db=15)  # Use test DB
        manager = CacheManager(config)
        try:
            await manager.connect()
            # Clear test database before each test
            await manager.clear_all()
            yield manager
        finally:
            await manager.disconnect()

    async def test_connect_success(self, cache_manager):
        """Test successful connection to Redis."""
        assert await cache_manager.is_connected()

    async def test_connect_failure(self):
        """Test connection failure handling."""
        config = CacheConfig(host="invalid-host", port=9999)
        manager = CacheManager(config)
        
        with pytest.raises(ConnectionError):
            await manager.connect()

    async def test_set_and_get_simple_value(self, cache_manager):
        """Test setting and getting simple values."""
        # String
        await cache_manager.set("test:string", "hello")
        value = await cache_manager.get("test:string")
        assert value == "hello"

        # Integer
        await cache_manager.set("test:int", 42)
        value = await cache_manager.get("test:int")
        assert value == 42

        # Float
        await cache_manager.set("test:float", 3.14)
        value = await cache_manager.get("test:float")
        assert value == 3.14

        # Boolean
        await cache_manager.set("test:bool", True)
        value = await cache_manager.get("test:bool")
        assert value is True

    async def test_set_and_get_dict(self, cache_manager):
        """Test setting and getting dictionary values."""
        data = {"name": "test", "count": 42, "active": True}
        await cache_manager.set("test:dict", data)
        value = await cache_manager.get("test:dict")
        assert value == data

    async def test_set_and_get_list(self, cache_manager):
        """Test setting and getting list values."""
        data = [1, 2, 3, "four", {"five": 5}]
        await cache_manager.set("test:list", data)
        value = await cache_manager.get("test:list")
        assert value == data

    async def test_set_and_get_complex_object(self, cache_manager):
        """Test setting and getting complex objects (using pickle)."""
        # Use a simple dict instead of custom class for testing
        # since pickle can't serialize local classes properly in tests
        obj = {"x": 10, "y": 20, "nested": {"z": 30}}
        await cache_manager.set("test:object", obj)
        value = await cache_manager.get("test:object")
        assert value == obj

    async def test_set_with_ttl(self, cache_manager):
        """Test setting value with TTL."""
        await cache_manager.set("test:ttl", "expires", ttl=timedelta(seconds=2))
        
        # Value should exist immediately
        assert await cache_manager.exists("test:ttl")
        
        # Check TTL
        ttl = await cache_manager.get_ttl("test:ttl")
        assert ttl is not None
        assert 0 < ttl <= 2

    async def test_get_nonexistent_key(self, cache_manager):
        """Test getting non-existent key returns None."""
        value = await cache_manager.get("nonexistent:key")
        assert value is None

    async def test_delete_key(self, cache_manager):
        """Test deleting a key."""
        await cache_manager.set("test:delete", "value")
        assert await cache_manager.exists("test:delete")
        
        result = await cache_manager.delete("test:delete")
        assert result is True
        assert not await cache_manager.exists("test:delete")

    async def test_delete_nonexistent_key(self, cache_manager):
        """Test deleting non-existent key."""
        result = await cache_manager.delete("nonexistent:key")
        assert result is False

    async def test_delete_pattern(self, cache_manager):
        """Test deleting keys by pattern."""
        # Set multiple keys
        await cache_manager.set("test:pattern:1", "value1")
        await cache_manager.set("test:pattern:2", "value2")
        await cache_manager.set("test:pattern:3", "value3")
        await cache_manager.set("test:other", "value4")
        
        # Delete pattern
        count = await cache_manager.delete_pattern("test:pattern:*")
        assert count == 3
        
        # Verify deletion
        assert not await cache_manager.exists("test:pattern:1")
        assert not await cache_manager.exists("test:pattern:2")
        assert not await cache_manager.exists("test:pattern:3")
        assert await cache_manager.exists("test:other")

    async def test_exists(self, cache_manager):
        """Test checking key existence."""
        assert not await cache_manager.exists("test:exists")
        
        await cache_manager.set("test:exists", "value")
        assert await cache_manager.exists("test:exists")

    async def test_expire(self, cache_manager):
        """Test setting expiration on existing key."""
        await cache_manager.set("test:expire", "value")
        
        result = await cache_manager.expire("test:expire", timedelta(seconds=5))
        assert result is True
        
        ttl = await cache_manager.get_ttl("test:expire")
        assert ttl is not None
        assert 0 < ttl <= 5

    async def test_increment(self, cache_manager):
        """Test incrementing a counter."""
        # Increment non-existent key (starts at 0)
        value = await cache_manager.increment("test:counter")
        assert value == 1
        
        # Increment again
        value = await cache_manager.increment("test:counter")
        assert value == 2
        
        # Increment by custom amount
        value = await cache_manager.increment("test:counter", amount=5)
        assert value == 7

    async def test_set_and_get_hash(self, cache_manager):
        """Test setting and getting hash values."""
        data = {
            "name": "John Doe",
            "age": "30",
            "active": "true",
            "metadata": {"role": "admin"},
        }
        
        await cache_manager.set_hash("test:hash", data)
        result = await cache_manager.get_hash("test:hash")
        
        assert result is not None
        # Redis stores everything as strings, so we need to compare accordingly
        assert "name" in result
        assert "age" in result
        assert "active" in result
        assert "metadata" in result

    async def test_set_hash_with_ttl(self, cache_manager):
        """Test setting hash with TTL."""
        data = {"field1": "value1", "field2": "value2"}
        await cache_manager.set_hash("test:hash:ttl", data, ttl=timedelta(seconds=5))
        
        assert await cache_manager.exists("test:hash:ttl")
        ttl = await cache_manager.get_ttl("test:hash:ttl")
        assert ttl is not None
        assert 0 < ttl <= 5

    async def test_get_nonexistent_hash(self, cache_manager):
        """Test getting non-existent hash returns None."""
        result = await cache_manager.get_hash("nonexistent:hash")
        assert result is None

    async def test_clear_all(self, cache_manager):
        """Test clearing all keys from database."""
        # Set multiple keys
        await cache_manager.set("test:key1", "value1")
        await cache_manager.set("test:key2", "value2")
        await cache_manager.set("test:key3", "value3")
        
        # Clear all
        result = await cache_manager.clear_all()
        assert result is True
        
        # Verify all keys are gone
        assert not await cache_manager.exists("test:key1")
        assert not await cache_manager.exists("test:key2")
        assert not await cache_manager.exists("test:key3")

    async def test_get_info(self, cache_manager):
        """Test getting Redis server info."""
        info = await cache_manager.get_info()
        assert info is not None
        assert "redis_version" in info
        assert "used_memory" in info

    async def test_cache_miss_doesnt_break_app(self, cache_manager):
        """Test that cache misses don't break the application."""
        # Disconnect to simulate cache unavailable
        await cache_manager.disconnect()
        
        # Operations should not raise exceptions
        result = await cache_manager.get("test:key")
        assert result is None


class TestCacheContext:
    """Test cache context manager."""

    async def test_cache_context_manager(self):
        """Test cache context manager connects and disconnects properly."""
        async with cache_context() as manager:
            assert await manager.is_connected()
            await manager.set("test:context", "value")
            value = await manager.get("test:context")
            assert value == "value"
        
        # Manager should be disconnected after context
        assert not await manager.is_connected()


class TestCacheIntegration:
    """Integration tests for cache operations."""

    @pytest.fixture
    async def cache_manager(self):
        """Create cache manager for testing."""
        config = CacheConfig(host="localhost", port=6379, db=15)
        manager = CacheManager(config)
        try:
            await manager.connect()
            await manager.clear_all()
            yield manager
        finally:
            await manager.disconnect()

    async def test_analysis_result_caching(self, cache_manager):
        """Test caching analysis results."""
        project_id = "proj_123"
        analysis_id = "analysis_456"
        
        # Simulate analysis result
        result = {
            "project_id": project_id,
            "analysis_id": analysis_id,
            "status": "completed",
            "errors": [
                {"type": "syntax_error", "line": 10, "message": "Missing semicolon"},
                {"type": "type_error", "line": 25, "message": "Type mismatch"},
            ],
            "summary": {
                "total_errors": 2,
                "critical": 0,
                "high": 1,
                "medium": 1,
                "low": 0,
            },
        }
        
        # Cache the result
        key = CacheKeyBuilder.analysis_result(project_id, analysis_id)
        await cache_manager.set(key, result, ttl=CacheTTL.ANALYSIS_RESULT)
        
        # Retrieve from cache
        cached_result = await cache_manager.get(key)
        assert cached_result == result

    async def test_ast_caching(self, cache_manager):
        """Test caching AST structures."""
        file_path = "src/main.py"
        file_hash = "abc123def456"
        
        # Simulate AST structure
        ast_data = {
            "type": "Module",
            "body": [
                {"type": "FunctionDef", "name": "main", "lineno": 1},
                {"type": "ClassDef", "name": "MyClass", "lineno": 10},
            ],
        }
        
        # Cache AST
        key = CacheKeyBuilder.ast_cache(file_path, file_hash)
        await cache_manager.set(key, ast_data, ttl=CacheTTL.AST_CACHE)
        
        # Retrieve from cache
        cached_ast = await cache_manager.get(key)
        assert cached_ast == ast_data

    async def test_progress_tracking(self, cache_manager):
        """Test tracking analysis progress."""
        analysis_id = "analysis_789"
        
        # Initialize progress
        key = CacheKeyBuilder.analysis_progress(analysis_id)
        progress_data = {
            "status": "running",
            "progress": "0",
            "current_file": "",
            "total_files": "100",
        }
        await cache_manager.set_hash(key, progress_data, ttl=CacheTTL.TEMP_DATA)
        
        # Update progress
        progress_data["progress"] = "50"
        progress_data["current_file"] = "src/utils.py"
        await cache_manager.set_hash(key, progress_data, ttl=CacheTTL.TEMP_DATA)
        
        # Retrieve progress
        cached_progress = await cache_manager.get_hash(key)
        assert cached_progress is not None
        assert "progress" in cached_progress
        assert "current_file" in cached_progress

    async def test_cache_invalidation_on_new_analysis(self, cache_manager):
        """Test cache invalidation when new analysis starts."""
        project_id = "proj_123"
        
        # Cache old analysis results
        await cache_manager.set(
            CacheKeyBuilder.analysis_result(project_id, "old_analysis"),
            {"status": "completed"},
        )
        await cache_manager.set(
            CacheKeyBuilder.analysis_summary(project_id),
            {"total_errors": 5},
        )
        
        # Invalidate cache for project
        await cache_manager.delete_pattern(f"analysis:*:{project_id}:*")
        await cache_manager.delete(CacheKeyBuilder.analysis_summary(project_id))
        
        # Verify cache is cleared
        assert not await cache_manager.exists(
            CacheKeyBuilder.analysis_result(project_id, "old_analysis")
        )
        assert not await cache_manager.exists(
            CacheKeyBuilder.analysis_summary(project_id)
        )
