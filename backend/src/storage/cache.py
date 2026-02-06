"""Redis cache management for analysis results and intermediate computations."""

import json
import os
import pickle
from datetime import timedelta
from typing import Any, Optional, Dict, List
from contextlib import asynccontextmanager

import redis.asyncio as redis
from redis.asyncio import Redis
from redis.exceptions import RedisError, ConnectionError as RedisConnectionError


class CacheConfig:
    """Configuration for Redis cache."""

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: int = 0,
        password: Optional[str] = None,
        decode_responses: bool = False,
    ):
        """Initialize cache configuration.
        
        Args:
            host: Redis host. If None, reads from environment.
            port: Redis port. If None, reads from environment.
            db: Redis database number (0-15).
            password: Redis password. If None, reads from environment.
            decode_responses: Whether to decode responses to strings.
        """
        self.host = host or os.getenv("REDIS_HOST", "localhost")
        self.port = port or int(os.getenv("REDIS_PORT", "6379"))
        self.db = db
        self.password = password or os.getenv("REDIS_PASSWORD")
        self.decode_responses = decode_responses

    def get_url(self) -> str:
        """Get Redis connection URL."""
        if self.password:
            return f"redis://:{self.password}@{self.host}:{self.port}/{self.db}"
        return f"redis://{self.host}:{self.port}/{self.db}"


class CacheTTL:
    """Time-to-live constants for different cache types."""

    # Analysis results - cache for 24 hours
    ANALYSIS_RESULT = timedelta(hours=24)
    
    # Intermediate computations - cache for 1 hour
    AST_CACHE = timedelta(hours=1)
    FEATURE_VECTOR = timedelta(hours=1)
    PARSED_CODE = timedelta(hours=1)
    
    # Model predictions - cache for 12 hours
    MODEL_PREDICTION = timedelta(hours=12)
    
    # Project metadata - cache for 6 hours
    PROJECT_METADATA = timedelta(hours=6)
    
    # Temporary data - cache for 15 minutes
    TEMP_DATA = timedelta(minutes=15)
    
    # Session data - cache for 30 minutes
    SESSION_DATA = timedelta(minutes=30)


class CacheKeyBuilder:
    """Builder for cache keys with consistent naming."""

    @staticmethod
    def analysis_result(project_id: str, analysis_id: str) -> str:
        """Build key for analysis result."""
        return f"analysis:result:{project_id}:{analysis_id}"

    @staticmethod
    def analysis_summary(project_id: str) -> str:
        """Build key for analysis summary."""
        return f"analysis:summary:{project_id}"

    @staticmethod
    def ast_cache(file_path: str, file_hash: str) -> str:
        """Build key for AST cache."""
        return f"ast:{file_hash}:{file_path}"

    @staticmethod
    def feature_vector(file_path: str, file_hash: str) -> str:
        """Build key for feature vector."""
        return f"features:{file_hash}:{file_path}"

    @staticmethod
    def model_prediction(model_version: str, input_hash: str) -> str:
        """Build key for model prediction."""
        return f"prediction:{model_version}:{input_hash}"

    @staticmethod
    def project_metadata(project_id: str) -> str:
        """Build key for project metadata."""
        return f"project:metadata:{project_id}"

    @staticmethod
    def analysis_progress(analysis_id: str) -> str:
        """Build key for analysis progress."""
        return f"analysis:progress:{analysis_id}"

    @staticmethod
    def error_detection(file_hash: str, detector_name: str) -> str:
        """Build key for error detection results."""
        return f"errors:{detector_name}:{file_hash}"


class CacheManager:
    """Manages Redis cache connections and operations."""

    def __init__(self, config: Optional[CacheConfig] = None):
        """Initialize cache manager.
        
        Args:
            config: Cache configuration. If None, uses default config.
        """
        self.config = config or CacheConfig()
        # Force decode_responses to True for easier handling
        self.config.decode_responses = True
        self.client: Optional[Redis] = None
        self._connected = False

    async def connect(self):
        """Connect to Redis server."""
        if self._connected:
            return

        try:
            self.client = await redis.from_url(
                self.config.get_url(),
                encoding="utf-8",
                decode_responses=self.config.decode_responses,
                socket_connect_timeout=5,
                socket_keepalive=True,
            )
            # Test connection
            await self.client.ping()
            self._connected = True
        except RedisConnectionError as e:
            raise ConnectionError(f"Failed to connect to Redis: {e}") from e

    async def disconnect(self):
        """Disconnect from Redis server."""
        if self.client:
            await self.client.aclose()
            self._connected = False

    async def is_connected(self) -> bool:
        """Check if connected to Redis."""
        if not self._connected or not self.client:
            return False
        try:
            await self.client.ping()
            return True
        except RedisError:
            self._connected = False
            return False

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[timedelta] = None,
        serialize: bool = True,
    ) -> bool:
        """Set a value in cache.
        
        Args:
            key: Cache key.
            value: Value to cache.
            ttl: Time-to-live. If None, no expiration.
            serialize: Whether to serialize value (pickle for complex objects, json for simple).
            
        Returns:
            True if successful, False otherwise.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            # Serialize value
            if serialize:
                if isinstance(value, (dict, list, str, int, float, bool, type(None))):
                    # Use JSON for simple types
                    serialized_value = json.dumps(value)
                else:
                    # Use pickle for complex objects
                    serialized_value = pickle.dumps(value)
            else:
                serialized_value = value

            # Set with TTL
            if ttl:
                await self.client.setex(key, ttl, serialized_value)
            else:
                await self.client.set(key, serialized_value)
            
            return True
        except RedisError as e:
            # Log error but don't raise - cache failures should not break the app
            print(f"Cache set error for key {key}: {e}")
            return False

    async def get(
        self,
        key: str,
        deserialize: bool = True,
    ) -> Optional[Any]:
        """Get a value from cache.
        
        Args:
            key: Cache key.
            deserialize: Whether to deserialize value.
            
        Returns:
            Cached value or None if not found.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            value = await self.client.get(key)
            
            if value is None:
                return None

            # Deserialize value
            if deserialize:
                try:
                    # Try JSON first
                    return json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    # Fall back to pickle
                    try:
                        return pickle.loads(value)
                    except (pickle.PickleError, TypeError):
                        return value
            
            return value
        except RedisError as e:
            print(f"Cache get error for key {key}: {e}")
            return None

    async def delete(self, key: str) -> bool:
        """Delete a key from cache.
        
        Args:
            key: Cache key.
            
        Returns:
            True if deleted, False otherwise.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            result = await self.client.delete(key)
            return result > 0
        except RedisError as e:
            print(f"Cache delete error for key {key}: {e}")
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching a pattern.
        
        Args:
            pattern: Key pattern (e.g., "analysis:*").
            
        Returns:
            Number of keys deleted.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            keys = []
            async for key in self.client.scan_iter(match=pattern):
                keys.append(key)
            
            if keys:
                return await self.client.delete(*keys)
            return 0
        except RedisError as e:
            print(f"Cache delete pattern error for pattern {pattern}: {e}")
            return 0

    async def exists(self, key: str) -> bool:
        """Check if a key exists in cache.
        
        Args:
            key: Cache key.
            
        Returns:
            True if exists, False otherwise.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            result = await self.client.exists(key)
            return result > 0
        except RedisError as e:
            print(f"Cache exists error for key {key}: {e}")
            return False

    async def expire(self, key: str, ttl: timedelta) -> bool:
        """Set expiration time for a key.
        
        Args:
            key: Cache key.
            ttl: Time-to-live.
            
        Returns:
            True if successful, False otherwise.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            result = await self.client.expire(key, ttl)
            return result
        except RedisError as e:
            print(f"Cache expire error for key {key}: {e}")
            return False

    async def get_ttl(self, key: str) -> Optional[int]:
        """Get remaining TTL for a key.
        
        Args:
            key: Cache key.
            
        Returns:
            Remaining TTL in seconds, or None if key doesn't exist or has no expiration.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            ttl = await self.client.ttl(key)
            if ttl == -2:  # Key doesn't exist
                return None
            if ttl == -1:  # Key exists but has no expiration
                return None
            return ttl
        except RedisError as e:
            print(f"Cache get_ttl error for key {key}: {e}")
            return None

    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment a counter.
        
        Args:
            key: Cache key.
            amount: Amount to increment by.
            
        Returns:
            New value after increment, or None on error.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            return await self.client.incrby(key, amount)
        except RedisError as e:
            print(f"Cache increment error for key {key}: {e}")
            return None

    async def set_hash(self, key: str, mapping: Dict[str, Any], ttl: Optional[timedelta] = None) -> bool:
        """Set multiple fields in a hash.
        
        Args:
            key: Hash key.
            mapping: Dictionary of field-value pairs.
            ttl: Time-to-live for the hash.
            
        Returns:
            True if successful, False otherwise.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            # Serialize values in mapping
            serialized_mapping = {}
            for field, value in mapping.items():
                if isinstance(value, (dict, list)):
                    serialized_mapping[field] = json.dumps(value)
                else:
                    serialized_mapping[field] = str(value)
            
            await self.client.hset(key, mapping=serialized_mapping)
            
            if ttl:
                await self.client.expire(key, ttl)
            
            return True
        except RedisError as e:
            print(f"Cache set_hash error for key {key}: {e}")
            return False

    async def get_hash(self, key: str) -> Optional[Dict[str, Any]]:
        """Get all fields from a hash.
        
        Args:
            key: Hash key.
            
        Returns:
            Dictionary of field-value pairs, or None if not found.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            result = await self.client.hgetall(key)
            if not result:
                return None
            
            # Deserialize values
            deserialized = {}
            for field, value in result.items():
                try:
                    deserialized[field] = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    deserialized[field] = value
            
            return deserialized
        except RedisError as e:
            print(f"Cache get_hash error for key {key}: {e}")
            return None

    async def clear_all(self) -> bool:
        """Clear all keys from current database (use with caution!).
        
        Returns:
            True if successful, False otherwise.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            await self.client.flushdb()
            return True
        except RedisError as e:
            print(f"Cache clear_all error: {e}")
            return False

    async def get_info(self) -> Optional[Dict[str, Any]]:
        """Get Redis server information.
        
        Returns:
            Server info dictionary, or None on error.
        """
        if not await self.is_connected():
            await self.connect()

        try:
            return await self.client.info()
        except RedisError as e:
            print(f"Cache get_info error: {e}")
            return None


# Global cache manager instance
cache_manager = CacheManager()


# Dependency for FastAPI
async def get_cache() -> CacheManager:
    """FastAPI dependency for getting cache manager."""
    if not await cache_manager.is_connected():
        await cache_manager.connect()
    return cache_manager


# Context manager for cache operations
@asynccontextmanager
async def cache_context():
    """Context manager for cache operations with automatic connection management."""
    manager = CacheManager()
    try:
        await manager.connect()
        yield manager
    finally:
        await manager.disconnect()


class AnalysisCacheService:
    """High-level service for caching analysis results and intermediate computations."""

    def __init__(self, cache_manager: CacheManager):
        """Initialize analysis cache service.
        
        Args:
            cache_manager: Cache manager instance.
        """
        self.cache = cache_manager

    async def cache_analysis_result(
        self,
        project_id: str,
        analysis_id: str,
        result: Dict[str, Any],
    ) -> bool:
        """Cache complete analysis result.
        
        Args:
            project_id: Project identifier.
            analysis_id: Analysis identifier.
            result: Analysis result dictionary.
            
        Returns:
            True if cached successfully.
        """
        key = CacheKeyBuilder.analysis_result(project_id, analysis_id)
        return await self.cache.set(key, result, ttl=CacheTTL.ANALYSIS_RESULT)

    async def get_cached_analysis_result(
        self,
        project_id: str,
        analysis_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Get cached analysis result.
        
        Args:
            project_id: Project identifier.
            analysis_id: Analysis identifier.
            
        Returns:
            Cached analysis result or None.
        """
        key = CacheKeyBuilder.analysis_result(project_id, analysis_id)
        return await self.cache.get(key)

    async def cache_ast(
        self,
        file_path: str,
        file_hash: str,
        ast_data: Any,
    ) -> bool:
        """Cache AST for a file.
        
        Args:
            file_path: Path to the file.
            file_hash: Hash of file content.
            ast_data: AST data structure.
            
        Returns:
            True if cached successfully.
        """
        key = CacheKeyBuilder.ast_cache(file_path, file_hash)
        return await self.cache.set(key, ast_data, ttl=CacheTTL.AST_CACHE)

    async def get_cached_ast(
        self,
        file_path: str,
        file_hash: str,
    ) -> Optional[Any]:
        """Get cached AST for a file.
        
        Args:
            file_path: Path to the file.
            file_hash: Hash of file content.
            
        Returns:
            Cached AST or None.
        """
        key = CacheKeyBuilder.ast_cache(file_path, file_hash)
        return await self.cache.get(key)

    async def cache_feature_vector(
        self,
        file_path: str,
        file_hash: str,
        features: Any,
    ) -> bool:
        """Cache feature vector for a file.
        
        Args:
            file_path: Path to the file.
            file_hash: Hash of file content.
            features: Feature vector data.
            
        Returns:
            True if cached successfully.
        """
        key = CacheKeyBuilder.feature_vector(file_path, file_hash)
        return await self.cache.set(key, features, ttl=CacheTTL.FEATURE_VECTOR)

    async def get_cached_feature_vector(
        self,
        file_path: str,
        file_hash: str,
    ) -> Optional[Any]:
        """Get cached feature vector for a file.
        
        Args:
            file_path: Path to the file.
            file_hash: Hash of file content.
            
        Returns:
            Cached feature vector or None.
        """
        key = CacheKeyBuilder.feature_vector(file_path, file_hash)
        return await self.cache.get(key)

    async def cache_model_prediction(
        self,
        model_version: str,
        input_hash: str,
        prediction: Any,
    ) -> bool:
        """Cache model prediction.
        
        Args:
            model_version: Model version identifier.
            input_hash: Hash of input data.
            prediction: Model prediction result.
            
        Returns:
            True if cached successfully.
        """
        key = CacheKeyBuilder.model_prediction(model_version, input_hash)
        return await self.cache.set(key, prediction, ttl=CacheTTL.MODEL_PREDICTION)

    async def get_cached_model_prediction(
        self,
        model_version: str,
        input_hash: str,
    ) -> Optional[Any]:
        """Get cached model prediction.
        
        Args:
            model_version: Model version identifier.
            input_hash: Hash of input data.
            
        Returns:
            Cached prediction or None.
        """
        key = CacheKeyBuilder.model_prediction(model_version, input_hash)
        return await self.cache.get(key)

    async def cache_error_detection(
        self,
        file_hash: str,
        detector_name: str,
        errors: List[Dict[str, Any]],
    ) -> bool:
        """Cache error detection results.
        
        Args:
            file_hash: Hash of file content.
            detector_name: Name of the detector.
            errors: List of detected errors.
            
        Returns:
            True if cached successfully.
        """
        key = CacheKeyBuilder.error_detection(file_hash, detector_name)
        return await self.cache.set(key, errors, ttl=CacheTTL.MODEL_PREDICTION)

    async def get_cached_error_detection(
        self,
        file_hash: str,
        detector_name: str,
    ) -> Optional[List[Dict[str, Any]]]:
        """Get cached error detection results.
        
        Args:
            file_hash: Hash of file content.
            detector_name: Name of the detector.
            
        Returns:
            Cached errors or None.
        """
        key = CacheKeyBuilder.error_detection(file_hash, detector_name)
        return await self.cache.get(key)

    async def invalidate_project_cache(self, project_id: str) -> int:
        """Invalidate all cache entries for a project.
        
        Args:
            project_id: Project identifier.
            
        Returns:
            Number of keys deleted.
        """
        pattern = f"*:{project_id}:*"
        return await self.cache.delete_pattern(pattern)

    async def invalidate_analysis_cache(self, analysis_id: str) -> int:
        """Invalidate all cache entries for an analysis.
        
        Args:
            analysis_id: Analysis identifier.
            
        Returns:
            Number of keys deleted.
        """
        pattern = f"*:{analysis_id}*"
        return await self.cache.delete_pattern(pattern)

    async def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache statistics.
        """
        info = await self.cache.get_info()
        if not info:
            return {}
        
        return {
            "connected": await self.cache.is_connected(),
            "used_memory": info.get("used_memory_human", "N/A"),
            "total_keys": info.get("db0", {}).get("keys", 0) if "db0" in info else 0,
            "hit_rate": self._calculate_hit_rate(info),
            "uptime_seconds": info.get("uptime_in_seconds", 0),
        }

    def _calculate_hit_rate(self, info: Dict[str, Any]) -> float:
        """Calculate cache hit rate.
        
        Args:
            info: Redis info dictionary.
            
        Returns:
            Hit rate as percentage (0-100).
        """
        hits = info.get("keyspace_hits", 0)
        misses = info.get("keyspace_misses", 0)
        total = hits + misses
        
        if total == 0:
            return 0.0
        
        return (hits / total) * 100


# Global analysis cache service instance
analysis_cache_service: Optional[AnalysisCacheService] = None


async def get_analysis_cache() -> AnalysisCacheService:
    """FastAPI dependency for getting analysis cache service."""
    global analysis_cache_service
    
    if analysis_cache_service is None:
        if not await cache_manager.is_connected():
            await cache_manager.connect()
        analysis_cache_service = AnalysisCacheService(cache_manager)
    
    return analysis_cache_service
