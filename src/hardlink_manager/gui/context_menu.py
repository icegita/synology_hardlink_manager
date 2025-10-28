"""
Context menu for file operations (修复版 - 条件启用硬链接详情)
"""

import tkinter as tk


class ContextMenu:
    """右键菜单管理器"""
    
    def __init__(self, parent, callbacks):
        self.parent = parent
        self.callbacks = callbacks
        
        self.menu = tk.Menu(parent, tearoff=0)
        self._create_menu()
    
    def _create_menu(self):
        """创建菜单项"""
        # 基础操作组
        self.menu.add_command(label="复制", accelerator="Ctrl+C",
                             command=lambda: self._call('copy'))
        self.menu.add_command(label="剪切", accelerator="Ctrl+X",
                             command=lambda: self._call('cut'))
        self.menu.add_command(label="粘贴", accelerator="Ctrl+V",
                             command=lambda: self._call('paste'))
        self.menu.add_command(label="删除", accelerator="Delete",
                             command=lambda: self._call('delete'))
        self.menu.add_command(label="重命名", accelerator="F2",
                             command=lambda: self._call('rename'))
        
        self.menu.add_separator()
        
        # 硬链接操作组
        self.menu.add_command(label="硬链接详情",
                             command=lambda: self._call('hardlink_detail'))
        self.menu.add_command(label="粘贴为硬链接", accelerator="Ctrl+Shift+V",
                             command=lambda: self._call('paste_hardlink'))
        
        self.menu.add_separator()
        
        # 其他操作
        self.menu.add_command(label="新建文件夹", accelerator="Ctrl+N",
                             command=lambda: self._call('new_folder'))
        self.menu.add_command(label="清除文件夹缓存", 
                            command=lambda: self._call('clear_cache')) 
    
    def _call(self, action: str):
        """调用回调函数"""
        if action in self.callbacks:
            self.callbacks[action]()
    
    def show(self, event):
        """显示菜单"""
        try:
            # 更新菜单项状态
            self._update_menu_state()
            
            # 显示菜单
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()
    
    def _update_menu_state(self):
        """更新菜单项状态(启用/禁用)"""
        if 'get_state' in self.callbacks:
            state = self.callbacks['get_state']()
            
            has_selection = state.get('has_selection', False)
            has_clipboard = state.get('has_clipboard', False)
            single_selection = state.get('single_selection', False)
            has_hardlink_data = state.get('has_hardlink_data', False)
            
            # 更新菜单项状态
            self.menu.entryconfig("复制", state='normal' if has_selection else 'disabled')
            self.menu.entryconfig("剪切", state='normal' if has_selection else 'disabled')
            self.menu.entryconfig("删除", state='normal' if has_selection else 'disabled')
            self.menu.entryconfig("重命名", state='normal' if single_selection else 'disabled')
            self.menu.entryconfig("粘贴", state='normal' if has_clipboard else 'disabled')
            self.menu.entryconfig("粘贴为硬链接", state='normal' if has_clipboard else 'disabled')
            
            # 硬链接详情只在已获取硬链接路径时启用
            self.menu.entryconfig("硬链接详情", 
                                 state='normal' if has_hardlink_data else 'disabled')