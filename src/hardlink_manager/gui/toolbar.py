"""
Toolbar with navigation and breadcrumb
"""

import tkinter as tk
from tkinter import ttk
from collections import deque


class Toolbar(ttk.Frame):
    """工具栏"""
    
    def __init__(self, parent, on_back=None, on_forward=None, on_up=None,
                 on_refresh=None, on_path_change=None):
        """
        初始化工具栏
        
        Args:
            parent: 父容器
            on_back: 后退回调
            on_forward: 前进回调
            on_up: 上级目录回调
            on_refresh: 刷新回调
            on_path_change: 路径变更回调
        """
        super().__init__(parent)
        
        self.on_back = on_back
        self.on_forward = on_forward
        self.on_up = on_up
        self.on_refresh = on_refresh
        self.on_path_change = on_path_change
        
        self.history_back = deque(maxlen=50)
        self.history_forward = deque(maxlen=50)
        self.current_path = ""
        
        self._create_widgets()
        self._update_button_states()
    
    def _create_widgets(self):
        """创建工具栏组件"""
        # 导航按钮框
        nav_frame = ttk.Frame(self)
        nav_frame.pack(side='left', padx=5)
        
        # 后退按钮
        self.back_btn = ttk.Button(nav_frame, text="◀", width=3,
                                   command=self._on_back_click)
        self.back_btn.pack(side='left', padx=2)
        
        # 前进按钮
        self.forward_btn = ttk.Button(nav_frame, text="▶", width=3,
                                     command=self._on_forward_click)
        self.forward_btn.pack(side='left', padx=2)
        
        # 上级按钮
        self.up_btn = ttk.Button(nav_frame, text="⬆️", width=3,
                                command=self._on_up_click)
        self.up_btn.pack(side='left', padx=2)
        
        # 刷新按钮
        self.refresh_btn = ttk.Button(nav_frame, text="🔄", width=3,
                                     command=self._on_refresh_click)
        self.refresh_btn.pack(side='left', padx=2)
        
        # 地址栏框
        path_frame = ttk.Frame(self)
        path_frame.pack(side='left', fill='x', expand=True, padx=5)
        
        # 地址栏标签
        ttk.Label(path_frame, text="📁").pack(side='left', padx=2)
        
        # 地址栏输入框
        self.path_entry = ttk.Entry(path_frame)
        self.path_entry.pack(side='left', fill='x', expand=True)
        self.path_entry.bind('<Return>', self._on_path_entry_return)
        self.path_entry.bind('<Control-l>', lambda e: self.path_entry.focus_set())
    
    def _update_button_states(self):
        """更新按钮状态"""
        # 后退按钮
        if len(self.history_back) > 0:
            self.back_btn.state(['!disabled'])
        else:
            self.back_btn.state(['disabled'])
        
        # 前进按钮
        if len(self.history_forward) > 0:
            self.forward_btn.state(['!disabled'])
        else:
            self.forward_btn.state(['disabled'])
        
        # 上级按钮
        if self.current_path and self.current_path != '/':
            self.up_btn.state(['!disabled'])
        else:
            self.up_btn.state(['disabled'])
    
    def _on_back_click(self):
        """后退按钮点击"""
        if len(self.history_back) > 0:
            # 当前路径加入前进历史
            if self.current_path:
                self.history_forward.append(self.current_path)
            
            # 从后退历史取出路径
            path = self.history_back.pop()
            self.current_path = path
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, path)
            
            self._update_button_states()
            
            if self.on_back:
                self.on_back(path)
    
    def _on_forward_click(self):
        """前进按钮点击"""
        if len(self.history_forward) > 0:
            # 当前路径加入后退历史
            if self.current_path:
                self.history_back.append(self.current_path)
            
            # 从前进历史取出路径
            path = self.history_forward.pop()
            self.current_path = path
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, path)
            
            self._update_button_states()
            
            if self.on_forward:
                self.on_forward(path)
    
    def _on_up_click(self):
        """上级目录按钮点击"""
        if not self.current_path or self.current_path == '/':
            return
        
        # 计算上级目录
        parent_path = '/'.join(self.current_path.rstrip('/').split('/')[:-1])
        if not parent_path:
            parent_path = '/'
        
        self.navigate_to(parent_path, add_to_history=True)
        
        if self.on_up:
            self.on_up(parent_path)
    
    def _on_refresh_click(self):
        """刷新按钮点击"""
        if self.on_refresh:
            self.on_refresh()
    
    def _on_path_entry_return(self, event):
        """地址栏回车"""
        path = self.path_entry.get().strip()
        if path and path != self.current_path:
            self.navigate_to(path, add_to_history=True)
            
            if self.on_path_change:
                self.on_path_change(path)
    
    def navigate_to(self, path: str, add_to_history: bool = True):
        """
        导航到指定路径
        
        Args:
            path: 目标路径
            add_to_history: 是否添加到历史记录
        """
        if add_to_history and self.current_path and self.current_path != path:
            self.history_back.append(self.current_path)
            self.history_forward.clear()  # 清空前进历史
        
        self.current_path = path
        self.path_entry.delete(0, tk.END)
        self.path_entry.insert(0, path)
        
        self._update_button_states()
    
    def get_current_path(self) -> str:
        """获取当前路径"""
        return self.current_path
    
    def clear_history(self):
        """清空历史记录"""
        self.history_back.clear()
        self.history_forward.clear()
        self._update_button_states()