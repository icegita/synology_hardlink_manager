"""
Main application window (完整修复版)
"""
import os
import sys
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
from .scan_dialog import ScanDialog
from .rename_dialog import RenameDialog 
from .new_folder_dialog import NewFolderDialog
from ..utils.version_info import APP_NAME, VERSION_MAJOR_MINOR, AUTHOR,FULL_VERSION


class MainWindow:
    """主窗口"""
    
    def __init__(self):
        self.root = tk.Tk()
        new_title = f"{APP_NAME} -v{VERSION_MAJOR_MINOR} -by {AUTHOR}"
        self.root.title(new_title)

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
        self._set_global_styles()

        # 先初始化为None
        self.file_list = None
        self.toolbar = None
        self.directory_tree = None
        self.log_panel = None
        
        self._setup_window()
        self._create_menu()
        self._create_widgets()
        self._setup_layout()
        
        theme_name = self.config.get('UI', 'theme', 'dark')
        self.theme_manager.apply_theme(theme_name)
        
        self._bind_shortcuts()
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.root.after(100, self._auto_connect)
    
    def _setup_window(self):
        width = self.config.get_int('UI', 'window_width', 1200)
        height = self.config.get_int('UI', 'window_height', 700)
        
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        self.root.minsize(1000, 600)
    
    def _create_menu(self):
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
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="简介", command=self._show_introduction)
        help_menu.add_separator()
        help_menu.add_command(label="关于", command=self._show_version_info)
       
       
        self.root.config(menu=menubar)
    
    def _create_widgets(self):
        # 创建main_paned
        self.main_paned = ttk.PanedWindow(self.root, orient='horizontal')
        
        # 先创建file_list相关组件
        self.directory_tree = DirectoryTree(
            self.main_paned,
            self.file_manager,
            logger=self.logger,
            on_select=self._on_directory_select
        )
        
        self.file_list = FileList(
            self.main_paned,
            self.file_manager,
            self.hardlink_detector,
            cache_manager=self.cache,
            logger=self.logger,
            on_double_click=self._on_file_double_click,
            on_selection_change=self._on_file_selection_change
        )
        
        # 现在可以安全创建toolbar
        self.toolbar = Toolbar(
            self.root,
            on_back=self._on_back,
            on_forward=self._on_forward,
            on_up=self._on_up,
            on_refresh=self._refresh,
            on_path_change=self._on_path_change,
            on_new_folder=self._new_folder,
            on_copy=self._copy_files,
            on_cut=self._cut_files,
            on_paste=self._paste_files,
            on_get_hardlink=self._get_hardlink_for_selected,
            on_paste_hardlink=self._paste_hardlink,
            get_selection_state=self._get_toolbar_state
        )
        
        self.log_panel = LogPanel(self.root, self.logger, min_height=60)
        
        self.status_bar = ttk.Frame(self.root)
        self.status_label = ttk.Label(self.status_bar, text="就绪")
        self.status_label.pack(side='left', padx=5)
        
        self.connection_label = ttk.Label(self.status_bar, text="未连接")
        self.connection_label.pack(side='right', padx=5)
        
        self.theme_manager.register_callback(self._on_theme_change)
        
        # 创建右键菜单
        self.context_menu = ContextMenu(self.root, {
            'copy': self._copy_files,
            'cut': self._cut_files,
            'paste': self._paste_files,
            'delete': self._delete_files,
            'rename': self._rename_file,
            'hardlink_detail': self._show_hardlink_detail,
            'paste_hardlink': self._paste_hardlink,
            'new_folder': self._new_folder,
            'clear_cache': self._clear_current_cache,  
            'get_state': self._get_menu_state,
        })
        
        self.file_list.set_context_menu(self.context_menu)
    
    def _setup_layout(self):
        self.toolbar.pack(side='top', fill='x', padx=5, pady=5)
        
        self.main_paned.pack(side='top', fill='both', expand=True, padx=5)
        self.main_paned.add(self.directory_tree, weight=1)
        self.main_paned.add(self.file_list, weight=3)
        
        self.root.after(100, lambda: self._set_paned_minsize())
        
        self.log_panel.pack(side='top', fill='x', padx=5, pady=(5, 0))
        self.status_bar.pack(side='bottom', fill='x', pady=(5, 0))

    def _auto_connect(self):
        # 修正: 保持只显示连接对话框的逻辑，将初始日志加载移动到 _setup_layout
        self._show_connection_dialog()
    def _set_paned_minsize(self):
        try:
            self.main_paned.paneconfig(self.directory_tree, minsize=150)
            self.main_paned.paneconfig(self.file_list, minsize=400)
        except:
            pass
    
    def _bind_shortcuts(self):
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
    
    def _auto_connect(self):
        self._show_connection_dialog()
    
    def _show_connection_dialog(self):
        dialog = ConnectionDialog(self.root, self.config, self.ssh, self.logger)
        result, conn_info = dialog.show()
        
        if result and conn_info:
            self.logger.info("正在连接到服务器...")
            success, message = self.ssh.connect(
                conn_info['host'],
                conn_info['port'],
                conn_info['username'],
                conn_info['password']
            )
            
            if success:
                self.connection_label.config(text=f"已连接: {conn_info['host']}")
                default_path = self.config.get('Settings', 'default_path', '/volume1')
                self.root.after(100, lambda: self._load_path(default_path))
            else:
                messagebox.showerror("连接失败", message, parent=self.root)
    
    def _disconnect(self):
        self.ssh.disconnect()
        self.connection_label.config(text="未连接")
        self.logger.info("已断开连接")
    
    def _load_path(self, path: str):
        try:
            self.toolbar.navigate_to(path, add_to_history=True)
            
            if not self.directory_tree.tree.get_children():
                root_path = '/' + path.strip('/').split('/')[0]
                self.directory_tree.load_root(root_path)
            
            self.file_list.load_directory(path)
            self.status_label.config(text=f"当前路径: {path}")
            
            if self.toolbar:
                self.toolbar.update_file_operation_buttons()
            
        except Exception as e:
            error_msg = f"加载路径失败: {str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            messagebox.showerror("错误", error_msg, parent=self.root)
    
    def _on_directory_select(self, path: str):
        self._load_path(path)
    
    def _on_file_double_click(self, file_info: dict):
        if file_info['type'] == 'directory':
            self._load_path(file_info['path'])
    
    def _show_hardlink_detail(self):
        if not self.file_list:
            return
            
        selected_items = self.file_list.get_selected_items()
        if not selected_items or len(selected_items) != 1:
            return
        
        item_id = selected_items[0]
        file_info = self.file_list._get_file_info_by_id(item_id)
        
        if not file_info or file_info['type'] == 'directory':
            return
        
        paths = self.file_list.get_hardlink_paths(item_id)
        
        if not paths:
            messagebox.showinfo("提示", "请先双击文件获取硬链接路径", parent=self.root)
            return
        
        theme_colors = self.theme_manager.get_theme_colors()
        
        dialog = HardlinkDetailDialog(
            self.root,
            file_info,
            paths,
            on_jump_to_path=self._load_path,
            theme_colors=theme_colors
        )
    
    def _get_hardlink_for_selected(self):
        if not self.file_list:
            return
            
        checked_files = self.file_list.get_checked_files()
        files_to_process = checked_files if checked_files else self.file_list.get_selected_files()
        
        if not files_to_process:
            self.logger.warning("请先选择或勾选文件")
            return
        
        files_only = [f for f in files_to_process if f['type'] == 'file' and f['nlink'] > 1]
        
        if not files_only:
            messagebox.showinfo("提示", "所选文件中没有包含硬链接的文件", parent=self.root)
            return
        
        self.logger.info(f"正在获取 {len(files_only)} 个文件的硬链接...")
        
        # ← 新增: 增量显示 - 逐个处理并立即更新UI
        processed_count = 0
        for file_info in files_only:
            for data in self.file_list.file_data:
                if data['info']['path'] == file_info['path']:
                    item_id = data['item_id']
                    # 立即获取并显示
                    self.file_list._fetch_hardlink_paths(item_id, file_info)
                    processed_count += 1
                    
                    # 更新进度
                    if processed_count % 5 == 0 or processed_count == len(files_only):
                        self.logger.info(f"进度: {processed_count}/{len(files_only)}")
                    
                    # 强制刷新UI
                    self.root.update_idletasks()
                    break
    
    def _on_file_selection_change(self, selected_files: list):
        count = len(selected_files)
        if count == 0:
            self.status_label.config(text="就绪")
        elif count == 1:
            self.status_label.config(text=f"已选中 1 项")
        else:
            self.status_label.config(text=f"已选中 {count} 项")
        
        if self.toolbar:
            self.toolbar.update_file_operation_buttons()
    
    def _on_back(self, path: str):
        self._load_path(path)
    
    def _on_forward(self, path: str):
        self._load_path(path)
    
    def _on_up(self, path: str):
        self._load_path(path)
    
    def _on_path_change(self, path: str):
        self._load_path(path)
    
    def _refresh(self):
        if not self.toolbar or not self.file_list:
            return
            
        current_path = self.toolbar.get_current_path()
        if current_path:
            self.logger.info("刷新目录")
            self.cache.invalidate_prefix(current_path)
            self.file_list.refresh()
            if self.directory_tree:
                self.directory_tree.refresh()
            self.toolbar.update_file_operation_buttons()
    
    def _change_theme(self, theme_name: str):
        self.theme_manager.apply_theme(theme_name)
        self.config.set('UI', 'theme', theme_name)
        self.config.save()
        self.logger.info(f"主题已切换: {theme_name}")
    
    def _on_theme_change(self, theme_name: str, theme_colors: dict):
        if self.log_panel:
            self.log_panel.apply_theme(theme_name, theme_colors)
    
    def _show_version_info(self):
        """显示简洁版本信息 (原"关于"功能)"""
        
        about_text = (
            f"{APP_NAME}\n"
            f"版本: {FULL_VERSION}\n\n" 
            "一个用于管理群晖NAS硬链接的GUI工具\n\n"
            f"作者: {AUTHOR}\n"
            "Python 版本: 3.9+"
        )
        messagebox.showinfo("关于", about_text, parent=self.root)

    def _show_introduction(self):
        """显示简介信息，内容取自项目根目录的 README.md，支持基础 Markdown 渲染"""
        
        # 1. 读取 README.md 内容 (代码与之前一致)
        if getattr(sys, 'frozen', False):
            # 运行在 PyInstaller 单文件模式下 (sys._MEIPASS 是临时文件夹的路径)
            readme_path = os.path.join(sys._MEIPASS, 'README.md')
        else:
            # 运行在源码环境中 (使用相对路径计算)
            # main_window.py 位于 .../src/hardlink_manager/gui/
            current_file_path = os.path.abspath(__file__)
            # 向上退四级找到项目根目录
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_file_path))))
            readme_path = os.path.join(project_root, 'README.md')
            
        content = "无法找到 README.md 文件。"
        try:
            with open(readme_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            if self.logger:
                self.logger.error(f"读取 README.md 失败: {e}")
            content = f"读取 README.md 失败:\n{e}"

        # 2. 创建 Toplevel 窗口 (代码与之前一致)
        about_win = tk.Toplevel(self.root)
        about_win.title("简介")
        about_win.transient(self.root)
        about_win.geometry("800x600") 
        about_win.maxsize(width=1000, height=800)

        main_frame = ttk.Frame(about_win, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 滚动条
        scrollbar = ttk.Scrollbar(main_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 文本框及样式设置
        style = ttk.Style(self.root)
        text_fg = style.lookup('TLabel', 'foreground')
        text_bg = style.lookup('TFrame', 'background')
        
        # ⚠️ 关键修复：确保 tk.Text 对象被正确赋值给 text_widget 变量
        text_widget = tk.Text(
            main_frame, 
            wrap=tk.WORD, 
            yscrollcommand=scrollbar.set, 
            background=text_bg,         
            foreground=text_fg,         
            insertbackground=text_fg,   
            borderwidth=0,
            highlightthickness=0
        )
        
        # 3. 核心：定义 Markdown 渲染标签 (此处开始使用 text_widget)
        text_widget.tag_configure('h1', font=('Arial', 18, 'bold'), foreground='#2063CC')
        text_widget.tag_configure('h2', font=('Arial', 14, 'bold'), foreground=text_fg)
        text_widget.tag_configure('h3', font=('Arial', 12, 'bold'), foreground=text_fg)
        
        # 代码块样式 (通常使用等宽字体和不同的背景色)
        code_bg = '#F0F0F0' if text_bg.lower() not in ('black', '#000000') else '#2B2B2B' # 根据主题选择浅/深色背景
        code_fg = 'black' if text_bg.lower() not in ('black', '#000000') else 'white'
        text_widget.tag_configure('code_block', font=('Courier New', 10), background=code_bg, foreground=code_fg)
        
        # 列表样式 (缩进)
        text_widget.tag_configure('list', lmargin1=20, lmargin2=40) 
        
        # 水平分割线样式
        text_widget.tag_configure('hr', foreground='#AAAAAA', justify='center', offset=-5)
        
        # 4. 核心：调用 Markdown 解析方法
        self._insert_markdown_content(text_widget, content)
        
        text_widget.config(state=tk.DISABLED) 
        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=text_widget.yview)

        # 5. 居中窗口 (代码与之前一致)
        about_win.update_idletasks()
        width = about_win.winfo_width()
        height = about_win.winfo_height()
        screen_width = about_win.winfo_screenwidth()
        screen_height = about_win.winfo_screenheight()
        
        x = (screen_width // 2) - (width // 2)
        y_center = (screen_height // 2) - (height // 2)
        y = y_center - 100
        y = max(0, y)
        about_win.geometry(f'+{x}+{y}') 
        
        about_win.grab_set() 
        self.root.wait_window(about_win)


    def _insert_markdown_content(self, text_widget: tk.Text, markdown_text: str):
        """解析简单的 Markdown 标记并应用 Tkinter 标签"""
        
        # 状态机：处理多行代码块
        in_code_block = False
        
        for line in markdown_text.splitlines():
            original_line = line.strip()
            
            # --- 状态机：代码块处理 ---
            if original_line.startswith('```'):
                in_code_block = not in_code_block
                # 代码块分隔符后添加空行
                text_widget.insert(tk.END, '\n')
                continue
            
            if in_code_block:
                # 插入代码块内容，保持原始缩进
                text_widget.insert(tk.END, line + '\n', 'code_block')
                continue
            # --- 代码块处理结束 ---

            # --- 行级标记解析 ---
            line_tags = [] 
            line_to_process = original_line
            
            # 标题 (H1, H2, H3)
            if original_line.startswith('### '):
                line_to_process = original_line.lstrip('### ')
                line_tags = ['h3']
            elif original_line.startswith('## '):
                line_to_process = original_line.lstrip('## ')
                line_tags = ['h2']
            elif original_line.startswith('# '):
                line_to_process = original_line.lstrip('# ')
                line_tags = ['h1']
            
            # 水平分割线 (--- 或 ***)
            elif original_line in ['---', '***']:
                # 插入一条短线作为分割线
                text_widget.insert(tk.END, '—' * 40 + '\n', 'hr') 
                text_widget.insert(tk.END, '\n', 'normal')
                continue # 跳过其他处理
            
            # 列表 (简单处理)
            elif original_line.startswith(('-', '+', '*')):
                line_to_process = '  • ' + original_line.lstrip('-+*').strip()
                line_tags = ['list']
            elif original_line and original_line[0].isdigit() and original_line[1:3] in ['. ', '.']:
                line_to_process = '  ' + original_line
                line_tags = ['list']
            
            # 空行
            elif not original_line:
                text_widget.insert(tk.END, '\n', 'normal')
                continue
            
            # --- 行内标记解析 (粗体) ---
            
            if '**' in line_to_process:
                parts = line_to_process.split('**')
                for i, part in enumerate(parts):
                    
                    current_tags = list(line_tags) # 继承行级标签
                    if i % 2 == 1:
                        # 奇数部分是粗体内容
                        current_tags.append('bold')
                    elif not current_tags:
                         # 偶数部分（普通文本），且行级标签为空，则应用 'normal'
                        current_tags.append('normal')
                        
                    # 插入文本
                    text_widget.insert(tk.END, part, tuple(current_tags))
                
                # 行结束
                text_widget.insert(tk.END, '\n')
            
            # 没有粗体标记，直接插入整行
            else:
                final_tags = list(line_tags)
                if not final_tags:
                    final_tags.append('normal')
                    
                text_widget.insert(tk.END, line_to_process, tuple(final_tags))
                text_widget.insert(tk.END, '\n')
            
            # 确保标题后有空行
            if any(tag in final_tags for tag in ['h1', 'h2', 'h3']):
                text_widget.insert(tk.END, '\n', 'normal')
    def _on_closing(self):
        self.config.set('UI', 'window_width', str(self.root.winfo_width()))
        self.config.set('UI', 'window_height', str(self.root.winfo_height()))
        self.config.save()
        
        if self.ssh.is_connected:
            self.ssh.disconnect()
        
        self.root.destroy()
    
    def _get_toolbar_state(self) -> dict:
        if not self.file_list:
            return {
                'has_checked': False,
                'has_selected': False,
                'has_clipboard': False,
            }
            
        checked_files = self.file_list.get_checked_files()
        selected_files = self.file_list.get_selected_files()
        
        return {
            'has_checked': len(checked_files) > 0,
            'has_selected': len(selected_files) > 0,
            'has_clipboard': len(self.clipboard_files) > 0,
        }
    
    def _get_menu_state(self) -> dict:
        if not self.file_list:
            return {
                'has_selection': False,
                'has_clipboard': False,
                'single_selection': False,
                'has_hardlink_data': False,
            }
            
        selected_files = self.file_list.get_selected_files()
        selected_items = self.file_list.get_selected_items()
        
        has_hardlink_data = False
        if len(selected_items) == 1:
            item_id = selected_items[0]
            has_hardlink_data = self.file_list.has_hardlink_paths(item_id)
        
        return {
            'has_selection': len(selected_files) > 0,
            'has_clipboard': len(self.clipboard_files) > 0,
            'single_selection': len(selected_files) == 1,
            'has_hardlink_data': has_hardlink_data,
        }
    
    def _get_share_root(self, path: str) -> str:
        parts = path.strip('/').split('/')
        if len(parts) >= 2 and parts[0].startswith('volume'):
            return f"/{parts[0]}/{parts[1]}"
        return None
    
    def _copy_files(self):
        if not self.file_list:
            return
            
        checked_files = self.file_list.get_checked_files()
        files_to_copy = checked_files if checked_files else self.file_list.get_selected_files()
        
        if not files_to_copy:
            self.logger.warning("请先选择或勾选要复制的文件")
            return
        
        self.clipboard_files = files_to_copy
        self.clipboard_operation = 'copy'
        
        self.logger.info(f"已复制 {len(files_to_copy)} 个项目到剪贴板")
        if self.toolbar:
            self.toolbar.update_file_operation_buttons()
    
    def _cut_files(self):
        if not self.file_list:
            return
            
        checked_files = self.file_list.get_checked_files()
        files_to_cut = checked_files if checked_files else self.file_list.get_selected_files()
        
        if not files_to_cut:
            self.logger.warning("请先选择或勾选要剪切的文件")
            return
        
        self.clipboard_files = files_to_cut
        self.clipboard_operation = 'cut'
        
        self.logger.info(f"已剪切 {len(files_to_cut)} 个项目到剪贴板")
        if self.toolbar:
            self.toolbar.update_file_operation_buttons()
    
    def _paste_files(self):
        if not self.clipboard_files or not self.toolbar:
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
                if self.toolbar:
                    self.toolbar.update_file_operation_buttons()
            else:
                messagebox.showerror("错误", message, parent=self.root)
    
    def _paste_hardlink(self):
        if not self.clipboard_files or not self.toolbar:
            self.logger.warning("剪贴板为空")
            return
        
        current_path = self.toolbar.get_current_path()
        if not current_path:
            self.logger.error("无法确定目标路径")
            return
        
        target_share = self._get_share_root(current_path)
        if not target_share:
            self.logger.error("无法确定目标共享文件夹")
            return
        
        files_only = [f for f in self.clipboard_files if f['type'] == 'file']
        
        if not files_only:
            messagebox.showwarning("警告", "只能为文件创建硬链接", parent=self.root)
            return
        
        cross_share_files = []
        same_share_files = []
        
        for file_info in files_only:
            source_share = self._get_share_root(file_info['path'])
            if source_share != target_share:
                cross_share_files.append(file_info['name'])
            else:
                same_share_files.append(file_info)
        
        if cross_share_files:
            file_list_str = ', '.join(cross_share_files[:5])
            if len(cross_share_files) > 5:
                file_list_str += f" 等 {len(cross_share_files)} 个"
            
            self.logger.warning(f"无法创建硬链接: {file_list_str} (跨共享文件夹)")
            messagebox.showwarning(
                "跨共享文件夹", 
                f"以下文件无法创建硬链接(跨共享文件夹):\n\n{file_list_str}\n\n"
                f"硬链接只能在同一共享文件夹内创建。",
                parent=self.root
            )
        
        if same_share_files:
            success_count = 0
            
            for file_info in same_share_files:
                source_path = file_info['path']
                link_name = source_path.split('/')[-1]
                link_path = current_path.rstrip('/') + '/' + link_name
                
                success, message = self.file_manager.create_hardlink(source_path, link_path)
                if success:
                    success_count += 1
            
            if success_count > 0:
                self._refresh()
    
    def _delete_files(self):
        if not self.file_list:
            return
            
        checked_files = self.file_list.get_checked_files()
        files_to_delete = checked_files if checked_files else self.file_list.get_selected_files()
        
        if not files_to_delete:
            self.logger.warning("请先选择或勾选要删除的文件")
            return
        
        file_names = ', '.join([f['name'] for f in files_to_delete[:3]])
        if len(files_to_delete) > 3:
            file_names += f" 等"
        
        confirm = messagebox.askyesno(
            "确认删除",
            f"确定要删除以下文件吗?\n\n{file_names}",
            parent=self.root
        )
        
        if not confirm:
            return
        
        file_paths = [f['path'] for f in files_to_delete]
        success, message = self.file_manager.delete_files(file_paths)
        
        if success:
            self._refresh()
        else:
            messagebox.showerror("错误", message, parent=self.root)
    
    def _rename_file(self):
        if not self.file_list:
            return
            
        selected_files = self.file_list.get_selected_files()
        if not selected_files:
            self.logger.warning("请先选择要重命名的文件")
            return
        
        if len(selected_files) > 1:
            messagebox.showwarning("警告", "一次只能重命名一个文件", parent=self.root)
            return
        
        file_info = selected_files[0]
        old_name = file_info['name']
        
        # 导入自定义对话框（确保在文件顶部导入了 RenameDialog）
        # from .rename_dialog import RenameDialog  <-- 确保这一行在 main_window.py 顶部
        
        dialog = RenameDialog(
            parent=self.root,
            title="重命名",
            prompt="请输入新名称",
            initial_value=old_name
        )
        
        # 使用自定义对话框的 show 方法获取结果
        new_name = dialog.show()
        
        if not new_name or new_name == old_name:
            return
        
        success, message = self.file_manager.rename_file(file_info['path'], new_name)
        
        if success:
            self._refresh()
        else:
            messagebox.showerror("错误", message, parent=self.root)
    
    def _new_folder(self):
        """创建新文件夹"""
        if not self.ssh.is_connected:
            messagebox.showwarning("警告", "请先连接到服务器", parent=self.root)
            return
        
        if not self.toolbar or not self.file_manager:
            return
            
        current_path = self.toolbar.get_current_path()
        if not current_path:
            return
            
        # ❌ 原来的 simpledialog 调用被替换
        # folder_name = simpledialog.askstring("新建文件夹", "请输入文件夹名称", parent=self.root)
        
        # ✅ 使用自定义的对话框 (样式兼容，居中)
        dialog = NewFolderDialog(
            parent=self.root,
            title="新建文件夹",
            prompt=f"当前路径：{current_path}\n请输入新文件夹名称:",
            initial_value="新文件夹"
        )
        folder_name = dialog.show()
        
        if not folder_name:
            return
        
        success, message = self.file_manager.create_directory(current_path, folder_name)
        
        if success:
            self._refresh()
        else:
            messagebox.showerror("错误", message, parent=self.root)
    
    def _clear_current_cache(self):
        """清除当前文件夹的硬链接缓存"""
        if not self.toolbar:
            return
        
        current_path = self.toolbar.get_current_path()
        if not current_path:
            return
        
        self.hardlink_detector.clear_directory_cache(current_path)
        messagebox.showinfo("成功", f"已清除当前文件夹的硬链接缓存", parent=self.root)

    def _select_all(self):
        if self.file_list:
            self.file_list.select_all()
    
    def _scan_hardlinks(self):
        if not self.ssh.is_connected:
            messagebox.showwarning("警告", "请先连接到服务器", parent=self.root)
            return
        
        self.logger.info("打开扫描硬链接对话框")
        dialog = ScanDialog(self.root, self.hardlink_detector, self.logger)
    
    def _set_global_styles(self):
        """设置影响全局控件的样式，通过增大TEntry宽度来拉伸simpledialog"""
        try:
            # 获取 Style 对象
            style = ttk.Style(self.root)
            
            # 关键修复：设置所有 ttk.Entry 控件的宽度为 60 字符。
            # 这会强制 simpledialog 内部的输入框变宽。
            style.configure('TEntry', width=160) 
            
            if self.logger:
                self.logger.info("已应用全局样式")

        except Exception as e:
            # 如果样式设置失败，记录日志但不中断程序
            if self.logger:
                self.logger.warning(f"设置全局样式失败: {e}")

    def run(self):
        """
        启动主窗口应用程序 (FIX: 修正拼写错误)
        """
        # 1. 强制更新几何体 (确保所有组件 Pack/Grid 布局计算完毕)
        self.root.update() 
        
        # 2. 启动 LogPanel 的核心操作
        if hasattr(self, 'log_panel'):
            # FIX: 错误地调用了 self.log_text，应改为 self.log_panel
            self.log_panel.start_log_operations() 

        # 3. 再次更新几何体 (确保日志写入的内容被立即绘制)
        self.root.update() 

        # 4. 进入主循环
        self.root.mainloop()