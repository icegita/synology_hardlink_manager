"""
Main application window (完全重写版本)
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from ..core import AppLogger, SSHManager, FileManager, HardlinkDetector, CacheManager
from ..utils import ConfigManager
from .theme_manager import ThemeManager
from .connection_dialog import ConnectionDialog
from .toolbar import Toolbar
from .directory_tree import DirectoryTree
from .file_list import FileList
from .log_panel import LogPanel
from .context_menu import ContextMenu
from .hardlink_detail_dialog import HardlinkDetailDialog
from .delete_confirm_dialog import DeleteConfirmDialog
from .scan_dialog import ScanDialog


class MainWindow:
    """主窗口"""
    
    def __init__(self):
        """初始化主窗口"""
        self.root = tk.Tk()
        self.root.title("Synology Hardlink Manager")
        
        # 初始化核心组件
        self.logger = AppLogger(max_logs=500)
        self.config = ConfigManager()
        self.ssh = SSHManager(logger=self.logger)
        self.file_manager = FileManager(self.ssh, logger=self.logger)
        self.hardlink_detector = HardlinkDetector(self.ssh, logger=self.logger)
        self.cache = CacheManager()
        
        # 剪贴板状态
        self.clipboard_files = []
        self.clipboard_operation = None
        
        # 初始化主题管理器
        self.theme_manager = ThemeManager(self.root)
        
        # 设置窗口
        self._setup_window()
        
        # 创建界面
        self._create_menu()
        self._create_widgets()
        self._setup_layout()
        
        # 应用主题
        theme_name = self.config.get('UI', 'theme', 'dark')
        self.theme_manager.apply_theme(theme_name)
        
        # 绑定快捷键
        self._bind_shortcuts()
        
        # 绑定关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # 启动后自动连接
        self.root.after(100, self._auto_connect)
    
    def _setup_window(self):
        """设置窗口属性"""
        width = self.config.get_int('UI', 'window_width', 1000)
        height = self.config.get_int('UI', 'window_height', 650)
        
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        self.root.minsize(800, 550)
    
    def _create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="连接...", command=self._show_connection_dialog)
        file_menu.add_command(label="断开连接", command=self._disconnect)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self._on_closing)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="复制", command=self._copy_files)
        edit_menu.add_command(label="剪切", command=self._cut_files)
        edit_menu.add_command(label="粘贴", command=self._paste_files)
        edit_menu.add_command(label="删除", command=self._delete_files)
        edit_menu.add_separator()
        edit_menu.add_command(label="全选", command=self._select_all)
        menubar.add_cascade(label="编辑", menu=edit_menu)
        
        view_menu = tk.Menu(menubar, tearoff=0)
        theme_menu = tk.Menu(view_menu, tearoff=0)
        theme_menu.add_command(label="浅色", command=lambda: self._change_theme('light'))
        theme_menu.add_command(label="深色", command=lambda: self._change_theme('dark'))
        view_menu.add_cascade(label="主题", menu=theme_menu)
        view_menu.add_separator()
        view_menu.add_command(label="刷新", command=self._refresh)
        menubar.add_cascade(label="查看", menu=view_menu)
        
        tools_menu = tk.Menu(menubar, tearoff=0)
        tools_menu.add_command(label="扫描硬链接...", command=self._scan_hardlinks)
        menubar.add_cascade(label="工具", menu=tools_menu)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self._show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)
        
        self.root.config(menu=menubar)
    
    def _create_widgets(self):
        """创建界面组件"""
        self.toolbar = Toolbar(
            self.root,
            on_back=self._on_back,
            on_forward=self._on_forward,
            on_up=self._on_up,
            on_refresh=self._refresh,
            on_path_change=self._on_path_change
        )
        
        self.main_paned = ttk.PanedWindow(self.root, orient='horizontal')
        
        self.directory_tree = DirectoryTree(
            self.main_paned,
            self.file_manager,
            logger=self.logger,
            on_select=self._on_directory_select
        )
        
        self.file_list = FileList(
            self.main_paned,
            self.file_manager,
            cache_manager=self.cache,
            logger=self.logger,
            on_double_click=self._on_file_double_click,
            on_selection_change=self._on_file_selection_change
        )
        
        self.log_panel = LogPanel(self.root, self.logger)
        
        self.status_bar = ttk.Frame(self.root)
        self.status_label = ttk.Label(self.status_bar, text="就绪")
        self.status_label.pack(side='left', padx=5)
        
        self.connection_label = ttk.Label(self.status_bar, text="未连接")
        self.connection_label.pack(side='right', padx=5)
        
        self.theme_manager.register_callback(self._on_theme_change)
        
        self.context_menu = ContextMenu(self.root, {
            'copy': self._copy_files,
            'cut': self._cut_files,
            'paste': self._paste_files,
            'delete': self._delete_files,
            'rename': self._rename_file,
            'query_hardlinks': self._query_hardlinks,
            'paste_hardlink': self._paste_hardlink,
            'new_folder': self._new_folder,
            'properties': self._show_properties,
            'get_state': self._get_menu_state,
        })
        
        self.file_list.set_context_menu(self.context_menu)
    
    def _setup_layout(self):
        """布局界面"""
        self.toolbar.pack(side='top', fill='x', padx=5, pady=5)
        self.main_paned.pack(side='top', fill='both', expand=True, padx=5)
        self.main_paned.add(self.directory_tree, weight=1)
        self.main_paned.add(self.file_list, weight=3)
        self.log_panel.pack(side='top', fill='x', padx=5, pady=(5, 0))
        self.status_bar.pack(side='bottom', fill='x', pady=(5, 0))
    
    def _bind_shortcuts(self):
        """绑定快捷键"""
        self.root.bind('<Control-o>', lambda e: self._show_connection_dialog())
        self.root.bind('<Control-q>', lambda e: self._on_closing())
        self.root.bind('<F5>', lambda e: self._refresh())
        self.root.bind('<Control-c>', lambda e: self._copy_files())
        self.root.bind('<Control-x>', lambda e: self._cut_files())
        self.root.bind('<Control-v>', lambda e: self._paste_files())
        self.root.bind('<Delete>', lambda e: self._delete_files())
        self.root.bind('<F2>', lambda e: self._rename_file())
        self.root.bind('<Control-n>', lambda e: self._new_folder())
        self.root.bind('<Control-a>', lambda e: self._select_all())
        self.root.bind('<Control-h>', lambda e: self._query_hardlinks())
    
    def _auto_connect(self):
        """自动连接"""
        self._show_connection_dialog()
    
    def _show_connection_dialog(self):
        """显示连接对话框"""
        dialog = ConnectionDialog(self.root, self.config, self.ssh, self.logger)
        result, conn_info = dialog.show()
        
        if result and conn_info:
            self.logger.info("正在连接...")
            success, message = self.ssh.connect(
                conn_info['host'],
                conn_info['port'],
                conn_info['username'],
                conn_info['password']
            )
            
            if success:
                self.connection_label.config(text=f"已连接: {conn_info['host']}")
                default_path = self.config.get('Settings', 'default_path', '/volume1')
                self.logger.info(f"正在加载目录: {default_path}")
                self.root.after(100, lambda: self._load_path(default_path))
            else:
                messagebox.showerror("连接失败", message, parent=self.root)
    
    def _disconnect(self):
        """断开连接"""
        self.ssh.disconnect()
        self.connection_label.config(text="未连接")
        self.logger.info("已断开连接")
    
    def _load_path(self, path: str):
        """加载指定路径"""
        if self.logger:
            self.logger.info(f"开始加载路径: {path}")
        
        try:
            self.toolbar.navigate_to(path, add_to_history=True)
            
            if not self.directory_tree.tree.get_children():
                if self.logger:
                    self.logger.info("首次加载，初始化目录树...")
                root_path = '/' + path.strip('/').split('/')[0]
                self.directory_tree.load_root(root_path)
            
            if self.logger:
                self.logger.info("开始加载文件列表...")
            
            self.file_list.load_directory(path)
            self.status_label.config(text=f"当前路径: {path}")
            
            if self.logger:
                self.logger.success("路径加载完成")
            
        except Exception as e:
            error_msg = f"加载路径失败: {str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            messagebox.showerror("错误", error_msg, parent=self.root)
    
    def _on_directory_select(self, path: str):
        """目录树选择回调"""
        self._load_path(path)
    
    def _on_file_double_click(self, file_info: dict):
        """文件双击回调"""
        if file_info['type'] == 'directory':
            self._load_path(file_info['path'])
        else:
            self._show_hardlink_detail(file_info)
    
    def _show_hardlink_detail(self, file_info: dict):
        """显示硬链接详情"""
        if file_info['nlink'] <= 1:
            messagebox.showinfo("提示", 
                              f"文件 '{file_info['name']}' 没有其他硬链接",
                              parent=self.root)
            return
        
        if file_info.get('inode', 0) == 0:
            self.logger.info(f"获取文件inode: {file_info['name']}")
            inode = self.hardlink_detector.get_inode(file_info['path'])
            if not inode:
                messagebox.showerror("错误", "无法获取文件inode", parent=self.root)
                return
            file_info['inode'] = inode
        
        self.logger.info(f"正在查询硬链接: {file_info['name']}")
        
        success, paths, error = self.hardlink_detector.find_all_hardlinks(file_info['path'])
        
        if not success:
            messagebox.showerror("错误", f"查询硬链接失败:\n{error}", parent=self.root)
            return
        
        dialog = HardlinkDetailDialog(
            self.root,
            file_info,
            paths,
            on_jump_to_path=self._load_path
        )
    
    def _on_file_selection_change(self, selected_files: list):
        """文件选择变更回调"""
        count = len(selected_files)
        if count == 0:
            self.status_label.config(text="就绪")
        elif count == 1:
            self.status_label.config(text=f"已选中 1 项")
        else:
            self.status_label.config(text=f"已选中 {count} 项")
    
    def _on_back(self, path: str):
        self._load_path(path)
    
    def _on_forward(self, path: str):
        self._load_path(path)
    
    def _on_up(self, path: str):
        self._load_path(path)
    
    def _on_path_change(self, path: str):
        self._load_path(path)
    
    def _refresh(self):
        """刷新当前目录"""
        current_path = self.toolbar.get_current_path()
        if current_path:
            self.logger.info("刷新目录")
            self.cache.invalidate_prefix(current_path)
            self.file_list.refresh()
            self.directory_tree.refresh()
    
    def _change_theme(self, theme_name: str):
        """切换主题"""
        self.theme_manager.apply_theme(theme_name)
        self.config.set('UI', 'theme', theme_name)
        self.config.save()
        self.logger.info(f"主题已切换: {theme_name}")
    
    def _on_theme_change(self, theme_name: str, theme_colors: dict):
        """主题变更回调"""
        self.log_panel.apply_theme(theme_name, theme_colors)
    
    def _show_about(self):
        """显示关于对话框"""
        about_text = (
            "Synology Hardlink Manager\n"
            "版本: 0.1.0\n\n"
            "一个用于管理群晖NAS硬链接的GUI工具\n\n"
            "作者: icegita\n"
            "Python 版本: 3.9+"
        )
        messagebox.showinfo("关于", about_text, parent=self.root)
    
    def _on_closing(self):
        """窗口关闭事件"""
        self.config.set('UI', 'window_width', str(self.root.winfo_width()))
        self.config.set('UI', 'window_height', str(self.root.winfo_height()))
        self.config.save()
        
        if self.ssh.is_connected:
            self.ssh.disconnect()
        
        self.root.destroy()
    
    # ==================== 文件操作方法 ====================
    
    def _get_menu_state(self) -> dict:
        """获取菜单状态"""
        selected_files = self.file_list.get_selected_files()
        return {
            'has_selection': len(selected_files) > 0,
            'has_clipboard': len(self.clipboard_files) > 0,
            'single_selection': len(selected_files) == 1,
        }
    
    def _copy_files(self):
        """复制文件"""
        selected_files = self.file_list.get_selected_files()
        if not selected_files:
            self.logger.warning("请先选择要复制的文件")
            return
        
        self.clipboard_files = selected_files
        self.clipboard_operation = 'copy'
        self.logger.info(f"已复制 {len(selected_files)} 个文件")
    
    def _cut_files(self):
        """剪切文件"""
        selected_files = self.file_list.get_selected_files()
        if not selected_files:
            self.logger.warning("请先选择要剪切的文件")
            return
        
        self.clipboard_files = selected_files
        self.clipboard_operation = 'cut'
        self.logger.info(f"已剪切 {len(selected_files)} 个文件")
    
    def _paste_files(self):
        """粘贴文件"""
        if not self.clipboard_files:
            self.logger.warning("剪贴板为空")
            return
        
        current_path = self.toolbar.get_current_path()
        if not current_path:
            self.logger.error("无法确定目标路径")
            return
        
        source_paths = [f['path'] for f in self.clipboard_files]
        
        if self.clipboard_operation == 'copy':
            success, message = self.file_manager.copy_files(source_paths, current_path)
            if success:
                self._refresh()
            else:
                messagebox.showerror("错误", message, parent=self.root)
        
        elif self.clipboard_operation == 'cut':
            success, message = self.file_manager.move_files(source_paths, current_path)
            if success:
                self.clipboard_files = []
                self.clipboard_operation = None
                self._refresh()
            else:
                messagebox.showerror("错误", message, parent=self.root)
    
    def _paste_hardlink(self):
        """粘贴为硬链接"""
        if not self.clipboard_files:
            self.logger.warning("剪贴板为空")
            return
        
        current_path = self.toolbar.get_current_path()
        if not current_path:
            self.logger.error("无法确定目标路径")
            return
        
        files_only = [f for f in self.clipboard_files if f['type'] == 'file']
        
        if not files_only:
            messagebox.showwarning("警告", "只能为文件创建硬链接", parent=self.root)
            return
        
        success_count = 0
        for file_info in files_only:
            source_path = file_info['path']
            link_name = source_path.split('/')[-1]
            link_path = current_path.rstrip('/') + '/' + link_name
            
            success, message = self.file_manager.create_hardlink(source_path, link_path)
            if success:
                success_count += 1
            else:
                self.logger.error(f"创建硬链接失败: {link_name} - {message}")
        
        if success_count > 0:
            self._refresh()
            self.logger.success(f"成功创建 {success_count} 个硬链接")
    
    def _delete_files(self):
        """删除文件"""
        selected_files = self.file_list.get_selected_files()
        if not selected_files:
            self.logger.warning("请先选择要删除的文件")
            return
        
        file_names = ', '.join([f['name'] for f in selected_files[:3]])
        if len(selected_files) > 3:
            file_names += f" 等 {len(selected_files)} 个文件"
        
        confirm = messagebox.askyesno(
            "确认删除",
            f"确定要删除以下文件吗？\n\n{file_names}",
            parent=self.root
        )
        
        if not confirm:
            return
        
        file_paths = [f['path'] for f in selected_files]
        success, message = self.file_manager.delete_files(file_paths)
        
        if success:
            self._refresh()
        else:
            messagebox.showerror("错误", message, parent=self.root)
    
    def _rename_file(self):
        """重命名文件"""
        selected_files = self.file_list.get_selected_files()
        if not selected_files:
            self.logger.warning("请先选择要重命名的文件")
            return
        
        if len(selected_files) > 1:
            messagebox.showwarning("警告", "一次只能重命名一个文件", parent=self.root)
            return
        
        file_info = selected_files[0]
        old_name = file_info['name']
        
        new_name = simpledialog.askstring(
            "重命名",
            f"请输入新名称:",
            initialvalue=old_name,
            parent=self.root
        )
        
        if not new_name or new_name == old_name:
            return
        
        success, message = self.file_manager.rename_file(file_info['path'], new_name)
        
        if success:
            self._refresh()
        else:
            messagebox.showerror("错误", message, parent=self.root)
    
    def _new_folder(self):
        """新建文件夹"""
        current_path = self.toolbar.get_current_path()
        if not current_path:
            self.logger.error("无法确定当前路径")
            return
        
        folder_name = simpledialog.askstring(
            "新建文件夹",
            "请输入文件夹名称:",
            parent=self.root
        )
        
        if not folder_name:
            return
        
        success, message = self.file_manager.create_directory(current_path, folder_name)
        
        if success:
            self._refresh()
        else:
            messagebox.showerror("错误", message, parent=self.root)
    
    def _select_all(self):
        """全选"""
        self.file_list.select_all()
    
    def _query_hardlinks(self):
        """查询硬链接"""
        selected_files = self.file_list.get_selected_files()
        if not selected_files:
            self.logger.warning("请先选择一个文件")
            return
        
        if len(selected_files) > 1:
            messagebox.showwarning("警告", "一次只能查询一个文件的硬链接", parent=self.root)
            return
        
        file_info = selected_files[0]
        
        if file_info['type'] == 'directory':
            messagebox.showinfo("提示", "文件夹不支持硬链接查询", parent=self.root)
            return
        
        self._show_hardlink_detail(file_info)
    
    def _scan_hardlinks(self):
        """扫描硬链接"""
        if not self.ssh.is_connected:
            messagebox.showwarning("警告", "请先连接到服务器", parent=self.root)
            return
        
        dialog = ScanDialog(self.root, self.hardlink_detector, self.logger)
    
    def _show_properties(self):
        """显示属性"""
        selected_files = self.file_list.get_selected_files()
        if not selected_files:
            return
        
        if len(selected_files) > 1:
            messagebox.showinfo("提示", "请选择一个文件", parent=self.root)
            return
        
        file_info = selected_files[0]
        
        props_text = (
            f"名称: {file_info['name']}\n"
            f"类型: {'文件夹' if file_info['type'] == 'directory' else '文件'}\n"
            f"大小: {file_info['size']} 字节\n"
            f"修改时间: {file_info['mtime']}\n"
            f"inode: {file_info['inode']}\n"
            f"硬链接数: {file_info['nlink']}\n"
            f"路径: {file_info['path']}"
        )
        
        messagebox.showinfo("属性", props_text, parent=self.root)
    
    def run(self):
        """运行主窗口"""
        self.root.mainloop()