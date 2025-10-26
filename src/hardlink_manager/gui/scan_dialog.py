"""
Hardlink scan progress dialog (修复版 - 确保开始按钮可用)
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading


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
        
        # 模态对话框
        self.transient(parent)
        self.grab_set()
    
    def _setup_window(self):
        """设置窗口属性"""
        self.title("扫描硬链接")
        self.geometry("600x450")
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
        # 主容器
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill='both', expand=True)
        
        # 配置区域
        config_frame = ttk.LabelFrame(main_frame, text="扫描配置", padding="10")
        config_frame.pack(fill='x', pady=(0, 15))
        
        # 扫描路径
        ttk.Label(config_frame, text="扫描路径:").grid(row=0, column=0, sticky='e', padx=5, pady=5)
        self.path_entry = ttk.Entry(config_frame, width=40)
        self.path_entry.insert(0, self.scan_path)
        self.path_entry.grid(row=0, column=1, sticky='ew', padx=5, pady=5)
        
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
        self.status_label = ttk.Label(progress_frame, text="准备就绪")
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
        
        self.log_text = tk.Text(log_frame, height=8, state='disabled',
                               yscrollcommand=scrollbar.set,
                               font=('Consolas', 9))
        self.log_text.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.log_text.yview)
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x')
        
        self.start_btn = ttk.Button(button_frame, text="开始扫描",
                                    command=self._start_scan, width=12)
        self.start_btn.pack(side='left', padx=(0, 5))
        
        self.cancel_btn = ttk.Button(button_frame, text="取消",
                                     command=self._cancel, width=12)
        self.cancel_btn.pack(side='left')
        self.cancel_btn.state(['disabled'])
        
        self.close_btn = ttk.Button(button_frame, text="关闭",
                                    command=self.destroy, width=12)
        self.close_btn.pack(side='right')
        
        # 绑定关闭事件
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _browse_output(self):
        """浏览输出路径"""
        current_path = self.output_entry.get()
        
        # 简单的输入对话框
        new_path = tk.simpledialog.askstring(
            "输出路径",
            "请输入远程服务器上的CSV文件路径:",
            initialvalue=current_path,
            parent=self
        )
        
        if new_path:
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
        # 验证输入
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
        self.start_btn.state(['disabled'])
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
            # 进度回调
            def progress_callback(current, total, current_file):
                self.after(0, lambda: self.detail_label.config(
                    text=f"正在处理: {current}/{total} - {current_file}"
                ))
            
            # 执行扫描
            success, result, error = self.detector.scan_directory(
                scan_path,
                min_size_mb=min_size,
                progress_callback=progress_callback
            )
            
            if success:
                self.scan_result = result
                
                # 导出CSV
                success_export, message = self.detector.export_scan_to_csv(result, output_path)
                
                if success_export:
                    self.after(0, lambda: self._scan_completed(result))
                else:
                    self.after(0, lambda: self._scan_failed(f"导出CSV失败: {message}"))
            else:
                self.after(0, lambda: self._scan_failed(error))
                
        except Exception as e:
            self.after(0, lambda: self._scan_failed(str(e)))
    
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
        
        # 更新按钮状态
        self.cancel_btn.state(['disabled'])
        self.close_btn.state(['!disabled'])
        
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
        
        # 恢复UI状态
        self.start_btn.state(['!disabled'])
        self.cancel_btn.state(['disabled'])
        self.close_btn.state(['!disabled'])
        
        for widget in [self.path_entry, self.size_entry, self.output_entry]:
            widget.config(state='normal')
        
        messagebox.showerror("扫描失败", f"扫描失败:\n{error}", parent=self)
    
    def _cancel(self):
        """取消扫描"""
        if self.is_scanning:
            # 注意:线程无法强制终止,只能等待完成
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