"""
Caching system for Claude Vision analysis results.
Reduces API costs by storing and reusing analysis data.
"""

import json
import hashlib
from pathlib import Path
from typing import Any, Optional
from datetime import datetime, timedelta
import pickle


class CacheManager:
    """
    Manages caching of Claude Vision analysis results to minimize API calls.
    """

    def __init__(
        self,
        cache_dir: Path = Path("./cache"),
        max_age_days: int = 30,
        max_size_gb: float = 5.0,
        compression: bool = True
    ):
        """
        Initialize cache manager.

        Args:
            cache_dir: Directory for cache storage
            max_age_days: Maximum age of cached items in days
            max_size_gb: Maximum cache size in gigabytes
            compression: Whether to compress cached data
        """
        self.cache_dir = cache_dir
        self.max_age_days = max_age_days
        self.max_size_gb = max_size_gb
        self.compression = compression

        # Create cache directory
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Metadata file
        self.metadata_file = self.cache_dir / "cache_metadata.json"
        self.metadata = self._load_metadata()

        # Clean old entries on initialization
        self._cleanup_old_entries()

    def _load_metadata(self) -> dict:
        """Load cache metadata."""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r') as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_metadata(self) -> None:
        """Save cache metadata."""
        try:
            with open(self.metadata_file, 'w') as f:
                json.dump(self.metadata, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save cache metadata: {e}")

    def _generate_key(self, key: str) -> str:
        """Generate a hashed key for cache storage."""
        return hashlib.sha256(key.encode()).hexdigest()

    def _get_cache_path(self, key: str) -> Path:
        """Get the file path for a cache key."""
        hashed_key = self._generate_key(key)
        return self.cache_dir / f"{hashed_key}.cache"

    def set(self, key: str, value: Any, metadata: Optional[dict] = None) -> bool:
        """
        Store a value in the cache.

        Args:
            key: Cache key
            value: Value to cache
            metadata: Optional metadata about the cached item

        Returns:
            True if successful
        """
        try:
            cache_path = self._get_cache_path(key)
            hashed_key = self._generate_key(key)

            # Serialize the data
            if self.compression:
                import gzip
                with gzip.open(cache_path, 'wb') as f:
                    pickle.dump(value, f)
            else:
                with open(cache_path, 'wb') as f:
                    pickle.dump(value, f)

            # Update metadata
            self.metadata[hashed_key] = {
                'original_key': key,
                'created': datetime.now().isoformat(),
                'size': cache_path.stat().st_size,
                'metadata': metadata or {}
            }
            self._save_metadata()

            return True

        except Exception as e:
            print(f"Warning: Could not cache data for key '{key}': {e}")
            return False

    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a value from the cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/expired
        """
        try:
            cache_path = self._get_cache_path(key)
            hashed_key = self._generate_key(key)

            # Check if cached file exists
            if not cache_path.exists():
                return None

            # Check if entry exists in metadata
            if hashed_key not in self.metadata:
                return None

            # Check expiration
            created = datetime.fromisoformat(self.metadata[hashed_key]['created'])
            age = datetime.now() - created
            if age > timedelta(days=self.max_age_days):
                self.delete(key)
                return None

            # Load and return the cached data
            if self.compression:
                import gzip
                with gzip.open(cache_path, 'rb') as f:
                    return pickle.load(f)
            else:
                with open(cache_path, 'rb') as f:
                    return pickle.load(f)

        except Exception as e:
            print(f"Warning: Could not retrieve cached data for key '{key}': {e}")
            return None

    def delete(self, key: str) -> bool:
        """
        Delete a cached entry.

        Args:
            key: Cache key

        Returns:
            True if successful
        """
        try:
            cache_path = self._get_cache_path(key)
            hashed_key = self._generate_key(key)

            # Remove file
            if cache_path.exists():
                cache_path.unlink()

            # Remove from metadata
            if hashed_key in self.metadata:
                del self.metadata[hashed_key]
                self._save_metadata()

            return True

        except Exception as e:
            print(f"Warning: Could not delete cached data for key '{key}': {e}")
            return False

    def clear(self) -> int:
        """
        Clear all cached data.

        Returns:
            Number of entries cleared
        """
        count = 0
        for hashed_key in list(self.metadata.keys()):
            original_key = self.metadata[hashed_key].get('original_key', '')
            if self.delete(original_key):
                count += 1
        return count

    def _cleanup_old_entries(self) -> int:
        """
        Remove expired cache entries.

        Returns:
            Number of entries removed
        """
        count = 0
        now = datetime.now()

        for hashed_key, entry in list(self.metadata.items()):
            try:
                created = datetime.fromisoformat(entry['created'])
                age = now - created

                if age > timedelta(days=self.max_age_days):
                    original_key = entry.get('original_key', '')
                    if self.delete(original_key):
                        count += 1
            except Exception:
                continue

        return count

    def get_cache_stats(self) -> dict:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        total_size = 0
        total_entries = len(self.metadata)

        for entry in self.metadata.values():
            total_size += entry.get('size', 0)

        return {
            'total_entries': total_entries,
            'total_size_mb': total_size / (1024 * 1024),
            'total_size_gb': total_size / (1024 * 1024 * 1024),
            'max_size_gb': self.max_size_gb,
            'max_age_days': self.max_age_days,
            'cache_dir': str(self.cache_dir)
        }

    def enforce_size_limit(self) -> int:
        """
        Enforce cache size limit by removing oldest entries.

        Returns:
            Number of entries removed
        """
        stats = self.get_cache_stats()
        removed = 0

        if stats['total_size_gb'] > self.max_size_gb:
            # Sort entries by creation date (oldest first)
            sorted_entries = sorted(
                self.metadata.items(),
                key=lambda x: x[1].get('created', '')
            )

            # Remove oldest entries until under limit
            for hashed_key, entry in sorted_entries:
                if stats['total_size_gb'] <= self.max_size_gb:
                    break

                original_key = entry.get('original_key', '')
                if self.delete(original_key):
                    removed += 1
                    stats = self.get_cache_stats()

        return removed

    def has_key(self, key: str) -> bool:
        """
        Check if a key exists in the cache (and is not expired).

        Args:
            key: Cache key

        Returns:
            True if key exists and is valid
        """
        return self.get(key) is not None
