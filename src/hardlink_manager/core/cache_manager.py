"""
Cache manager for directory listings and file info
"""

from typing import Optional, Any, Dict
from collections import OrderedDict
import time
import threading


class CacheManager:
    """LRU缓存管理器"""
    
    def __init__(self, max_size: int = 100, timeout: int = 300):
        """
        初始化缓存管理器
        
        Args:
            max_size: 最大缓存条目数
            timeout: 缓存超时时间（秒）
        """
        self.max_size = max_size
        self.timeout = timeout
        self.cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self.lock = threading.Lock()
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值，不存在或过期返回None
        """
        with self.lock:
            if key not in self.cache:
                return None
            
            cache_entry = self.cache[key]
            
            # 检查是否过期
            if time.time() - cache_entry['timestamp'] > self.timeout:
                del self.cache[key]
                return None
            
            # LRU：移到末尾（最近使用）
            self.cache.move_to_end(key)
            
            return cache_entry['value']
    
    def set(self, key: str, value: Any):
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
        """
        with self.lock:
            # 如果已存在，先删除
            if key in self.cache:
                del self.cache[key]
            
            # 如果达到最大容量，删除最旧的项
            if len(self.cache) >= self.max_size:
                self.cache.popitem(last=False)
            
            # 添加新项
            self.cache[key] = {
                'value': value,
                'timestamp': time.time(),
            }
    
    def delete(self, key: str):
        """
        删除缓存项
        
        Args:
            key: 缓存键
        """
        with self.lock:
            if key in self.cache:
                del self.cache[key]
    
    def clear(self):
        """清空所有缓存"""
        with self.lock:
            self.cache.clear()
    
    def invalidate_prefix(self, prefix: str):
        """
        使指定前缀的所有缓存失效
        
        Args:
            prefix: 键前缀
        """
        with self.lock:
            keys_to_delete = [k for k in self.cache.keys() if k.startswith(prefix)]
            for key in keys_to_delete:
                del self.cache[key]
    
    def get_stats(self) -> Dict[str, int]:
        """
        获取缓存统计信息
        
        Returns:
            统计字典
        """
        with self.lock:
            return {
                'size': len(self.cache),
                'max_size': self.max_size,
            }