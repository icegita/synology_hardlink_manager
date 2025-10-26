"""
Context menu for file operations
"""

import tkinter as tk


class ContextMenu:
    """右键菜单管理器"""
    
    def __init__(self, parent, callbacks):
        """
        初始化右键菜单
        
        Args:
            parent: 父窗口
            callbacks: 回调函数字典
        """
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
        self.menu.add_command(label="查询硬链接", accelerator="Ctrl+H",
                             command=lambda: self._call('query_hardlinks'))
        self.menu.add_command(label="粘贴为硬链接", accelerator="Ctrl+Shift+V",
                             command=lambda: self._call('paste_hardlink'))
        
        self.menu.add_separator()
        
        # 其他操作
        self.menu.add_command(label="新建文件夹", accelerator="Ctrl+N",
                             command=lambda: self._call('new_folder'))
        self.menu.add_command(label="属性",
                             command=lambda: self._call('properties'))
    
    def _call(self, action: str):
        """调用回调函数"""
        if action in self.callbacks:
            self.callbacks[action]()
    
    def show(self, event):
        """
        显示菜单
        
        Args:
            event: 鼠标事件
        """
        try:
            # 更新菜单项状态
            self._update_menu_state()
            
            # 显示菜单
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()
    
    def _update_menu_state(self):
        """更新菜单项状态（启用/禁用）"""
        # 根据当前状态更新菜单项
        # 例如：如果没有选中文件，禁用复制、剪切、删除等
        
        # 这里可以通过回调获取当前状态
        if 'get_state' in self.callbacks:
            state = self.callbacks['get_state']()
            
            has_selection = state.get('has_selection', False)
            has_clipboard = state.get('has_clipboard', False)
            single_selection = state.get('single_selection', False)
            
            # 更新菜单项状态
            self.menu.entryconfig("复制", state='normal' if has_selection else 'disabled')
            self.menu.entryconfig("剪切", state='normal' if has_selection else 'disabled')
            self.menu.entryconfig("删除", state='normal' if has_selection else 'disabled')
            self.menu.entryconfig("重命名", state='normal' if single_selection else 'disabled')
            self.menu.entryconfig("粘贴", state='normal' if has_clipboard else 'disabled')
            self.menu.entryconfig("粘贴为硬链接", state='normal' if has_clipboard else 'disabled')
            self.menu.entryconfig("查询硬链接", state='normal' if single_selection else 'disabled')
            self.menu.entryconfig("属性", state='normal' if single_selection else 'disabled')