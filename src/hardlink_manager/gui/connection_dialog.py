"""
SSH connection configuration dialog
"""

import tkinter as tk
from tkinter import ttk, messagebox


class ConnectionDialog(tk.Toplevel):
    """SSH连接配置对话框"""
    
    def __init__(self, parent, config_manager, ssh_manager, logger=None):
        """
        初始化连接对话框
        
        Args:
            parent: 父窗口
            config_manager: 配置管理器
            ssh_manager: SSH管理器
            logger: 日志记录器
        """
        super().__init__(parent)
        
        self.config_manager = config_manager
        self.ssh = ssh_manager
        self.logger = logger
        
        self.result = None
        self.connection_info = {}
        
        self._setup_window()
        self._create_widgets()
        self._load_config()
        
        # 模态对话框
        self.transient(parent)
        self.grab_set()
    
    def _setup_window(self):
        """设置窗口属性"""
        self.title("连接到群晖NAS")
        self.geometry("350x320")
        self.resizable(False, False)
        
        # 居中显示
        self.update_idletasks()
        x = (self.winfo_screenwidth() - 350) // 2
        y = (self.winfo_screenheight() - 320) // 2
        self.geometry(f'350x320+{x}+{y}')
    
    def _create_widgets(self):
        """创建界面组件"""
        # 主容器
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill='both', expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="SSH连接配置", 
                               font=('Arial', 12, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 15))
        
        # 主机地址
        ttk.Label(main_frame, text="主机地址:").grid(row=1, column=0, sticky='e', padx=5, pady=8)
        self.host_entry = ttk.Entry(main_frame, width=28)
        self.host_entry.grid(row=1, column=1, sticky='w', padx=5, pady=8)
        
        # 端口
        ttk.Label(main_frame, text="端口:").grid(row=2, column=0, sticky='e', padx=5, pady=8)
        self.port_entry = ttk.Entry(main_frame, width=28)
        self.port_entry.grid(row=2, column=1, sticky='w', padx=5, pady=8)
        
        # 用户名
        ttk.Label(main_frame, text="用户名:").grid(row=3, column=0, sticky='e', padx=5, pady=8)
        self.username_entry = ttk.Entry(main_frame, width=28)
        self.username_entry.grid(row=3, column=1, sticky='w', padx=5, pady=8)
        
        # 密码
        ttk.Label(main_frame, text="密码:").grid(row=4, column=0, sticky='e', padx=5, pady=8)
        self.password_entry = ttk.Entry(main_frame, width=28, show='*')
        self.password_entry.grid(row=4, column=1, sticky='w', padx=5, pady=8)
        
        # 选项框架（显示密码和保存密码在同一行）
        options_frame = ttk.Frame(main_frame)
        options_frame.grid(row=5, column=1, sticky='w', padx=5, pady=5)
        
        # 显示密码复选框
        self.show_password_var = tk.BooleanVar()
        show_password_cb = ttk.Checkbutton(options_frame, text="显示密码",
                                          variable=self.show_password_var,
                                          command=self._toggle_password_visibility)
        show_password_cb.pack(side='left', padx=(0, 15))
        
        # 保存密码复选框
        self.save_password_var = tk.BooleanVar()
        save_password_cb = ttk.Checkbutton(options_frame, text="保存密码",
                                          variable=self.save_password_var)
        save_password_cb.pack(side='left')
        
        # 按钮框
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=2, pady=(15, 0))
        
        # 连接按钮
        connect_btn = ttk.Button(button_frame, text="连接",
                                command=self._connect, width=14)
        connect_btn.pack(side='left', padx=8)
        
        # 取消按钮
        cancel_btn = ttk.Button(button_frame, text="取消",
                               command=self._cancel, width=14)
        cancel_btn.pack(side='left', padx=8)
        
        # 绑定回车键
        self.bind('<Return>', lambda e: self._connect())
        self.bind('<Escape>', lambda e: self._cancel())
    
    def _load_config(self):
        """从配置文件加载连接信息"""
        self.host_entry.insert(0, self.config_manager.get('Connection', 'host', '192.168.1.100'))
        self.port_entry.insert(0, self.config_manager.get('Connection', 'port', '22'))
        self.username_entry.insert(0, self.config_manager.get('Connection', 'username', 'admin'))
        self.save_password_var.set(self.config_manager.get_bool('Connection', 'save_password', False))
        
        # 尝试加载保存的密码
        if self.save_password_var.get():
            saved_password = self.config_manager.get_password(
                self.config_manager.get('Connection', 'host', ''),
                self.config_manager.get('Connection', 'username', '')
            )
            if saved_password:
                self.password_entry.insert(0, saved_password)
    
    def _toggle_password_visibility(self):
        """切换密码显示/隐藏"""
        if self.show_password_var.get():
            self.password_entry.config(show='')
        else:
            self.password_entry.config(show='*')
    
    def _validate_input(self) -> bool:
        """验证输入"""
        if not self.host_entry.get().strip():
            messagebox.showerror("错误", "请输入主机地址", parent=self)
            return False
        
        if not self.port_entry.get().strip():
            messagebox.showerror("错误", "请输入端口", parent=self)
            return False
        
        try:
            port = int(self.port_entry.get().strip())
            if port < 1 or port > 65535:
                raise ValueError()
        except ValueError:
            messagebox.showerror("错误", "端口必须是1-65535之间的数字", parent=self)
            return False
        
        if not self.username_entry.get().strip():
            messagebox.showerror("错误", "请输入用户名", parent=self)
            return False
        
        if not self.password_entry.get():
            messagebox.showerror("错误", "请输入密码", parent=self)
            return False
        
        return True
    
    def _connect(self):
        """连接"""
        if not self._validate_input():
            return
        
        host = self.host_entry.get().strip()
        port = int(self.port_entry.get().strip())
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        save_password = self.save_password_var.get()
        
        # 保存配置
        self.config_manager.set('Connection', 'host', host)
        self.config_manager.set('Connection', 'port', str(port))
        self.config_manager.set('Connection', 'username', username)
        self.config_manager.set('Connection', 'save_password', str(save_password))
        
        # 保存或删除密码
        if save_password:
            self.config_manager.save_password(host, username, password)
        else:
            self.config_manager.delete_password(host, username)
        
        self.config_manager.save()
        
        # 返回连接信息
        self.connection_info = {
            'host': host,
            'port': port,
            'username': username,
            'password': password,
        }
        
        self.result = True
        self.destroy()
    
    def _cancel(self):
        """取消"""
        self.result = False
        self.destroy()
    
    def show(self):
        """显示对话框并等待结果"""
        self.wait_window()
        return self.result, self.connection_info