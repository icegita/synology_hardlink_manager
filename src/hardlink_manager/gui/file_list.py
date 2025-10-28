"""
File list component (终极修复版 - 解决列宽反弹问题)
"""

import tkinter as tk
from tkinter import ttk
from ..utils.formatter import Formatter
from ..utils.icon_provider import IconProvider


class FileList(ttk.Frame):
    """文件列表组件"""
    
    def __init__(self, parent, file_manager, hardlink_detector, cache_manager=None, 
                 logger=None, on_double_click=None, on_selection_change=None):
        super().__init__(parent)
        
        self.file_manager = file_manager
        self.hardlink_detector = hardlink_detector
        self.cache = cache_manager
        self.logger = logger
        self.on_double_click = on_double_click
        self.on_selection_change = on_selection_change
        
        self.current_path = ""
        self.file_data = []
        self.checked_items = set()
        self.last_selected_index = -1
        self.sort_column = 'name'
        self.sort_reverse = False
        
        self._create_widgets()
        self._setup_layout()
    
    def _create_widgets(self):
        """创建组件"""
        columns = ('checkbox', 'name', 'size', 'nlink', 'inode', 'mtime', 'hardlink_paths')
        
        self.tree = ttk.Treeview(self, columns=columns, show='tree headings',
                                selectmode='extended')
        
        # 关键修复: 使用固定的像素宽度,禁止自动拉伸
        self.tree.column('#0', width=0, stretch=False)
        self.tree.column('checkbox', width=24, minwidth=24,stretch=False)
        self.tree.column('name', width=400, minwidth=150, stretch=False)
        self.tree.column('size', width=100, minwidth=80, stretch=False)
        self.tree.column('nlink', width=70, minwidth=60, stretch=False)
        self.tree.column('inode', width=60, minwidth=60, stretch=False)
        self.tree.column('mtime', width=160, minwidth=120, stretch=False)
        # 最后一列设置较大的固定宽度,不自动拉伸
        self.tree.column('hardlink_paths', width=490, minwidth=200, stretch=False)
        
        # 设置列标题
        self.tree.heading('checkbox', text='☑️', command=self._toggle_select_all)
        self.tree.heading('name', text='名称 ▲', command=lambda: self._sort_by_column('name'))
        self.tree.heading('size', text='大小(M)', command=lambda: self._sort_by_column('size'))
        self.tree.heading('nlink', text='链接数', command=lambda: self._sort_by_column('nlink'))
        self.tree.heading('inode', text='inode', command=lambda: self._sort_by_column('inode'))
        self.tree.heading('mtime', text='修改时间', command=lambda: self._sort_by_column('mtime'))
        self.tree.heading('hardlink_paths', text='硬链接路径')
        
        # 滚动条
        self.scrollbar_y = ttk.Scrollbar(self, orient='vertical', command=self.tree.yview)
        self.scrollbar_x = ttk.Scrollbar(self, orient='horizontal', command=self.tree.xview)
        self.tree.config(yscrollcommand=self.scrollbar_y.set, xscrollcommand=self.scrollbar_x.set)
        
        # 绑定事件
        self.tree.bind('<Double-Button-1>', self._on_double_click)
        self.tree.bind('<Button-1>', self._on_click)
        self.tree.bind('<Control-Button-1>', self._on_ctrl_click)
        self.tree.bind('<Shift-Button-1>', self._on_shift_click)
        self.tree.bind('<space>', self._on_space)
        self.tree.bind('<<TreeviewSelect>>', self._on_selection_change_event)
        self.tree.bind('<Button-3>', self._on_right_click)
        
        # 阻止列宽度自动调整
        self.tree.bind('<Configure>', self._on_configure)
        
        self.context_menu = None
    
    def _on_configure(self, event):
        """窗口大小改变时,阻止列宽自动调整"""
        # 不做任何操作,保持列宽固定
        pass
    
    def _setup_layout(self):
        """布局组件"""
        self.scrollbar_x.pack(side='bottom', fill='x')
        self.scrollbar_y.pack(side='right', fill='y')
        self.tree.pack(side='left', fill='both', expand=True)
    
    def load_directory(self, path: str):
        """加载目录内容"""
        self.current_path = path
        
        self.tree.delete(*self.tree.get_children())
        self.file_data.clear()
        self.checked_items.clear()
        
        loading_id = self.tree.insert('', 'end', values=('', '⏳ 正在加载...', '', '', '', '', ''))
        self.update()
        
        success, file_list, error = self.file_manager.list_directory(path)
        
        self.tree.delete(loading_id)
        
        if success:
            self._display_file_list(file_list)
        else:
            if self.logger:
                self.logger.error(f"加载失败: {error}")
            self.tree.insert('', 'end', values=('', f'❌ 加载失败: {error}', '', '', '', '', ''))
    
    def _display_file_list(self, file_list: list):
        """显示文件列表"""
        filtered_list = [f for f in file_list if '@' not in f['name'] and '#' not in f['name']]
        filtered_list.sort(key=lambda x: (x['type'] != 'directory', x['name'].lower()))
        
        for file_info in filtered_list:
            self._add_file_item(file_info)
    
    def _add_file_item(self, file_info: dict):
        """添加文件项"""
        icon = IconProvider.get_file_icon(file_info['type'])
        name_with_icon = f"{icon} {file_info['name']}"
        
        if file_info['type'] == 'directory':
            size_str = '-'
            nlink_str = '-'
            hardlink_str = ''
        else:
            size_str = Formatter.format_size_mb(file_info['size'])
            nlink_str = str(file_info['nlink'])
            
            nlink = file_info['nlink']
            if nlink == 1:
                hardlink_str = ''
            elif nlink == 2:
                hardlink_str = '(双击获取)'
            else:
                hardlink_str = '(双击获取)'
        
        inode_str = str(file_info['inode']) if file_info['inode'] else '-'
        mtime_str = file_info['mtime']
        
        item_id = self.tree.insert('', 'end', values=(
            '☐', name_with_icon, size_str, nlink_str, inode_str, mtime_str, hardlink_str
        ))
        
        self.file_data.append({'item_id': item_id, 'info': file_info, 'hardlink_paths': []})
    
    def _sort_by_column(self, col: str):
        """按列排序"""
        try:
            if self.sort_column == col:
                self.sort_reverse = not self.sort_reverse
            else:
                self.sort_column = col
                self.sort_reverse = False
            
            for column in ['name', 'size', 'nlink', 'inode', 'mtime']:
                if column == col:
                    indicator = ' ▼' if self.sort_reverse else ' ▲'
                    self.tree.heading(column, text=self._get_column_title(column) + indicator)
                else:
                    self.tree.heading(column, text=self._get_column_title(column))
            
            if col == 'name':
                key_func = lambda x: x['info']['name'].lower()
            elif col == 'size':
                key_func = lambda x: x['info'].get('size', 0)
            elif col == 'nlink':
                key_func = lambda x: x['info'].get('nlink', 0)
            elif col == 'inode':
                key_func = lambda x: x['info'].get('inode', 0)
            elif col == 'mtime':
                key_func = lambda x: x['info'].get('mtime', '')
            else:
                return
            
            folders = [x for x in self.file_data if x['info']['type'] == 'directory']
            files = [x for x in self.file_data if x['info']['type'] == 'file']
            
            try:
                folders.sort(key=key_func, reverse=self.sort_reverse)
                files.sort(key=key_func, reverse=self.sort_reverse)
            except Exception as e:
                if self.logger:
                    self.logger.error(f"排序失败: {str(e)}")
                return
            
            sorted_data = folders + files
            
            items_data = []
            for data in sorted_data:
                item_id = data['item_id']
                values = self.tree.item(item_id, 'values')
                items_data.append((data, values))
            
            for item_id in self.tree.get_children():
                self.tree.delete(item_id)
            
            self.file_data = []
            for data, values in items_data:
                new_item_id = self.tree.insert('', 'end', values=values)
                new_data = {
                    'item_id': new_item_id,
                    'info': data['info'],
                    'hardlink_paths': data.get('hardlink_paths', [])
                }
                self.file_data.append(new_data)
            
            self.checked_items.clear()
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"排序异常: {str(e)}")
    
    def _get_column_title(self, col: str) -> str:
        """获取列标题"""
        titles = {
            'name': '名称',
            'size': '大小(M)',
            'nlink': '链接数',
            'inode': 'inode',
            'mtime': '修改时间'
        }
        return titles.get(col, col)
    
    def _on_double_click(self, event):
        """双击事件"""
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        
        file_info = self._get_file_info_by_id(item_id)
        if not file_info:
            return
        
        if file_info['type'] == 'directory':
            if self.on_double_click:
                self.on_double_click(file_info)
            return
        
        if file_info['nlink'] > 1:
            if self.logger:
                self.logger.info(f"双击获取硬链接: {file_info['name']}")
            
            self._fetch_hardlink_paths(item_id, file_info)
    
    def _fetch_hardlink_paths(self, item_id: str, file_info: dict):
        """获取硬链接路径"""
        success, paths, error = self.hardlink_detector.find_all_hardlinks(file_info['path'])
        
        if success and paths:
            for data in self.file_data:
                if data['item_id'] == item_id:
                    data['hardlink_paths'] = paths
                    break
            
            values = list(self.tree.item(item_id, 'values'))
            
            other_paths = [p for p in paths if p != file_info['path']]
            
            if len(other_paths) == 0:
                values[6] = ''
            elif len(other_paths) == 1:
                values[6] = other_paths[0]
            else:
                values[6] = f'存在{len(other_paths)}条硬链接路径,右键查看详情'
            
            self.tree.item(item_id, values=values)
            
            if self.logger:
                self.logger.success(f"已获取 {len(other_paths)} 条其他硬链接路径")
    
    def _on_click(self, event):
        """单击事件"""
        region = self.tree.identify_region(event.x, event.y)
        
        # ← 新增: 点击空白处,取消选中
        if region == 'nothing':
            self.tree.selection_remove(self.tree.selection())
            return
        # ← 新增结束
        
        if region != 'cell':
            return
        
        column = self.tree.identify_column(event.x)
        if column == '#1':
            item_id = self.tree.identify_row(event.y)
            if item_id:
                self._toggle_checkbox(item_id)
    
    def _on_ctrl_click(self, event):
        """Ctrl+单击"""
        item_id = self.tree.identify_row(event.y)
        if item_id:
            if item_id in self.tree.selection():
                self.tree.selection_remove(item_id)
            else:
                self.tree.selection_add(item_id)
    
    def _on_shift_click(self, event):
        """Shift+单击"""
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        
        all_items = self.tree.get_children()
        if not all_items:
            return
        
        try:
            current_index = all_items.index(item_id)
        except ValueError:
            return
        
        if self.last_selected_index < 0:
            self.last_selected_index = current_index
        
        start_index = min(self.last_selected_index, current_index)
        end_index = max(self.last_selected_index, current_index)
        
        self.tree.selection_set(all_items[start_index:end_index + 1])
    
    def _on_space(self, event):
        """空格键"""
        selection = self.tree.selection()
        if selection:
            for item_id in selection:
                self._toggle_checkbox(item_id)
    
    def _on_selection_change_event(self, event):
        """选择变更"""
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
        item_id = self.tree.identify_row(event.y)
        
        if item_id:
            if item_id not in self.tree.selection():
                self.tree.selection_set(item_id)
        
        if self.context_menu:
            self.context_menu.show(event)
    
    def _toggle_checkbox(self, item_id: str):
        """切换复选框"""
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
    
    def _toggle_select_all(self):
        """全选/取消全选"""
        if len(self.checked_items) == len(self.file_data):
            for data in self.file_data:
                item_id = data['item_id']
                if item_id in self.checked_items:
                    self.checked_items.remove(item_id)
                    values = list(self.tree.item(item_id, 'values'))
                    values[0] = '☐'
                    self.tree.item(item_id, values=values)
        else:
            for data in self.file_data:
                item_id = data['item_id']
                if item_id not in self.checked_items:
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
    
    def _get_data_by_id(self, item_id: str) -> dict:
        """根据item_id获取完整数据"""
        for data in self.file_data:
            if data['item_id'] == item_id:
                return data
        return None
    
    def has_hardlink_paths(self, item_id: str) -> bool:
        """检查是否已获取硬链接路径"""
        data = self._get_data_by_id(item_id)
        if data:
            return len(data.get('hardlink_paths', [])) > 0
        return False
    
    def get_hardlink_paths(self, item_id: str) -> list:
        """获取硬链接路径"""
        data = self._get_data_by_id(item_id)
        if data:
            return data.get('hardlink_paths', [])
        return []
    
    def get_checked_files(self) -> list:
        """获取勾选的文件"""
        checked_files = []
        for item_id in self.checked_items:
            file_info = self._get_file_info_by_id(item_id)
            if file_info:
                checked_files.append(file_info)
        return checked_files
    
    def get_selected_files(self) -> list:
        """获取选中的文件"""
        selected_files = []
        selection = self.tree.selection()
        for item_id in selection:
            file_info = self._get_file_info_by_id(item_id)
            if file_info:
                selected_files.append(file_info)
        return selected_files
    
    def get_selected_items(self) -> list:
        """获取选中的item_id列表"""
        return list(self.tree.selection())
    
    def set_context_menu(self, context_menu):
        """设置右键菜单"""
        self.context_menu = context_menu
    
    def select_all(self):
        """全选"""
        all_items = self.tree.get_children()
        self.tree.selection_set(all_items)
    
    def get_all_files(self) -> list:
        """获取所有文件"""
        return [data['info'] for data in self.file_data]
    
    def refresh(self):
        """刷新当前目录"""
        if self.current_path:
            self.load_directory(self.current_path)