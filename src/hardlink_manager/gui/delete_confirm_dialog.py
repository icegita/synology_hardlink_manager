"""
Delete confirmation dialog with hardlink warning
"""

import tkinter as tk
from tkinter import ttk
from ..utils.formatter import Formatter


class DeleteConfirmDialog(tk.Toplevel):
    """删除确认对话框（带硬链接警告）"""
    
    def __init__(self, parent, file_info, other_hardlinks=None):
        """
        初始化删除确认对话框
        
        Args:
            parent: 父窗口
            file_info: 要删除的文件信息
            other_hardlinks: 其他硬链接路径列表（如果有）
        """
        super().__init__(parent)
        
        self.file_info = file_info
        self.other_hardlinks = other_hardlinks or []
        self.confirmed = False
        
        self._setup_window()
        self._create_widgets()
        
        # 模态对话框
        self.transient(parent)
        self.grab_set()
    
    def _setup_window(self):
        """设置窗口属性"""
        self.title("删除确认")
        
        if self.other_hardlinks:
            self.geometry("600x400")
        else:
            self.geometry("400x200")
        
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
        
        # 警告图标和标题
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill='x', pady=(0, 15))
        
        ttk.Label(title_frame, text="⚠️", font=('Arial', 24)).pack(side='left', padx=(0, 10))
        ttk.Label(title_frame, text="删除确认", 
                 font=('Arial', 14, 'bold')).pack(side='left')
        
        # 文件信息
        info_text = f"你确定要删除以下文件吗？\n\n"
        info_text += f"📄 {self.file_info['name']}"
        
        if self.file_info['type'] == 'file':
            size_mb = Formatter.format_size_mb(self.file_info['size'])
            info_text += f" ({size_mb} MB)"
        
        ttk.Label(main_frame, text=info_text, justify='left').pack(anchor='w', pady=(0, 15))
        
        # 硬链接警告
        if self.other_hardlinks:
            # 警告信息
            nlink = len(self.other_hardlinks) + 1  # 包括当前文件
            warning_text = f"⚠️ 注意: 此文件有 {nlink} 个硬链接\n删除后，以下路径仍可访问该文件:"
            
            warning_label = ttk.Label(main_frame, text=warning_text, 
                                     foreground='#FF6600', justify='left')
            warning_label.pack(anchor='w', pady=(0, 10))
            
            # 其他硬链接路径列表
            list_frame = ttk.Frame(main_frame)
            list_frame.pack(fill='both', expand=True, pady=(0, 15))
            
            # 滚动条
            scrollbar = ttk.Scrollbar(list_frame, orient='vertical')
            scrollbar.pack(side='right', fill='y')
            
            # 路径列表
            self.path_listbox = tk.Listbox(list_frame,
                                          yscrollcommand=scrollbar.set,
                                          height=6,
                                          font=('Consolas', 9))
            self.path_listbox.pack(side='left', fill='both', expand=True)
            scrollbar.config(command=self.path_listbox.yview)
            
            # 添加其他硬链接路径
            for path in self.other_hardlinks:
                self.path_listbox.insert('end', path)
            
            # 复制路径按钮
            copy_btn = ttk.Button(main_frame, text="复制路径", 
                                 command=self._copy_paths)
            copy_btn.pack(anchor='w', pady=(0, 15))
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x')
        
        ttk.Button(button_frame, text="取消", 
                  command=self._cancel, width=12).pack(side='right', padx=(5, 0))
        ttk.Button(button_frame, text="确定删除", 
                  command=self._confirm, width=12).pack(side='right')
        
        # 绑定键盘
        self.bind('<Return>', lambda e: self._confirm())
        self.bind('<Escape>', lambda e: self._cancel())
    
    def _copy_paths(self):
        """复制其他硬链接路径"""
        paths_text = '\n'.join(self.other_hardlinks)
        self.clipboard_clear()
        self.clipboard_append(paths_text)
    
    def _confirm(self):
        """确认删除"""
        self.confirmed = True
        self.destroy()
    
    def _cancel(self):
        """取消删除"""
        self.confirmed = False
        self.destroy()
    
    def show(self) -> bool:
        """
        显示对话框并等待结果
        
        Returns:
            True表示确认删除，False表示取消
        """
        self.wait_window()
        return self.confirmed