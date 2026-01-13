import json
import hashlib
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import threading
import queue

class CacheManager:
    """Manage document caching for performance"""
    
    def __init__(self, cache_dir=None, max_size_mb=500):
        self.cache_dir = cache_dir or Path.home() / '.document_reader' / 'cache'
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.cache_index = {}
        self.cache_queue = queue.PriorityQueue()
        self.lock = threading.Lock()
        self.load_cache_index()
        self.cleanup_thread = threading.Thread(target=self.periodic_cleanup, daemon=True)
        self.cleanup_thread.start()
        
    def load_cache_index(self):
        """Load cache index from disk"""
        index_file = self.cache_dir / 'index.json'
        if index_file.exists():
            try:
                with open(index_file, 'r') as f:
                    self.cache_index = json.load(f)
            except:
                self.cache_index = {}
                
    def save_cache_index(self):
        """Save cache index to disk"""
        index_file = self.cache_dir / 'index.json'
        index_file.parent.mkdir(exist_ok=True)
        
        with self.lock:
            with open(index_file, 'w') as f:
                json.dump(self.cache_index, f, indent=2)
                
    def get_cache_key(self, file_path, page=None, zoom=None):
        """Generate cache key for document"""
        file_stat = os.stat(file_path)
        key_parts = [
            file_path,
            str(file_stat.st_size),
            str(file_stat.st_mtime),
            str(page) if page else '',
            str(zoom) if zoom else ''
        ]
        
        key_string = '|'.join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
        
    def get_cached(self, cache_key):
        """Get item from cache"""
        with self.lock:
            if cache_key in self.cache_index:
                cache_info = self.cache_index[cache_key]
                cache_file = self.cache_dir / cache_info['filename']
                
                if cache_file.exists():
                    # Update access time
                    self.cache_index[cache_key]['last_access'] = datetime.now().isoformat()
                    self.cache_index[cache_key]['access_count'] += 1
                    
                    # Read cached data
                    with open(cache_file, 'rb') as f:
                        return f.read()
                        
        return None
        
    def set_cached(self, cache_key, data, metadata=None):
        """Store item in cache"""
        # Check cache size and cleanup if needed
        self.enforce_cache_size()
        
        filename = f"{cache_key}.cache"
        cache_file = self.cache_dir / filename
        
        with self.lock:
            # Write data to file
            cache_file.parent.mkdir(exist_ok=True, parents=True)
            with open(cache_file, 'wb') as f:
                f.write(data)
                
            # Update index
            self.cache_index[cache_key] = {
                'filename': filename,
                'size': len(data),
                'created': datetime.now().isoformat(),
                'last_access': datetime.now().isoformat(),
                'access_count': 1,
                'metadata': metadata or {}
            }
            
            self.save_cache_index()
            
    def enforce_cache_size(self):
        """Enforce maximum cache size"""
        with self.lock:
            total_size = sum(info['size'] for info in self.cache_index.values())
            
            if total_size > self.max_size_bytes:
                # Sort by last access time (oldest first)
                sorted_items = sorted(
                    self.cache_index.items(),
                    key=lambda x: x[1]['last_access']
                )
                
                # Remove oldest items until under limit
                removed_size = 0
                for cache_key, info in sorted_items:
                    if total_size - removed_size <= self.max_size_bytes * 0.9:  # Keep 90% full
                        break
                        
                    cache_file = self.cache_dir / info['filename']
                    if cache_file.exists():
                        cache_file.unlink()
                        
                    removed_size += info['size']
                    del self.cache_index[cache_key]
                    
                self.save_cache_index()
                
    def periodic_cleanup(self):
        """Periodic cache cleanup"""
        import time
        
        while True:
            time.sleep(3600)  # Cleanup every hour
            
            with self.lock:
                # Remove items older than 30 days
                cutoff_date = datetime.now() - timedelta(days=30)
                
                to_remove = []
                for cache_key, info in self.cache_index.items():
                    last_access = datetime.fromisoformat(info['last_access'])
                    if last_access < cutoff_date:
                        cache_file = self.cache_dir / info['filename']
                        if cache_file.exists():
                            cache_file.unlink()
                        to_remove.append(cache_key)
                        
                for cache_key in to_remove:
                    del self.cache_index[cache_key]
                    
                self.save_cache_index()
                
    def clear_cache(self):
        """Clear entire cache"""
        with self.lock:
            # Remove all cache files
            for file in self.cache_dir.glob("*.cache"):
                file.unlink()
                
            # Clear index
            self.cache_index = {}
            self.save_cache_index()
            
    def get_cache_stats(self):
        """Get cache statistics"""
        with self.lock:
            total_items = len(self.cache_index)
            total_size = sum(info['size'] for info in self.cache_index.values())
            avg_size = total_size / total_items if total_items > 0 else 0
            
            # Most accessed items
            most_accessed = sorted(
                self.cache_index.items(),
                key=lambda x: x[1]['access_count'],
                reverse=True
            )[:10]
            
            return {
                'total_items': total_items,
                'total_size_mb': total_size / (1024 * 1024),
                'average_size_kb': avg_size / 1024,
                'max_size_mb': self.max_size_bytes / (1024 * 1024),
                'most_accessed': most_accessed
            }

class DocumentCache:
    """Document-specific caching"""
    
    def __init__(self, cache_manager):
        self.cache_manager = cache_manager
        self.page_cache = {}
        self.thumbnail_cache = {}
        
    def cache_page(self, file_path, page_num, zoom, page_data):
        """Cache a rendered page"""
        cache_key = self.cache_manager.get_cache_key(file_path, page_num, zoom)
        self.cache_manager.set_cached(cache_key, page_data, {
            'file_path': file_path,
            'page': page_num,
            'zoom': zoom,
            'type': 'page'
        })
        
    def get_cached_page(self, file_path, page_num, zoom):
        """Get cached page"""
        cache_key = self.cache_manager.get_cache_key(file_path, page_num, zoom)
        return self.cache_manager.get_cached(cache_key)
        
    def cache_thumbnail(self, file_path, thumbnail_data):
        """Cache document thumbnail"""
        cache_key = self.cache_manager.get_cache_key(file_path, thumbnail=True)
        self.cache_manager.set_cached(cache_key, thumbnail_data, {
            'file_path': file_path,
            'type': 'thumbnail'
        })
        
    def get_cached_thumbnail(self, file_path):
        """Get cached thumbnail"""
        cache_key = self.cache_manager.get_cache_key(file_path, thumbnail=True)
        return self.cache_manager.get_cached(cache_key)

class LazyLoader:
    """Lazy loading for large documents"""
    
    def __init__(self, document_processor, cache_manager):
        self.document_processor = document_processor
        self.cache_manager = cache_manager
        self.loading_queue = queue.Queue()
        self.loading_threads = []
        
        # Start worker threads
        for _ in range(3):  # 3 worker threads
            thread = threading.Thread(target=self.worker, daemon=True)
            thread.start()
            self.loading_threads.append(thread)
            
    def worker(self):
        """Worker thread for loading documents"""
        while True:
            try:
                task = self.loading_queue.get()
                if task is None:
                    break
                    
                file_path, callback = task
                doc_data = self.document_processor.process(file_path)
                callback(file_path, doc_data)
                self.loading_queue.task_done()
                
            except Exception as e:
                print(f"Error in worker thread: {e}")
                
    def load_document_async(self, file_path, callback):
        """Load document asynchronously"""
        self.loading_queue.put((file_path, callback))
        
    def shutdown(self):
        """Shutdown worker threads"""
        for _ in range(len(self.loading_threads)):
            self.loading_queue.put(None)
            
        for thread in self.loading_threads:
            thread.join()
