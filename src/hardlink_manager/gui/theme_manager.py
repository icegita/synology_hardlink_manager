"""
Theme manager for light/dark themes
"""

import tkinter as tk
from tkinter import ttk


class ThemeManager:
    """主题管理器"""
    
    THEMES = {
        'light': {
            'bg': '#FFFFFF',
            'fg': '#000000',
            'select_bg': '#0078D4',
            'select_fg': '#FFFFFF',
            'tree_bg': '#F3F3F3',
            'header_bg': '#E0E0E0',
            'border': '#CCCCCC',
            'input_bg': '#FFFFFF',
            'input_fg': '#000000',
            'button_bg': '#F0F0F0',
            # 日志颜色
            'log_info': '#000000',
            'log_success': '#008000',
            'log_warning': '#FFA500',
            'log_error': '#FF0000',
        },
        'dark': {
            'bg': '#1E1E1E',
            'fg': '#CCCCCC',
            'select_bg': '#264F78',
            'select_fg': '#FFFFFF',
            'tree_bg': '#252526',
            'header_bg': '#2D2D30',
            'border': '#3E3E42',
            'input_bg': '#2D2D30',
            'input_fg': '#CCCCCC',
            'button_bg': '#3E3E42',
            # 日志颜色
            'log_info': '#CCCCCC',
            'log_success': '#4EC9B0',
            'log_warning': '#FFCC00',
            'log_error': '#F48771',
        },
    }
    
    def __init__(self, root: tk.Tk):
        """
        初始化主题管理器
        
        Args:
            root: Tk根窗口
        """
        self.root = root
        self.current_theme = 'dark'
        self.style = ttk.Style()
        self.callbacks = []
    
    def apply_theme(self, theme_name: str):
        """
        应用主题
        
        Args:
            theme_name: 主题名称 ('light' 或 'dark')
        """
        if theme_name not in self.THEMES:
            return
        
        self.current_theme = theme_name
        theme = self.THEMES[theme_name]
        
        # 设置ttk主题样式
        try:
            # 尝试使用系统主题
            if theme_name == 'dark':
                available_themes = self.style.theme_names()
                if 'clam' in available_themes:
                    self.style.theme_use('clam')
                elif 'alt' in available_themes:
                    self.style.theme_use('alt')
            else:
                available_themes = self.style.theme_names()
                if 'clam' in available_themes:
                    self.style.theme_use('clam')
        except:
            pass
        
        # 配置样式
        self.style.configure('.', 
                           background=theme['bg'],
                           foreground=theme['fg'],
                           fieldbackground=theme['input_bg'],
                           bordercolor=theme['border'])
        
        self.style.configure('Treeview',
                           background=theme['bg'],
                           foreground=theme['fg'],
                           fieldbackground=theme['bg'],
                           borderwidth=1,
                           relief='flat')
        
        self.style.configure('Treeview.Heading',
                           background=theme['header_bg'],
                           foreground=theme['fg'],
                           borderwidth=1,
                           relief='flat')
        
        self.style.map('Treeview',
                      background=[('selected', theme['select_bg'])],
                      foreground=[('selected', theme['select_fg'])])
        
        self.style.configure('TButton',
                           background=theme['button_bg'],
                           foreground=theme['fg'])
        
        self.style.configure('TEntry',
                           fieldbackground=theme['input_bg'],
                           foreground=theme['input_fg'],
                           bordercolor=theme['border'])
        
        self.style.configure('TLabel',
                           background=theme['bg'],
                           foreground=theme['fg'])
        
        self.style.configure('TFrame',
                           background=theme['bg'])
        
        # 通知所有注册的组件
        for callback in self.callbacks:
            try:
                callback(theme_name, theme)
            except Exception as e:
                print(f"Theme callback error: {e}")
    
    def register_callback(self, callback):
        """
        注册主题变更回调
        
        Args:
            callback: 回调函数 callback(theme_name, theme_dict)
        """
        self.callbacks.append(callback)
    
    def get_current_theme(self) -> str:
        """获取当前主题名称"""
        return self.current_theme
    
    def get_theme_colors(self, theme_name: str = None) -> dict:
        """
        获取主题颜色配置
        
        Args:
            theme_name: 主题名称，None则返回当前主题
            
        Returns:
            主题颜色字典
        """
        if theme_name is None:
            theme_name = self.current_theme
        
        return self.THEMES.get(theme_name, self.THEMES['dark'])
    
    def toggle_theme(self):
        """切换主题（浅色<->深色）"""
        new_theme = 'light' if self.current_theme == 'dark' else 'dark'
        self.apply_theme(new_theme)
        return new_theme