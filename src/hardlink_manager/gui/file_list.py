"""
File list component with checkboxes
"""

import tkinter as tk
from tkinter import ttk
from ..utils.formatter import Formatter
from ..utils.icon_provider import IconProvider
from ..utils.async_worker import AsyncWorker


class FileList(ttk.Frame):
    """文件列表组件"""
    
    def __init__(self, parent, file_manager, cache_manager=None, logger=None,
                 on_double_click=None, on_selection_change=None):
        """
        初始化文件列表
        
        Args:
            parent: 父容器
            file_manager: 文件管理器
            cache_manager: 缓存管理器
            logger: 日志记录器
            on_double_click: 双击回调
            on_selection_change: 选择变更回调
        """
        super().__init__(parent)
        
        self.file_manager = file_manager
        self.cache = cache_manager
        self.logger = logger
        self.on_double_click = on_double_click
        self.on_selection_change = on_selection_change
        
        self.current_path = ""
        self.file_data = []
        self.checked_items = set()
        self.last_selected_index = -1
        self.sort_column = None
        self.sort_reverse = False
        
        self._create_widgets()
        self._setup_layout()
    
    def _create_widgets(self):
        """创建组件"""
        # 列定义（调整顺序：硬链接路径移到最后）
        columns = ('checkbox', 'name', 'size', 'nlink', 'inode', 'mtime', 'hardlink_paths')
        
        self.tree = ttk.Treeview(self, columns=columns, show='tree headings',
                                selectmode='extended')
        
        # 设置列宽和标题（禁用自动拉伸）
        self.tree.column('#0', width=0, stretch=False)
        self.tree.column('checkbox', width=40, anchor='center', stretch=False)
        self.tree.column('name', width=280, anchor='w', stretch=False)
        self.tree.column('size', width=100, anchor='e', stretch=False)
        self.tree.column('nlink', width=70, anchor='center', stretch=False)
        self.tree.column('inode', width=100, anchor='e', stretch=False)
        self.tree.column('mtime', width=160, anchor='center', stretch=False)
        self.tree.column('hardlink_paths', width=180, anchor='w', stretch=True)  # 最后一列允许拉伸
        
        self.tree.heading('checkbox', text='☑️', command=self._toggle_select_all)
        self.tree.heading('name', text='名称', command=lambda: self._sort_by_column('name'))
        self.tree.heading('size', text='大小(M)', command=lambda: self._sort_by_column('size'))
        self.tree.heading('nlink', text='链接数', command=lambda: self._sort_by_column('nlink'))
        self.tree.heading('inode', text='inode', command=lambda: self._sort_by_column('inode'))
        self.tree.heading('mtime', text='修改时间', command=lambda: self._sort_by_column('mtime'))
        self.tree.heading('hardlink_paths', text='硬链接路径')
        
        # 滚动条
        self.scrollbar_y = ttk.Scrollbar(self, orient='vertical',
                                        command=self.tree.yview)
        self.scrollbar_x = ttk.Scrollbar(self, orient='horizontal',
                                        command=self.tree.xview)
        self.tree.config(yscrollcommand=self.scrollbar_y.set,
                        xscrollcommand=self.scrollbar_x.set)
        
        # 绑定事件
        self.tree.bind('<Double-Button-1>', self._on_double_click)
        self.tree.bind('<Button-1>', self._on_click)
        self.tree.bind('<Control-Button-1>', self._on_ctrl_click)
        self.tree.bind('<Shift-Button-1>', self._on_shift_click)
        self.tree.bind('<space>', self._on_space)
        self.tree.bind('<<TreeviewSelect>>', self._on_selection_change)
        self.tree.bind('<Button-3>', self._on_right_click)  # 右键菜单
        
        # 右键菜单（稍后设置）
        self.context_menu = None
    
    def _setup_layout(self):
        """布局组件（最简单方式）"""
        # 水平滚动条在底部
        self.scrollbar_x.pack(side='bottom', fill='x')
        
        # 垂直滚动条在右侧
        self.scrollbar_y.pack(side='right', fill='y')
        
        # 树形控件填充剩余空间
        self.tree.pack(side='left', fill='both', expand=True)
    
    def load_directory(self, path: str):
        """
        加载目录内容（同步方式，简单可靠）
        
        Args:
            path: 目录路径
        """
        self.current_path = path
        
        # 清空列表
        self.tree.delete(*self.tree.get_children())
        self.file_data.clear()
        self.checked_items.clear()
        
        # 显示加载提示
        loading_id = self.tree.insert('', 'end', values=(
            '', '⏳ 正在加载...', '', '', '', '', ''
        ))
        self.update()
        
        # 直接同步加载
        success, file_list, error = self.file_manager.list_directory(path)
        
        # 删除加载提示
        self.tree.delete(loading_id)
        
        if success:
            self._display_file_list(file_list)
            
            if self.logger:
                file_count = len([f for f in file_list if f['type'] == 'file'])
                folder_count = len([f for f in file_list if f['type'] == 'directory'])
                self.logger.success(f"已加载 {file_count} 个文件, {folder_count} 个文件夹")
        else:
            if self.logger:
                self.logger.error(f"加载目录失败: {error}")
            self.tree.insert('', 'end', values=(
                '', f'❌ 加载失败: {error}', '', '', '', '', ''
            ))
    
    def _display_file_list(self, file_list: list):
        """显示文件列表（排除系统文件夹）"""
        # 过滤掉系统文件夹
        filtered_list = []
        for file_info in file_list:
            # 排除包含 @ 或 # 的文件夹
            if '@' not in file_info['name'] and '#' not in file_info['name']:
                filtered_list.append(file_info)
        
        # 排序：文件夹在前
        filtered_list.sort(key=lambda x: (x['type'] != 'directory', x['name'].lower()))
        
        # 添加到列表
        for file_info in filtered_list:
            self._add_file_item(file_info)
    
    def _add_file_item(self, file_info: dict):
        """添加文件项"""
        # 图标
        icon = IconProvider.get_file_icon(file_info['type'])
        name_with_icon = f"{icon} {file_info['name']}"
        
        # 大小
        if file_info['type'] == 'directory':
            size_str = '-'
        else:
            size_str = Formatter.format_size_mb(file_info['size'])
        
        # 硬链接数
        if file_info['type'] == 'directory':
            nlink_str = '-'
        else:
            nlink_str = str(file_info['nlink'])
        
        # 硬链接路径（优化：默认不显示，只显示提示）
        hardlink_paths_str = ''
        if file_info['type'] == 'file' and file_info['nlink'] > 1:
            hardlink_paths_str = '(双击查看)'  # 提示用户双击查看
        
        # inode
        inode_str = str(file_info['inode']) if file_info['inode'] else '-'
        
        # 修改时间
        mtime_str = file_info['mtime']
        
        # 插入行（调整列顺序）
        item_id = self.tree.insert('', 'end', values=(
            '☐',  # checkbox
            name_with_icon,
            size_str,
            nlink_str,
            inode_str,
            mtime_str,
            hardlink_paths_str  # 移到最后
        ))
        
        # 保存完整数据
        self.file_data.append({
            'item_id': item_id,
            'info': file_info,
        })
    
    def _on_double_click(self, event):
        """双击事件"""
        # 获取点击的项
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        
        # 查找文件信息
        file_info = self._get_file_info_by_id(item_id)
        if not file_info:
            return
        
        if self.on_double_click:
            self.on_double_click(file_info)
    
    def _on_click(self, event):
        """单击事件"""
        # 检查是否点击checkbox列
        region = self.tree.identify_region(event.x, event.y)
        if region != 'cell':
            return
        
        column = self.tree.identify_column(event.x)
        if column == '#1':  # checkbox列
            item_id = self.tree.identify_row(event.y)
            if item_id:
                self._toggle_checkbox(item_id)
    
    def _on_ctrl_click(self, event):
        """Ctrl+单击事件"""
        item_id = self.tree.identify_row(event.y)
        if item_id:
            # 切换选中状态
            if item_id in self.tree.selection():
                self.tree.selection_remove(item_id)
            else:
                self.tree.selection_add(item_id)
    
    def _on_shift_click(self, event):
        """Shift+单击事件"""
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        
        # 获取所有项
        all_items = self.tree.get_children()
        if not all_items:
            return
        
        # 当前项的索引
        try:
            current_index = all_items.index(item_id)
        except ValueError:
            return
        
        # 上次选中的索引
        if self.last_selected_index < 0:
            self.last_selected_index = current_index
        
        # 选择范围
        start_index = min(self.last_selected_index, current_index)
        end_index = max(self.last_selected_index, current_index)
        
        # 选中范围内的所有项
        self.tree.selection_set(all_items[start_index:end_index + 1])
    
    def _on_space(self, event):
        """空格键事件"""
        selection = self.tree.selection()
        if selection:
            for item_id in selection:
                self._toggle_checkbox(item_id)
    
    def _on_selection_change(self, event):
        """选择变更事件"""
        selection = self.tree.selection()
        if selection and len(selection) == 1:
            all_items = self.tree.get_children()
            try:
                self.last_selected_index = all_items.index(selection[0])
            except ValueError:
                pass
        
        if self.on_selection_change:
            self.on_selection_change(self.get_selected_files())
    
    def _on_right_click(self, event):
        """右键菜单"""
        # 获取点击的项
        item_id = self.tree.identify_row(event.y)
        
        if item_id:
            # 如果点击的项未被选中，则选中它
            if item_id not in self.tree.selection():
                self.tree.selection_set(item_id)
        
        # 显示右键菜单
        if self.context_menu:
            self.context_menu.show(event)
    
    def _toggle_checkbox(self, item_id: str):
        """切换复选框状态"""
        if item_id in self.checked_items:
            self.checked_items.remove(item_id)
            values = list(self.tree.item(item_id, 'values'))
            values[0] = '☐'
            self.tree.item(item_id, values=values)
        else:
            self.checked_items.add(item_id)
            values = list(self.tree.item(item_id, 'values'))
            values[0] = '☑'
            self.tree.item(item_id, values=values)
    
    def _get_file_info_by_id(self, item_id: str) -> dict:
        """根据item_id获取文件信息"""
        for data in self.file_data:
            if data['item_id'] == item_id:
                return data['info']
        return None
    
    def get_checked_files(self) -> list:
        """获取勾选的文件列表"""
        checked_files = []
        for item_id in self.checked_items:
            file_info = self._get_file_info_by_id(item_id)
            if file_info:
                checked_files.append(file_info)
        return checked_files
    
    def get_selected_files(self) -> list:
        """获取选中的文件列表（非checkbox）"""
        selected_files = []
        selection = self.tree.selection()
        for item_id in selection:
            file_info = self._get_file_info_by_id(item_id)
            if file_info:
                selected_files.append(file_info)
        return selected_files
    
    def _sort_by_column(self, col: str):
        """按列排序"""
        # 暂时简单实现，后续可优化
        pass
    
    def _toggle_select_all(self):
        """点击标题栏复选框，全选/取消全选"""
        if len(self.checked_items) == len(self.file_data):
            # 当前全选，则取消全选
            for data in self.file_data:
                item_id = data['item_id']
                if item_id in self.checked_items:
                    self.checked_items.remove(item_id)
                    values = list(self.tree.item(item_id, 'values'))
                    values[0] = '☐'
                    self.tree.item(item_id, values=values)
        else:
            # 不是全选，则全选
            for data in self.file_data:
                item_id = data['item_id']
                if item_id not in self.checked_items:
                    self.checked_items.add(item_id)
                    values = list(self.tree.item(item_id, 'values'))
                    values[0] = '☑'
                    self.tree.item(item_id, values=values)
    
    def _on_right_click(self, event):
        """右键菜单"""
        # 获取点击的项
        item_id = self.tree.identify_row(event.y)
        
        if item_id:
            # 如果点击的项未被选中，则选中它
            if item_id not in self.tree.selection():
                self.tree.selection_set(item_id)
        
        # 显示右键菜单
        if self.context_menu:
            self.context_menu.show(event)
    
    def set_context_menu(self, context_menu):
        """
        设置右键菜单
        
        Args:
            context_menu: ContextMenu实例
        """
        self.context_menu = context_menu
    
    def select_all(self):
        """全选"""
        all_items = self.tree.get_children()
        self.tree.selection_set(all_items)
    
    def get_all_files(self) -> list:
        """获取所有文件列表"""
        return [data['info'] for data in self.file_data]
    
    def refresh(self):
        """刷新当前目录"""
        if self.current_path:
            self.load_directory(self.current_path)