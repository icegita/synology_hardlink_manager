"""
Application logger with thread-safe operations
"""

from datetime import datetime
from collections import deque
import threading
from typing import Callable, List, Dict, Optional


class AppLogger:
    """应用日志管理器，线程安全"""
    
    def __init__(self, max_logs: int = 500):
        """
        初始化日志管理器
        
        Args:
            max_logs: 最多保留的日志条数
        """
        self.max_logs = max_logs
        self.logs = deque(maxlen=max_logs)
        self.callbacks: List[Callable] = []
        self.lock = threading.Lock()
    
    def log(self, message: str, level: str = 'INFO'):
        """
        记录日志
        
        Args:
            message: 日志消息
            level: 日志级别 (INFO/SUCCESS/WARNING/ERROR)
        """
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = {
            'time': timestamp,
            'level': level,
            'message': message
        }
        
        with self.lock:
            self.logs.append(log_entry)
            self._notify_callbacks(log_entry)
    
    def info(self, message: str):
        """记录信息日志"""
        self.log(message, 'INFO')
    
    def success(self, message: str):
        """记录成功日志"""
        self.log(message, 'SUCCESS')
    
    def warning(self, message: str):
        """记录警告日志"""
        self.log(message, 'WARNING')
    
    def error(self, message: str):
        """记录错误日志"""
        self.log(message, 'ERROR')
    
    def register_callback(self, callback: Callable[[Dict], None]):
        """
        注册GUI更新回调
        
        Args:
            callback: 回调函数，接收log_entry字典
        """
        self.callbacks.append(callback)
    
    def _notify_callbacks(self, log_entry: Dict):
        """通知所有回调"""
        for callback in self.callbacks:
            try:
                callback(log_entry)
            except Exception as e:
                # 避免回调错误影响日志记录
                print(f"Logger callback error: {e}")
    
    def clear(self):
        """清空日志"""
        with self.lock:
            self.logs.clear()
    
    def get_all_logs(self) -> List[Dict]:
        """获取所有日志"""
        with self.lock:
            return list(self.logs)