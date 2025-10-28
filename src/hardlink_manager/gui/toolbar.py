"""
Toolbar with navigation and file operations (增强版)
"""

import tkinter as tk
from tkinter import ttk
from collections import deque


class Toolbar(ttk.Frame):
    """工具栏"""
    
    def __init__(self, parent, on_back=None, on_forward=None, on_up=None,
                 on_refresh=None, on_path_change=None,
                 on_new_folder=None, on_copy=None, on_cut=None, on_paste=None,
                 on_get_hardlink=None, on_paste_hardlink=None,
                 get_selection_state=None):
        super().__init__(parent)
        
        # 导航回调
        self.on_back = on_back
        self.on_forward = on_forward
        self.on_up = on_up
        self.on_refresh = on_refresh
        self.on_path_change = on_path_change
        
        # 文件操作回调
        self.on_new_folder = on_new_folder
        self.on_copy = on_copy
        self.on_cut = on_cut
        self.on_paste = on_paste
        self.on_get_hardlink = on_get_hardlink
        self.on_paste_hardlink = on_paste_hardlink
        self.get_selection_state = get_selection_state
        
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
        
        # 分隔线1
        ttk.Separator(self, orient='vertical').pack(side='left', fill='y', padx=5)
        
        
        # 文件操作分组
        file_frame = ttk.Frame(self)
        file_frame.pack(side='left', padx=2)
        
      # ttk.Label(file_frame, text="文件:").pack(side='left', padx=2)
        
        self.copy_btn = ttk.Button(file_frame, text="📋", 
                                   command=self._on_copy_click, width=3)
        self.copy_btn.pack(side='left', padx=2)
        
        self.cut_btn = ttk.Button(file_frame, text="✂️", 
                                  command=self._on_cut_click, width=3)
        self.cut_btn.pack(side='left', padx=2)
        
        self.paste_btn = ttk.Button(file_frame, text="📄", 
                                    command=self._on_paste_click, width=3)
        self.paste_btn.pack(side='left', padx=2)
        
        self.get_hardlink_btn = ttk.Button(file_frame, text="🔗 获取硬链接", 
                                          command=self._on_get_hardlink_click, width=12)
        self.get_hardlink_btn.pack(side='left', padx=2)
        
        self.paste_hardlink_btn = ttk.Button(file_frame, text="🔗 粘贴为硬链接", 
                                            command=self._on_paste_hardlink_click, width=14)
        self.paste_hardlink_btn.pack(side='left', padx=2)

        # 分隔线2
        ttk.Separator(self, orient='vertical').pack(side='left', fill='y', padx=5)

        # 文件夹操作分组
        folder_frame = ttk.Frame(self)
        folder_frame.pack(side='left', padx=2)
        
      # ttk.Label(folder_frame, text="文件夹:").pack(side='left', padx=2)
        
        self.new_folder_btn = ttk.Button(folder_frame, text="📁 新建文件夹", 
                                         command=self._on_new_folder_click, width=12)
        self.new_folder_btn.pack(side='left', padx=2)
        

        # 分隔线3
        ttk.Separator(self, orient='vertical').pack(side='left', fill='y', padx=5)
        
        # 地址栏框
        path_frame = ttk.Frame(self)
        path_frame.pack(side='left', fill='x', expand=True, padx=5)
        
        # 地址栏标签
        ttk.Label(path_frame, text="📁").pack(side='left', padx=2)
        
        # 地址栏输入框
        self.path_entry = ttk.Entry(path_frame)
        self.path_entry.pack(side='left', fill='x', expand=True, padx=2)
        self.path_entry.bind('<Return>', self._on_path_entry_return)
        self.path_entry.bind('<Control-l>', lambda e: self.path_entry.focus_set())
        
        # 转到按钮
        self.go_btn = ttk.Button(path_frame, text="转到", width=6,
                                 command=self._on_go_click)
        self.go_btn.pack(side='left', padx=2)
    
    def _update_button_states(self):
        """更新按钮状态"""
        # 导航按钮
        if len(self.history_back) > 0:
            self.back_btn.state(['!disabled'])
        else:
            self.back_btn.state(['disabled'])
        
        if len(self.history_forward) > 0:
            self.forward_btn.state(['!disabled'])
        else:
            self.forward_btn.state(['disabled'])
        
        if self.current_path and self.current_path != '/':
            self.up_btn.state(['!disabled'])
        else:
            self.up_btn.state(['disabled'])
        
        # 文件操作按钮状态
        if self.get_selection_state:
            state = self.get_selection_state()
            
            has_checked = state.get('has_checked', False)
            has_selected = state.get('has_selected', False)
            has_clipboard = state.get('has_clipboard', False)
            
            # 有勾选文件或有选中文件时启用
            has_files = has_checked or has_selected
            
            if has_files:
                self.copy_btn.state(['!disabled'])
                self.cut_btn.state(['!disabled'])
                self.get_hardlink_btn.state(['!disabled'])
            else:
                self.copy_btn.state(['disabled'])
                self.cut_btn.state(['disabled'])
                self.get_hardlink_btn.state(['disabled'])
            
            # 有剪贴板内容时启用
            if has_clipboard:
                self.paste_btn.state(['!disabled'])
                self.paste_hardlink_btn.state(['!disabled'])
            else:
                self.paste_btn.state(['disabled'])
                self.paste_hardlink_btn.state(['disabled'])
    
    def _on_back_click(self):
        """后退按钮点击"""
        if len(self.history_back) > 0:
            if self.current_path:
                self.history_forward.append(self.current_path)
            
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
            if self.current_path:
                self.history_back.append(self.current_path)
            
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
    
    def _on_new_folder_click(self):
        """新建文件夹按钮点击"""
        if self.on_new_folder:
            self.on_new_folder()
    
    def _on_copy_click(self):
        """复制按钮点击"""
        if self.on_copy:
            self.on_copy()
        self._update_button_states()
    
    def _on_cut_click(self):
        """剪切按钮点击"""
        if self.on_cut:
            self.on_cut()
        self._update_button_states()
    
    def _on_paste_click(self):
        """粘贴按钮点击"""
        if self.on_paste:
            self.on_paste()
        self._update_button_states()
    
    def _on_get_hardlink_click(self):
        """获取硬链接按钮点击"""
        if self.on_get_hardlink:
            self.on_get_hardlink()
    
    def _on_paste_hardlink_click(self):
        """粘贴为硬链接按钮点击"""
        if self.on_paste_hardlink:
            self.on_paste_hardlink()
        self._update_button_states()
    
    def _on_path_entry_return(self, event):
        """地址栏回车"""
        self._on_go_click()
    
    def _on_go_click(self):
        """转到按钮点击"""
        path = self.path_entry.get().strip()
        if path and path != self.current_path:
            self.navigate_to(path, add_to_history=True)
            
            if self.on_path_change:
                self.on_path_change(path)
    
    def navigate_to(self, path: str, add_to_history: bool = True):
        """导航到指定路径"""
        if add_to_history and self.current_path and self.current_path != path:
            self.history_back.append(self.current_path)
            self.history_forward.clear()
        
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
    
    def update_file_operation_buttons(self):
        """更新文件操作按钮状态(外部调用)"""
        self._update_button_states()