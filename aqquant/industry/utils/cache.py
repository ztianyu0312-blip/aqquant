"""
缓存管理模块
支持多层缓存：L1 内存缓存 (5分钟) → L2 磁盘缓存 (1小时) → L3 数据库缓存 (1天)
"""

import time
import json
import hashlib
from typing import Any, Optional, Dict
from datetime import datetime, timedelta
import os


class CacheManager:
    """统一缓存管理器"""
    
    def __init__(self, cache_dir: str = ".cache", ttl_memory: float = 300, ttl_disk: float = 3600):
        """
        初始化缓存管理器
        
        Args:
            cache_dir: 缓存目录
            ttl_memory: 内存缓存TTL (秒)，默认5分钟
            ttl_disk: 磁盘缓存TTL (秒)，默认1小时
        """
        self.cache_dir = cache_dir
        self.ttl_memory = ttl_memory
        self.ttl_disk = ttl_disk
        self.memory_cache: Dict[str, tuple] = {}  # (data, timestamp)
        
        # 创建缓存目录
        if not os.path.exists(cache_dir):
            os.makedirs(cache_dir)
    
    def _generate_key(self, prefix: str, params: Dict = None) -> str:
        """生成缓存键"""
        if params:
            params_str = json.dumps(params, sort_keys=True)
            params_hash = hashlib.md5(params_str.encode()).hexdigest()
            return f"{prefix}:{params_hash}"
        return prefix
    
    def get(self, key: str, level: str = "memory") -> Optional[Any]:
        """
        获取缓存
        
        Args:
            key: 缓存键
            level: 缓存级别 ("memory" / "disk" / "all")
        
        Returns:
            缓存数据或None
        """
        # L1: 内存缓存
        if level in ["memory", "all"]:
            if key in self.memory_cache:
                data, timestamp = self.memory_cache[key]
                if time.time() - timestamp < self.ttl_memory:
                    return data
                else:
                    del self.memory_cache[key]
        
        # L2: 磁盘缓存
        if level in ["disk", "all"]:
            disk_path = os.path.join(self.cache_dir, f"{key}.json")
            if os.path.exists(disk_path):
                try:
                    with open(disk_path, 'r') as f:
                        cache_data = json.load(f)
                    
                    timestamp = cache_data.get('timestamp', 0)
                    if time.time() - timestamp < self.ttl_disk:
                        data = cache_data.get('data')
                        # 更新内存缓存
                        self.memory_cache[key] = (data, time.time())
                        return data
                    else:
                        os.remove(disk_path)
                except Exception:
                    pass
        
        return None
    
    def set(self, key: str, data: Any, level: str = "memory") -> None:
        """
        设置缓存
        
        Args:
            key: 缓存键
            data: 缓存数据
            level: 缓存级别 ("memory" / "disk" / "all")
        """
        timestamp = time.time()
        
        # L1: 内存缓存
        if level in ["memory", "all"]:
            self.memory_cache[key] = (data, timestamp)
        
        # L2: 磁盘缓存
        if level in ["disk", "all"]:
            disk_path = os.path.join(self.cache_dir, f"{key}.json")
            try:
                cache_data = {
                    'data': data,
                    'timestamp': timestamp,
                    'created_at': datetime.now().isoformat()
                }
                with open(disk_path, 'w') as f:
                    json.dump(cache_data, f)
            except Exception as e:
                print(f"Warning: Failed to write disk cache: {e}")
    
    def clear(self, level: str = "all") -> None:
        """清空缓存"""
        if level in ["memory", "all"]:
            self.memory_cache.clear()
        
        if level in ["disk", "all"]:
            try:
                for file in os.listdir(self.cache_dir):
                    if file.endswith('.json'):
                        os.remove(os.path.join(self.cache_dir, file))
            except Exception as e:
                print(f"Warning: Failed to clear disk cache: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        memory_size = len(self.memory_cache)
        disk_size = 0
        
        try:
            disk_size = len([f for f in os.listdir(self.cache_dir) if f.endswith('.json')])
        except Exception:
            pass
        
        return {
            'memory_items': memory_size,
            'disk_items': disk_size,
            'total_items': memory_size + disk_size,
            'memory_ttl': self.ttl_memory,
            'disk_ttl': self.ttl_disk
        }

