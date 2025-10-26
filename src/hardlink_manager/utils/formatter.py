"""
Formatting utilities
"""

from typing import Optional


class Formatter:
    """格式化工具类"""
    
    @staticmethod
    def format_size_mb(size_bytes: Optional[int]) -> str:
        """
        转换字节为MB，保留2位小数
        
        Args:
            size_bytes: 字节数
            
        Returns:
            格式化的大小字符串
        """
        if size_bytes is None or size_bytes == 0:
            return "-"
        
        size_mb = size_bytes / (1024 * 1024)
        return f"{size_mb:.2f}"
    
    @staticmethod
    def format_size_auto(size_bytes: Optional[int]) -> str:
        """
        自动选择合适的单位格式化大小
        
        Args:
            size_bytes: 字节数
            
        Returns:
            格式化的大小字符串
        """
        if size_bytes is None or size_bytes == 0:
            return "-"
        
        # KB
        if size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.2f} KB"
        
        # MB
        if size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.2f} MB"
        
        # GB
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
    
    @staticmethod
    def format_number(num: Optional[int]) -> str:
        """
        格式化数字（添加千分位）
        
        Args:
            num: 数字
            
        Returns:
            格式化的数字字符串
        """
        if num is None:
            return "-"
        
        return f"{num:,}"
    
    @staticmethod
    def truncate_path(path: str, max_length: int = 50) -> str:
        """
        截断过长的路径
        
        Args:
            path: 文件路径
            max_length: 最大长度
            
        Returns:
            截断后的路径
        """
        if len(path) <= max_length:
            return path
        
        # 保留开头和结尾
        half = (max_length - 3) // 2
        return f"{path[:half]}...{path[-half:]}"