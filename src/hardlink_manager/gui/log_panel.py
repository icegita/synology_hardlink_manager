"""
Log panel component (日志显示修复版)
"""

import tkinter as tk
from tkinter import ttk
from ..utils.icon_provider import IconProvider


class LogPanel(ttk.Frame):
    """日志面板组件"""
    
    def __init__(self, parent, logger, min_height=60):
        """
        初始化日志面板
        
        Args:
            parent: 父容器
            logger: 日志管理器
            min_height: 最小高度(像素)
        """
        super().__init__(parent)
        
        self.logger = logger
        self.is_collapsed = False
        self.auto_scroll = True
        self.min_height = min_height
        self.current_height = 120
        
        # 拖动相关
        self.is_dragging = False
        self.drag_start_y = 0
        
        self._create_widgets()
        self._setup_layout()
        
        # 立即注册日志更新回调
        self.logger.register_callback(self._on_new_log)
        
        # 立即注册日志更新回调
        self.logger.register_callback(self._on_new_log)
        
        # ← 修改: 延迟加载已有日志
        self.after(100, self._load_existing_logs)
        
        # ← 修改: 添加初始日志
        self.after(200, self._add_initial_log)
    
    def _load_existing_logs(self):
        """加载已有的日志"""
        try:
            existing_logs = self.logger.get_all_logs()
            if existing_logs:
                for log_entry in existing_logs:
                    self._display_log(log_entry)
        except Exception as e:
            print(f"加载已有日志失败: {e}")

    def _add_initial_log(self):
        """添加初始日志"""
        if not self.logger.get_all_logs():
            self.logger.info("程序已启动,日志系统就绪")
    
    def _create_widgets(self):
        """创建组件"""
        # 标题栏(可拖动区域)
        self.header = ttk.Frame(self, cursor='sb_v_double_arrow')
        self.title_label = ttk.Label(self.header, text="📋 日志信息:")
        self.clear_btn = ttk.Button(self.header, text="清空",
                                    command=self._clear_logs, width=6)
        self.toggle_btn = ttk.Button(self.header, text="▼",
                                     command=self._toggle_collapse, width=3)
        
        # 绑定拖动事件到标题栏
        self.header.bind('<Button-1>', self._start_drag)
        self.header.bind('<B1-Motion>', self._on_drag)
        self.header.bind('<ButtonRelease-1>', self._end_drag)
        
        # 日志文本框
        self.log_text = tk.Text(self, height=6, wrap='none',
                               state='disabled', font=('Consolas', 9))
        
        # 滚动条
        self.scrollbar_y = ttk.Scrollbar(self, orient='vertical',
                                        command=self.log_text.yview)
        self.scrollbar_x = ttk.Scrollbar(self, orient='horizontal',
                                        command=self.log_text.xview)
        self.log_text.config(yscrollcommand=self.scrollbar_y.set,
                           xscrollcommand=self.scrollbar_x.set)
        
        # 配置标签颜色(默认浅色主题)
        self._configure_tags('light')
        
        # 右键菜单
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="复制", command=self._copy_selected)
        self.context_menu.add_command(label="全选", command=self._select_all)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="清空日志", command=self._clear_logs)
        
        self.log_text.bind('<Button-3>', self._show_context_menu)
    
    def _configure_tags(self, theme_name: str):
        """配置不同级别的日志颜色"""
        if theme_name == 'dark':
            colors = {
                'INFO': '#CCCCCC',
                'SUCCESS': '#4EC9B0',
                'WARNING': '#FFCC00',
                'ERROR': '#F48771',
            }
        else:
            colors = {
                'INFO': '#000000',
                'SUCCESS': '#008000',
                'WARNING': '#FFA500',
                'ERROR': '#FF0000',
            }
        
        for level, color in colors.items():
            self.log_text.tag_config(level, foreground=color)
    
    def _setup_layout(self):
        """布局组件"""
        # 标题栏
        self.header.pack(fill='x', padx=5, pady=2)
        self.title_label.pack(side='left')
        self.toggle_btn.pack(side='right', padx=2)
        self.clear_btn.pack(side='right', padx=2)
        
        # 文本框和滚动条的容器
        text_frame = ttk.Frame(self, height=self.current_height)
        text_frame.pack(fill='both', expand=True)
        text_frame.pack_propagate(False)
        
        self.text_container = text_frame
        
        self.log_text.pack(in_=text_frame, side='left', fill='both', expand=True)
        self.scrollbar_y.pack(in_=text_frame, side='right', fill='y')
        self.scrollbar_x.pack(side='bottom', fill='x')
    
    def _start_drag(self, event):
        """开始拖动"""
        self.is_dragging = True
        self.drag_start_y = event.y_root
        self.drag_start_height = self.current_height
    
    def _on_drag(self, event):
        """拖动中"""
        if not self.is_dragging or self.is_collapsed:
            return
        
        delta = self.drag_start_y - event.y_root
        new_height = self.drag_start_height + delta
        
        if new_height < self.min_height:
            new_height = self.min_height
        
        max_height = self.winfo_toplevel().winfo_height() * 0.6
        if new_height > max_height:
            new_height = max_height
        
        self.current_height = int(new_height)
        self.text_container.config(height=self.current_height)
    
    def _end_drag(self, event):
        """结束拖动"""
        self.is_dragging = False
    
    def _on_new_log(self, log_entry: dict):
        """新日志回调 - 使用after确保在主线程中执行"""
        try:
            # 使用after方法确保在主线程中更新GUI
            self.after(0, lambda: self._display_log(log_entry))
        except Exception as e:
            print(f"日志回调错误: {e}")
    
    def _display_log(self, log_entry: dict):
        """显示日志"""
        if self.is_collapsed:
            return
        
        try:
            # 格式化日志
            icon = IconProvider.get_log_icon(log_entry['level'])
            log_line = f"[{log_entry['time']}] {icon} {log_entry['message']}\n"
            
            # 插入日志
            self.log_text.config(state='normal')
            self.log_text.insert('end', log_line, log_entry['level'])
            self.log_text.config(state='disabled')
            
            # 自动滚动到底部
            if self.auto_scroll:
                self.log_text.see('end')
        except Exception as e:
            print(f"显示日志错误: {e}")
    
    def _clear_logs(self):
        """清空日志"""
        self.logger.clear()
        self.log_text.config(state='normal')
        self.log_text.delete('1.0', 'end')
        self.log_text.config(state='disabled')
    
    def _toggle_collapse(self):
        """折叠/展开日志区域"""
        if self.is_collapsed:
            # 展开
            self.text_container.pack(fill='both', expand=True)
            self.log_text.pack(in_=self.text_container, side='left', fill='both', expand=True)
            self.scrollbar_y.pack(in_=self.text_container, side='right', fill='y')
            self.scrollbar_x.pack(side='bottom', fill='x')
            
            self.toggle_btn.config(text="▼")
            self.is_collapsed = False
        else:
            # 折叠
            self.text_container.pack_forget()
            
            self.toggle_btn.config(text="▲")
            self.is_collapsed = True
    
    def _show_context_menu(self, event):
        """显示右键菜单"""
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()
    
    def _copy_selected(self):
        """复制选中的文本"""
        try:
            selected_text = self.log_text.get('sel.first', 'sel.last')
            self.clipboard_clear()
            self.clipboard_append(selected_text)
        except tk.TclError:
            pass
    
    def _select_all(self):
        """全选文本"""
        self.log_text.tag_add('sel', '1.0', 'end')
    
    def apply_theme(self, theme_name: str, theme_colors: dict):
        """应用主题"""
        self.log_text.config(
            bg=theme_colors['bg'],
            fg=theme_colors['fg'],
            insertbackground=theme_colors['fg']
        )
        
        self._configure_tags(theme_name)
    
    
    def set_auto_scroll(self, enabled: bool):
        """设置自动滚动"""
        self.auto_scroll = enabled