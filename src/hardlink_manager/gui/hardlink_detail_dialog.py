"""
Hardlink detail dialog
"""

import tkinter as tk
from tkinter import ttk, messagebox
from ..utils.formatter import Formatter


class HardlinkDetailDialog(tk.Toplevel):
    """硬链接详情对话框"""
    
    def __init__(self, parent, file_info, hardlink_paths, on_jump_to_path=None):
        """
        初始化硬链接详情对话框
        
        Args:
            parent: 父窗口
            file_info: 文件信息字典
            hardlink_paths: 硬链接路径列表
            on_jump_to_path: 跳转到路径的回调函数
        """
        super().__init__(parent)
        
        self.file_info = file_info
        self.hardlink_paths = hardlink_paths
        self.on_jump_to_path = on_jump_to_path
        
        self._setup_window()
        self._create_widgets()
        
        # 模态对话框
        self.transient(parent)
        self.grab_set()
    
    def _setup_window(self):
        """设置窗口属性"""
        self.title(f"硬链接详情 - {self.file_info['name']}")
        self.geometry("700x500")
        
        # 居中显示
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def _create_widgets(self):
        """创建界面组件"""
        # 主容器
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill='both', expand=True)
        
        # 文件信息区域
        info_frame = ttk.LabelFrame(main_frame, text="文件信息", padding="10")
        info_frame.pack(fill='x', pady=(0, 10))
        
        # 文件大小
        size_mb = Formatter.format_size_mb(self.file_info['size'])
        ttk.Label(info_frame, text=f"文件大小: {size_mb} MB").pack(anchor='w')
        
        # inode号
        ttk.Label(info_frame, text=f"inode号: {self.file_info['inode']}").pack(anchor='w')
        
        # 硬链接数
        ttk.Label(info_frame, text=f"硬链接数: {len(self.hardlink_paths)}").pack(anchor='w')
        
        # 路径列表区域
        path_frame = ttk.LabelFrame(main_frame, text="所有硬链接路径", padding="10")
        path_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        # 创建列表框
        list_frame = ttk.Frame(path_frame)
        list_frame.pack(fill='both', expand=True)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical')
        scrollbar.pack(side='right', fill='y')
        
        # 路径列表
        self.path_listbox = tk.Listbox(list_frame, 
                                       yscrollcommand=scrollbar.set,
                                       selectmode='extended',
                                       font=('Consolas', 9))
        self.path_listbox.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.path_listbox.yview)
        
        # 添加路径
        for path in self.hardlink_paths:
            self.path_listbox.insert('end', path)
        
        # 双击跳转
        self.path_listbox.bind('<Double-Button-1>', self._on_path_double_click)
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x')
        
        ttk.Button(button_frame, text="全选", 
                  command=self._select_all, width=12).pack(side='left', padx=5)
        ttk.Button(button_frame, text="复制选中路径", 
                  command=self._copy_selected, width=15).pack(side='left', padx=5)
        ttk.Button(button_frame, text="复制所有路径", 
                  command=self._copy_all, width=15).pack(side='left', padx=5)
        
        ttk.Button(button_frame, text="关闭", 
                  command=self.destroy, width=10).pack(side='right', padx=5)
        
        # 绑定键盘
        self.bind('<Escape>', lambda e: self.destroy())
        self.bind('<Control-a>', lambda e: self._select_all())
    
    def _select_all(self):
        """全选路径"""
        self.path_listbox.selection_set(0, 'end')
    
    def _copy_selected(self):
        """复制选中的路径"""
        selection = self.path_listbox.curselection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要复制的路径", parent=self)
            return
        
        paths = [self.path_listbox.get(i) for i in selection]
        paths_text = '\n'.join(paths)
        
        self.clipboard_clear()
        self.clipboard_append(paths_text)
        
        messagebox.showinfo("成功", f"已复制 {len(paths)} 个路径到剪贴板", parent=self)
    
    def _copy_all(self):
        """复制所有路径"""
        paths_text = '\n'.join(self.hardlink_paths)
        
        self.clipboard_clear()
        self.clipboard_append(paths_text)
        
        messagebox.showinfo("成功", f"已复制 {len(self.hardlink_paths)} 个路径到剪贴板", parent=self)
    
    def _on_path_double_click(self, event):
        """双击路径跳转"""
        selection = self.path_listbox.curselection()
        if not selection:
            return
        
        path = self.path_listbox.get(selection[0])
        
        if self.on_jump_to_path:
            # 跳转到该路径的父目录
            import os
            parent_dir = os.path.dirname(path)
            self.on_jump_to_path(parent_dir)
            self.destroy()