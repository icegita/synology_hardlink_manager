"""
Async worker for background tasks
"""

import threading
import queue
from typing import Callable, Any, Optional


class AsyncWorker:
    """异步任务管理器"""
    
    def __init__(self):
        """初始化异步工作器"""
        self.task_queue = queue.Queue()
        self.is_running = False
        self.worker_thread: Optional[threading.Thread] = None
        self.current_task: Optional[threading.Thread] = None
    
    def submit_task(self, func: Callable, callback: Optional[Callable] = None,
                    error_callback: Optional[Callable] = None, *args, **kwargs):
        """
        提交后台任务
        
        Args:
            func: 要执行的函数
            callback: 成功回调函数，接收func的返回值
            error_callback: 错误回调函数，接收异常对象
            *args, **kwargs: func的参数
        """
        def task_wrapper():
            try:
                result = func(*args, **kwargs)
                if callback:
                    callback(result)
            except Exception as e:
                if error_callback:
                    error_callback(e)
        
        task_thread = threading.Thread(target=task_wrapper, daemon=True)
        task_thread.start()
        self.current_task = task_thread
    
    def cancel_current_task(self):
        """取消当前任务（注意：线程无法强制终止）"""
        # Python线程无法强制终止，这里只是清除引用
        # 实际任务需要在内部检查取消标志
        self.current_task = None
    
    def is_busy(self) -> bool:
        """检查是否有任务正在执行"""
        return self.current_task is not None and self.current_task.is_alive()


class CancellableTask:
    """可取消的任务包装器"""
    
    def __init__(self):
        """初始化可取消任务"""
        self.cancelled = False
        self.lock = threading.Lock()
    
    def cancel(self):
        """取消任务"""
        with self.lock:
            self.cancelled = True
    
    def is_cancelled(self) -> bool:
        """检查是否已取消"""
        with self.lock:
            return self.cancelled
    
    def check_cancelled(self):
        """检查并抛出取消异常"""
        if self.is_cancelled():
            raise TaskCancelledException("任务已取消")


class TaskCancelledException(Exception):
    """任务取消异常"""
    pass