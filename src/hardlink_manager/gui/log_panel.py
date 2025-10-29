"""
Log panel component (混合布局 Grid + Pack 修复版)
"""

import tkinter as tk
from tkinter import ttk
from ..utils.icon_provider import IconProvider
import time


class LogPanel(ttk.Frame):
    """日志面板组件"""
    
    def __init__(self, parent, logger, min_height=60):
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
        
        # 移除所有内部 self.after() 调用
        # 启动将由 MainWindow 通过 start_log_operations() 控制

    def start_log_operations(self):
        """
        供 MainWindow 调用的公共方法，启动日志注册和初始加载。
        """
        self.logger.register_callback(self._on_new_log)
        self._load_existing_logs_and_add_initial()

    def _load_existing_logs_and_add_initial(self):
        """内部方法：加载已有日志并添加初始日志 (同步写入)"""
        try:
            existing_logs = self.logger.get_all_logs()
            if existing_logs:
                for log_entry in existing_logs:
                    self._display_log(log_entry)
            
            if not existing_logs:
                # 构造并同步写入第一条日志
                timestamp = time.strftime('%H:%M:%S')
                initial_entry = {
                    'time': timestamp,
                    'level': 'INFO',
                    'message': "程序已启动,日志系统就绪"
                }
                self._display_log(initial_entry) 
                
                try:
                    with self.logger.lock:
                        self.logger.logs.append(initial_entry)
                except AttributeError:
                    pass 
                
        except Exception as e:
            print(f"LogPanel 初始日志加载失败: {e}")
            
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
        
        # 文本框和滚动条的容器 (FIX: 恢复 text_container)
        self.text_container = ttk.Frame(self, height=self.current_height)
        
        # 日志文本框 (FIX: 移除 height 属性，由容器控制)
        self.log_text = tk.Text(self.text_container, wrap='none',
                               font=('Consolas', 9))
        
        # 滚动条
        self.scrollbar_y = ttk.Scrollbar(self.text_container, orient='vertical',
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
        """配置不同级别的日志颜色和字体 (恢复原始主题配色)"""
        
        # 1. 定义颜色 (FIX: 恢复您最初的配色方案)
        if theme_name == 'dark':
            colors = {
                'INFO': '#CCCCCC',
                'SUCCESS': '#4EC9B0',
                'WARNING': '#FFCC00',
                'ERROR': '#F48771',
            }
        else:
            colors = {
                'INFO': '#000000',    # 浅色主题的 INFO 使用黑色
                'SUCCESS': '#008000',
                'WARNING': '#FFA500',
                'ERROR': '#FF0000',
            }
        
        # 2. 定义字体 (保持不变，确保字体稳定)
        default_font_tuple = ('Consolas', 9)
        
        # 3. 配置标签 (保持不变，确保粗体和颜色生效)
        for level, color in colors.items():
            self.log_text.tag_config(level, 
                                     foreground=color, 
                                     font=default_font_tuple)
            
            # 针对重要级别 (SUCCESS/ERROR) 添加粗体样式
            if level in ['SUCCESS', 'ERROR']:
                 bold_font_tuple = (default_font_tuple[0], default_font_tuple[1], 'bold')
                 self.log_text.tag_config(level, font=bold_font_tuple)
    
    def _setup_layout(self):
        """布局组件 (FIX: 切换到 Grid 混合布局)"""
        
        # 配置 LogPanel 自身的 Grid 权重
        self.grid_rowconfigure(1, weight=1)    # Row 1 (text_container) 可垂直扩展
        self.grid_columnconfigure(0, weight=1) # Column 0 (text_container) 可水平扩展
        
        # Row 0: Header (Header 内部仍使用 pack)
        self.header.grid(row=0, column=0, sticky='ew', padx=5, pady=2)
        self.title_label.pack(side='left')
        self.toggle_btn.pack(side='right', padx=2)
        self.clear_btn.pack(side='right', padx=2)
        
        # Row 1: text_container (使用 Grid 布局)
        self.text_container.grid(row=1, column=0, sticky='nsew', padx=5, pady=0)
        # 关键：在 Grid 布局的容器上使用 pack_propagate(False) 来启用拖拽调整高度
        self.text_container.pack_propagate(False) 
        
        # Row 2: Horizontal Scrollbar (使用 Grid 布局)
        self.scrollbar_x.grid(row=2, column=0, sticky='ew', padx=5, pady=5)
        
        # 将 log_text 和 scrollbar_y *pack* 到 text_container 内部
        self.log_text.pack(in_=self.text_container, side='left', fill='both', expand=True)
        self.scrollbar_y.pack(in_=self.text_container, side='right', fill='y')
        
        # 立即更新几何体
        self.update()

    def _start_drag(self, event):
        """开始拖动 (Pack 逻辑)"""
        self.is_dragging = True
        self.drag_start_y = event.y_root
        # 拖动逻辑现在可以正确地作用于 text_container
        self.drag_start_height = self.text_container.winfo_height() 
    
    def _on_drag(self, event):
        """拖动中 (Pack 逻辑)"""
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
        # 拖动逻辑现在可以正确地作用于 text_container
        self.text_container.config(height=self.current_height)
    
    def _end_drag(self, event):
        """结束拖动 (Pack 逻辑)"""
        self.is_dragging = False
    
    def _on_new_log(self, log_entry: dict):
        """新日志回调 (异步)"""
        try:
            self.after(0, lambda: self._display_log(log_entry))
        except Exception as e:
            print(f"日志回调错误: {e}")
    
    def _display_log(self, log_entry: dict):
        """显示日志 (安全同步版)"""
        if self.is_collapsed:
            return
        
        try:
            # FIX: 恢复 IconProvider (因为现在渲染稳定了)
            try:
                icon = IconProvider.get_log_icon(log_entry['level'])
            except:
                icon = log_entry['level'] # 安全回退

            log_line = f"[{log_entry['time']}] {icon} {log_entry['message']}\n"
            
            # 1. 插入日志：保证状态切换
            self.log_text.config(state='normal')
            
            # 2. 写入内容
            self.log_text.insert('end', log_line, log_entry['level']) 
            
            # 3. 强制几何体刷新
            self.log_text.update_idletasks()
            
            # 4. 锁定状态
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
        """折叠/展开日志区域 (FIX: 适配 Grid 布局)"""
        if self.is_collapsed:
            # 展开: 重新将 text_container 和 scrollbar_x 添加到 Grid
            self.text_container.grid(row=1, column=0, sticky='nsew', padx=5, pady=0)
            self.scrollbar_x.grid(row=2, column=0, sticky='ew', padx=5, pady=5)
            self.toggle_btn.config(text="▼")
            self.is_collapsed = False
        else:
            # 折叠: 从 Grid 中移除
            self.text_container.grid_remove()
            self.scrollbar_x.grid_remove()
            self.toggle_btn.config(text="▲")
            self.is_collapsed = True
            
    # --- 其他方法保持不变 ---
    def _show_context_menu(self, event):
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()
    
    def _copy_selected(self):
        try:
            selected_text = self.log_text.get('sel.first', 'sel.last')
            self.clipboard_clear()
            self.clipboard_append(selected_text)
        except tk.TclError:
            pass
    
    def _select_all(self):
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