"""
Icon provider using emoji
"""


class IconProvider:
    """图标提供器（使用emoji）"""
    
    # Emoji图标
    FOLDER_ICON = "📁"
    FILE_ICON = "📄"
    
    # 日志图标
    LOG_ICONS = {
        'INFO': 'ℹ️',
        'SUCCESS': '✓',
        'WARNING': '⚠️',
        'ERROR': '✗',
    }
    
    @staticmethod
    def get_file_icon(file_type: str) -> str:
        """
        根据文件类型获取图标
        
        Args:
            file_type: 文件类型 ('file' 或 'directory')
            
        Returns:
            对应的emoji图标
        """
        if file_type == 'directory':
            return IconProvider.FOLDER_ICON
        return IconProvider.FILE_ICON
    
    @staticmethod
    def get_log_icon(level: str) -> str:
        """
        根据日志级别获取图标
        
        Args:
            level: 日志级别
            
        Returns:
            对应的emoji图标
        """
        return IconProvider.LOG_ICONS.get(level, '')