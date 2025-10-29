"""
Hardlink scan progress dialog (完整修复版 - 浏览按钮+深色日志+高度增加)
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading


class DirectorySelectDialog(tk.Toplevel):
    """目录选择对话框"""
    
    def __init__(self, parent, ssh_manager, file_manager, initial_path="/volume1"):
        super().__init__(parent)
        
        self.ssh = ssh_manager
        self.file_manager = file_manager
        self.selected_path = None
        self.current_path = initial_path
        
        self.title("选择目录")
        self.geometry("500x400")
        
        # 居中显示
        self.update_idletasks()
        x = (self.winfo_screenwidth() - 500) // 2
        y = (self.winfo_screenheight() - 400) // 2
        self.geometry(f'500x400+{x}+{y}')
        
        self._create_widgets()
        self._load_directory(initial_path)
        
        self.transient(parent)
        self.grab_set()
    
    def _create_widgets(self):
        """创建组件"""
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill='both', expand=True)
        
        # 当前路径显示
        path_frame = ttk.Frame(main_frame)
        path_frame.pack(fill='x', pady=(0, 10))
        
        ttk.Label(path_frame, text="当前路径:").pack(side='left')
        self.path_label = ttk.Label(path_frame, text=self.current_path, 
                                    font=('Consolas', 9))
        self.path_label.pack(side='left', padx=5)
        
        # 目录树
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical')
        scrollbar.pack(side='right', fill='y')
        
        self.tree = ttk.Treeview(tree_frame, selectmode='browse',
                                yscrollcommand=scrollbar.set)
        self.tree.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading('#0', text='文件夹')
        self.tree.bind('<<TreeviewSelect>>', self._on_select)
        self.tree.bind('<Double-Button-1>', self._on_double_click)
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x')

        ttk.Button(button_frame, text="取消", 
                  command=self._cancel, width=12).pack(side='right')    
        ttk.Button(button_frame, text="确定", 
                  command=self._confirm, width=12).pack(side='right', padx=5)
        ttk.Button(button_frame, text="上级目录", 
                  command=self._go_up, width=12).pack(side='left')
    
    def _load_directory(self, path: str):
        """加载目录"""
        self.tree.delete(*self.tree.get_children())
        
        # 限制不能回到/volume1之上
        if path == '/' or not path.startswith('/volume'):
            path = '/volume1'
        
        self.current_path = path
        self.path_label.config(text=path)
        
        # 添加"..."返回上级(仅当不在/volume1时)
        if path != '/volume1':
            self.tree.insert('', 'end', text='📁 ..', values=(path,))
        
        # 获取目录内容
        success, file_list, error = self.file_manager.list_directory(path)
        
        if success:
            folders = [f for f in file_list if f['type'] == 'directory' 
                      and '@' not in f['name'] and '#' not in f['name']]
            folders.sort(key=lambda x: x['name'].lower())
            
            for folder in folders:
                self.tree.insert('', 'end', text=f"📁 {folder['name']}", 
                               values=(folder['path'],))
        else:
            messagebox.showerror("错误", f"加载目录失败: {error}", parent=self)
    
    def _on_select(self, event):
        """选择事件"""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            if item['values']:
                self.selected_path = item['values'][0]
    
    def _on_double_click(self, event):
        """双击进入子目录"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = self.tree.item(selection[0])
        if item['text'] == '📁 ..':
            self._go_up()
        elif item['values']:
            self._load_directory(item['values'][0])
    
    def _go_up(self):
        """上级目录"""
        # 限制不能回到/volume1之上
        if self.current_path == '/volume1':
            return
        
        parent_path = '/'.join(self.current_path.rstrip('/').split('/')[:-1])
        if not parent_path or not parent_path.startswith('/volume'):
            parent_path = '/volume1'
        
        self._load_directory(parent_path)
    
    def _confirm(self):
        """确认选择"""
        if self.selected_path:
            self.destroy()
        else:
            self.selected_path = self.current_path
            self.destroy()
    
    def _cancel(self):
        """取消"""
        self.selected_path = None
        self.destroy()
    
    def show(self):
        """显示对话框并返回选择的路径"""
        self.wait_window()
        return self.selected_path


class ScanDialog(tk.Toplevel):
    """全盘扫描进度对话框"""
    
    def __init__(self, parent, hardlink_detector, logger=None):
        super().__init__(parent)
        
        self.detector = hardlink_detector
        self.logger = logger
        
        self.scan_path = "/volume1"
        self.min_size_mb = 300
        self.output_path = "/volume1/Download/Temp/hardlinks_report.csv"
        
        self.is_scanning = False
        self.scan_thread = None
        self.scan_result = None
        
        self._setup_window()
        self._create_widgets()
        
        self.transient(parent)
        self.grab_set()
    
    def _setup_window(self):
        """设置窗口属性"""
        self.title("扫描硬链接")
        self.geometry("600x550")  # 高度增加10%: 500 * 1.1 = 550
        self.resizable(False, False)
        
        # 居中显示
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def _create_widgets(self):
        """创建界面组件"""
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill='both', expand=True)
        
        # 配置区域
        config_frame = ttk.LabelFrame(main_frame, text="扫描配置", padding="10")
        config_frame.pack(fill='x', pady=(0, 15))
        
        # 扫描路径
        ttk.Label(config_frame, text="扫描路径:").grid(row=0, column=0, sticky='e', padx=5, pady=5)
        
        path_frame = ttk.Frame(config_frame)
        path_frame.grid(row=0, column=1, sticky='ew', padx=5, pady=5)
        
        self.path_entry = ttk.Entry(path_frame)
        self.path_entry.insert(0, self.scan_path)
        self.path_entry.pack(side='left', fill='x', expand=True)
        
        ttk.Button(path_frame, text="浏览", 
                  command=self._browse_scan_path, width=8).pack(side='left', padx=(5, 0))
        
        # 最小文件大小
        ttk.Label(config_frame, text="最小文件大小(MB):").grid(row=1, column=0, sticky='e', padx=5, pady=5)
        self.size_entry = ttk.Entry(config_frame, width=40)
        self.size_entry.insert(0, str(self.min_size_mb))
        self.size_entry.grid(row=1, column=1, sticky='ew', padx=5, pady=5)
        
        # 输出路径
        ttk.Label(config_frame, text="输出CSV路径:").grid(row=2, column=0, sticky='e', padx=5, pady=5)
        
        output_frame = ttk.Frame(config_frame)
        output_frame.grid(row=2, column=1, sticky='ew', padx=5, pady=5)
        
        self.output_entry = ttk.Entry(output_frame)
        self.output_entry.insert(0, self.output_path)
        self.output_entry.pack(side='left', fill='x', expand=True)
        
        ttk.Button(output_frame, text="浏览", 
                  command=self._browse_output, width=8).pack(side='left', padx=(5, 0))
        
        config_frame.columnconfigure(1, weight=1)
        
        # 进度区域
        progress_frame = ttk.LabelFrame(main_frame, text="扫描进度", padding="10")
        progress_frame.pack(fill='both', expand=True, pady=(0, 15))
        
        # 当前状态
        self.status_label = ttk.Label(progress_frame, text="准备就绪 - 点击「确定」开始扫描")
        self.status_label.pack(anchor='w', pady=(0, 10))
        
        # 进度条
        self.progress = ttk.Progressbar(progress_frame, mode='indeterminate')
        self.progress.pack(fill='x', pady=(0, 10))
        
        # 详细信息
        self.detail_label = ttk.Label(progress_frame, text="", foreground='gray')
        self.detail_label.pack(anchor='w')
        
        # 日志区域
        log_frame = ttk.Frame(progress_frame)
        log_frame.pack(fill='both', expand=True, pady=(10, 0))
        
        scrollbar = ttk.Scrollbar(log_frame, orient='vertical')
        scrollbar.pack(side='right', fill='y')
        
        # 深色背景日志
        self.log_text = tk.Text(log_frame, height=8, state='disabled',
                               yscrollcommand=scrollbar.set,
                               font=('Consolas', 9),
                               bg='#1E1E1E',  # 深色背景
                               fg='#CCCCCC')  # 浅色文字
        self.log_text.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.log_text.yview)
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x')
        
        self.confirm_btn = ttk.Button(button_frame, text="确定",
                                      command=self._start_scan, width=12)
        self.confirm_btn.pack(side='left', padx=(0, 5))
        
        self.cancel_btn = ttk.Button(button_frame, text="取消",
                                     command=self._cancel, width=12)
        self.cancel_btn.pack(side='left')
        self.cancel_btn.state(['disabled'])
        
        self.close_btn = ttk.Button(button_frame, text="关闭",
                                    command=self.destroy, width=12)
        self.close_btn.pack(side='right')
        
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _browse_scan_path(self):
        """浏览扫描路径"""
        if not self.detector.ssh.is_connected:
            messagebox.showwarning("警告", "请先连接到服务器", parent=self)
            return
        
        # 创建临时file_manager
        from ..core.file_manager import FileManager
        temp_fm = FileManager(self.detector.ssh, self.logger)
        
        dialog = DirectorySelectDialog(self, self.detector.ssh, temp_fm, 
                                      self.path_entry.get())
        selected = dialog.show()
        
        if selected:
            self.path_entry.delete(0, 'end')
            self.path_entry.insert(0, selected)
    
    def _browse_output(self):
        """浏览输出路径"""
        current_path = self.output_entry.get()
        parent_dir = '/'.join(current_path.rsplit('/', 1)[:-1])
        
        if not self.detector.ssh.is_connected:
            messagebox.showwarning("警告", "请先连接到服务器", parent=self)
            return
        
        from ..core.file_manager import FileManager
        temp_fm = FileManager(self.detector.ssh, self.logger)
        
        dialog = DirectorySelectDialog(self, self.detector.ssh, temp_fm, parent_dir)
        selected = dialog.show()
        
        if selected:
            # 保留原文件名
            filename = current_path.rsplit('/', 1)[-1]
            new_path = selected.rstrip('/') + '/' + filename
            self.output_entry.delete(0, 'end')
            self.output_entry.insert(0, new_path)
    
    def _log(self, message: str):
        """添加日志"""
        self.log_text.config(state='normal')
        self.log_text.insert('end', f"{message}\n")
        self.log_text.see('end')
        self.log_text.config(state='disabled')
    
    def _start_scan(self):
        """开始扫描"""
        try:
            min_size = int(self.size_entry.get())
            if min_size < 0:
                raise ValueError()
        except ValueError:
            messagebox.showerror("错误", "最小文件大小必须是非负整数", parent=self)
            return
        
        scan_path = self.path_entry.get().strip()
        output_path = self.output_entry.get().strip()
        
        if not scan_path or not output_path:
            messagebox.showerror("错误", "请填写所有必填项", parent=self)
            return
        
        # 更新UI状态
        self.is_scanning = True
        self.confirm_btn.state(['disabled'])
        self.cancel_btn.state(['!disabled'])
        self.close_btn.state(['disabled'])
        
        for widget in [self.path_entry, self.size_entry, self.output_entry]:
            widget.config(state='disabled')
        
        self.status_label.config(text="正在扫描...")
        self.progress.start(10)
        
        self._log("=" * 50)
        self._log(f"开始扫描: {scan_path}")
        self._log(f"最小文件大小: {min_size} MB")
        self._log(f"输出路径: {output_path}")
        self._log("=" * 50)
        
        if self.logger:
            self.logger.info(f"开始全盘扫描: {scan_path}")
        
        # 启动扫描线程
        self.scan_thread = threading.Thread(
            target=self._scan_worker,
            args=(scan_path, min_size, output_path),
            daemon=True
        )
        self.scan_thread.start()
    
    def _scan_worker(self, scan_path, min_size, output_path):
        """扫描工作线程"""
        try:
            def progress_callback(current, total, current_file):
                self.after(0, lambda: self.detail_label.config(
                    text=f"正在处理: {current}/{total} - {current_file}"
                ))
            
            success, result, error = self.detector.scan_directory(
                scan_path,
                min_size_mb=min_size,
                progress_callback=progress_callback
            )
            
            if success:
                self.scan_result = result
                
                success_export, message = self.detector.export_scan_to_csv(result, output_path, scan_path)
                
                if success_export:
                    self.after(0, lambda: self._scan_completed(result))
                else:
                    self.after(0, lambda: self._scan_failed(f"导出CSV失败: {message}"))
            else:
                self.after(0, lambda: self._scan_failed(error))
                
        except Exception as e:
            self.after(0, lambda error_message=str(e): self._scan_failed(error_message))
    
    def _scan_completed(self, result):
        """扫描完成"""
        self.is_scanning = False
        self.progress.stop()
        
        total_files = result.get('total_files', 0)
        hardlinked_files = result.get('hardlinked_files', 0)
        
        self.status_label.config(text="扫描完成!")
        self.detail_label.config(text="")
        
        self._log("=" * 50)
        self._log(f"扫描完成!")
        self._log(f"找到 {total_files} 个大文件")
        self._log(f"其中 {hardlinked_files} 个有硬链接")
        self._log(f"CSV报告已保存")
        self._log("=" * 50)
        
        if self.logger:
            self.logger.success(f"扫描完成: {total_files} 个文件, {hardlinked_files} 个有硬链接")
        
        # 按钮与输入控件状态恢复 —— 允许用户继续进行新的扫描（无需重新打开对话框）
        self.cancel_btn.state(['disabled'])
        self.close_btn.state(['!disabled'])
        self.confirm_btn.state(['!disabled'])
        
        # 恢复输入项
        for widget in [self.path_entry, self.size_entry, self.output_entry]:
            widget.config(state='normal')
        
        # （可选）重置内存的结果以避免误用
        self.scan_result = None
        
        messagebox.showinfo(
            "扫描完成",
            f"扫描完成!\n\n"
            f"找到 {total_files} 个大文件\n"
            f"其中 {hardlinked_files} 个有硬链接\n\n"
            f"CSV报告已保存到:\n{self.output_entry.get()}",
            parent=self
        )

    
    def _scan_failed(self, error):
        """扫描失败"""
        self.is_scanning = False
        self.progress.stop()
        
        self.status_label.config(text="扫描失败")
        self.detail_label.config(text="")
        
        self._log("=" * 50)
        self._log(f"扫描失败: {error}")
        self._log("=" * 50)
        
        if self.logger:
            self.logger.error(f"扫描失败: {error}")
        
        self.confirm_btn.state(['!disabled'])
        self.cancel_btn.state(['disabled'])
        self.close_btn.state(['!disabled'])
        
        for widget in [self.path_entry, self.size_entry, self.output_entry]:
            widget.config(state='normal')
        
        messagebox.showerror("扫描失败", f"扫描失败:\n{error}", parent=self)
    
    def _cancel(self):
        """取消扫描"""
        if self.is_scanning:
            self._log("正在取消扫描...")
            self.status_label.config(text="正在取消...")
            self.cancel_btn.state(['disabled'])
            
            if self.logger:
                self.logger.warning("用户取消扫描")
    
    def _on_closing(self):
        """窗口关闭"""
        if self.is_scanning:
            result = messagebox.askyesno(
                "确认",
                "扫描正在进行中,确定要关闭吗?",
                parent=self
            )
            if not result:
                return
        
        self.destroy()