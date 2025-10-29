"""
Application logger with thread-safe operations (最终优化版)
"""

from datetime import datetime
from collections import deque
import threading
from typing import Callable, List, Dict, Optional
# 导入 traceback 保持错误处理完整性
import traceback


class AppLogger:
    """应用日志管理器,线程安全"""
    
    def __init__(self, max_logs: int = 500):
        """
        初始化日志管理器
        """
        self.max_logs = max_logs
        self.logs = deque(maxlen=max_logs)
        self.callbacks: List[Callable] = []
        self.lock = threading.Lock()
        
    
    def log(self, message: str, level: str = 'INFO'):
        """
        记录日志 (无控制台输出)
        """
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = {
            'time': timestamp,
            'level': level,
            'message': message
        }
        
        with self.lock:
            self.logs.append(log_entry)
            
            # 立即通知所有回调
            self._notify_callbacks(log_entry)
    
    # --- 快捷方法保持不变 ---
    def info(self, message: str):
        self.log(message, 'INFO')
    
    def success(self, message: str):
        self.log(message, 'SUCCESS')
    
    def warning(self, message: str):
        self.log(message, 'WARNING')
    
    def error(self, message: str):
        self.log(message, 'ERROR')
    # -----------------------

    
    def register_callback(self, callback: Callable[[Dict], None]):
        """
        注册GUI更新回调 (移除调试输出)
        """
        with self.lock:
            if callback not in self.callbacks:
                self.callbacks.append(callback)
            # 移除所有 print(f"[AppLogger.register_callback] ...")
    
    def _notify_callbacks(self, log_entry: Dict):
        """通知所有回调 (移除调试输出，仅保留错误处理)"""
        # 移除 print(f"[AppLogger._notify_callbacks] 开始通知 ...")
        
        for callback in self.callbacks:
            try:
                # 移除 print(f"[AppLogger._notify_callbacks] 调用回调 ...")
                callback(log_entry)
                # 移除 print(f"[AppLogger._notify_callbacks] 回调 ... 执行成功")
            except Exception as e:
                # 避免回调错误影响日志记录，但我们应该将错误信息记录到日志中
                # 暂时使用 print 报告错误，但不再打印大量回调信息
                print(f"[AppLogger._notify_callbacks] 回调执行失败: {e}")
                traceback.print_exc()
    
    def clear(self):
        """清空日志 (移除调试输出)"""
        with self.lock:
            self.logs.clear()
            # 移除 print("[AppLogger.clear] 日志已清空")
    
    def get_all_logs(self) -> List[Dict]:
        """获取所有日志 (移除调试输出)"""
        with self.lock:
            result = list(self.logs)
            # 移除 print(f"[AppLogger.get_all_logs] 返回 ...")
            return result