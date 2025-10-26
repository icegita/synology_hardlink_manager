"""
Log panel component
"""

import tkinter as tk
from tkinter import ttk
from ..utils.icon_provider import IconProvider


class LogPanel(ttk.Frame):
    """日志面板组件"""
    
    def __init__(self, parent, logger):
        """
        初始化日志面板
        
        Args:
            parent: 父容器
            logger: 日志管理器
        """
        super().__init__(parent)
        
        self.logger = logger
        self.is_collapsed = False
        self.auto_scroll = True
        
        self._create_widgets()
        self._setup_layout()
        
        # 注册日志更新回调
        self.logger.register_callback(self._on_new_log)
    
    def _create_widgets(self):
        """创建组件"""
        # 标题栏
        self.header = ttk.Frame(self)
        self.title_label = ttk.Label(self.header, text="📋 日志信息:")
        self.clear_btn = ttk.Button(self.header, text="清空",
                                    command=self._clear_logs, width=6)
        self.toggle_btn = ttk.Button(self.header, text="▼",
                                     command=self._toggle_collapse, width=3)
        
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
        
        # 配置标签颜色（默认浅色主题）
        self._configure_tags('light')
        
        # 右键菜单
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="复制", command=self._copy_selected)
        self.context_menu.add_command(label="全选", command=self._select_all)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="清空日志", command=self._clear_logs)
        
        self.log_text.bind('<Button-3>', self._show_context_menu)
    
    def _configure_tags(self, theme_name: str):
        """
        配置不同级别的日志颜色
        
        Args:
            theme_name: 主题名称
        """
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
        text_frame = ttk.Frame(self)
        text_frame.pack(fill='both', expand=True)
        
        self.log_text.pack(in_=text_frame, side='left', fill='both', expand=True)
        self.scrollbar_y.pack(in_=text_frame, side='right', fill='y')
        self.scrollbar_x.pack(side='bottom', fill='x')
    
    def _on_new_log(self, log_entry: dict):
        """
        新日志回调
        
        Args:
            log_entry: 日志条目字典
        """
        if self.is_collapsed:
            return
        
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
            text_frame = ttk.Frame(self)
            text_frame.pack(fill='both', expand=True)
            
            self.log_text.pack(in_=text_frame, side='left', fill='both', expand=True)
            self.scrollbar_y.pack(in_=text_frame, side='right', fill='y')
            self.scrollbar_x.pack(side='bottom', fill='x')
            
            self.toggle_btn.config(text="▼")
            self.is_collapsed = False
        else:
            # 折叠
            for widget in self.winfo_children():
                if widget != self.header:
                    widget.pack_forget()
            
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
        """
        应用主题
        
        Args:
            theme_name: 主题名称
            theme_colors: 主题颜色字典
        """
        self.log_text.config(
            bg=theme_colors['bg'],
            fg=theme_colors['fg'],
            insertbackground=theme_colors['fg']
        )
        
        self._configure_tags(theme_name)
    
    def set_auto_scroll(self, enabled: bool):
        """
        设置自动滚动
        
        Args:
            enabled: 是否启用自动滚动
        """
        self.auto_scroll = enabled