"""
Directory tree component
"""

import tkinter as tk
from tkinter import ttk
import os


class DirectoryTree(ttk.Frame):
    """目录树组件"""
    
    def __init__(self, parent, file_manager, logger=None, on_select=None):
        """
        初始化目录树
        
        Args:
            parent: 父容器
            file_manager: 文件管理器
            logger: 日志记录器
            on_select: 选择目录回调
        """
        super().__init__(parent)
        
        self.file_manager = file_manager
        self.logger = logger
        self.on_select = on_select
        
        self._create_widgets()
        self._setup_layout()
    
    def _create_widgets(self):
        """创建组件"""
        # 树形控件
        self.tree = ttk.Treeview(self, selectmode='browse', show='tree')
        
        # 滚动条
        self.scrollbar = ttk.Scrollbar(self, orient='vertical',
                                       command=self.tree.yview)
        self.tree.config(yscrollcommand=self.scrollbar.set)
        
        # 绑定事件
        self.tree.bind('<<TreeviewSelect>>', self._on_tree_select)
        self.tree.bind('<<TreeviewOpen>>', self._on_tree_open)
    
    def _setup_layout(self):
        """布局组件"""
        self.tree.pack(side='left', fill='both', expand=True)
        self.scrollbar.pack(side='right', fill='y')
    
    def load_root(self, root_path: str):
        """
        加载根目录
        
        Args:
            root_path: 根目录路径
        """
        # 清空树
        self.tree.delete(*self.tree.get_children())
        
        # 添加根节点
        root_name = root_path if root_path != '/' else '/'
        root_id = self.tree.insert('', 'end', text=f"📁 {root_name}",
                                   values=(root_path,), open=True)
        
        # 加载子目录
        self._load_children(root_id, root_path)
    
    def _load_children(self, parent_id: str, path: str):
        """
        加载子目录（排除系统文件夹）
        
        Args:
            parent_id: 父节点ID
            path: 目录路径
        """
        try:
            if self.logger:
                self.logger.info(f"正在加载子目录: {path}")
            
            # 获取目录内容
            success, file_list, error = self.file_manager.list_directory(path)
            
            if not success:
                if self.logger:
                    self.logger.error(f"加载目录失败: {error}")
                return
            
            # 只显示文件夹，并排除系统文件夹
            folders = []
            for f in file_list:
                if f['type'] == 'directory':
                    # 排除包含 @ 或 # 的系统文件夹
                    if '@' not in f['name'] and '#' not in f['name']:
                        folders.append(f)
            
            # 按名称排序
            folders.sort(key=lambda x: x['name'].lower())
            
            if self.logger:
                self.logger.info(f"找到 {len(folders)} 个子文件夹（已排除系统文件夹）")
            
            for folder in folders:
                folder_path = folder['path']
                folder_name = folder['name']
                
                # 添加节点
                node_id = self.tree.insert(parent_id, 'end',
                                          text=f"📁 {folder_name}",
                                          values=(folder_path,))
                
                # 添加虚拟子节点（显示展开箭头）
                self.tree.insert(node_id, 'end', text='')
                
        except Exception as e:
            if self.logger:
                self.logger.error(f"加载目录异常: {str(e)}")
    
    def _on_tree_select(self, event):
        """树节点选择事件"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item_id = selection[0]
        values = self.tree.item(item_id, 'values')
        
        if values:
            path = values[0]
            if self.on_select:
                self.on_select(path)
    
    def _on_tree_open(self, event):
        """树节点展开事件"""
        item_id = self.tree.focus()
        if not item_id:
            return
        
        # 获取路径
        values = self.tree.item(item_id, 'values')
        if not values:
            return
        
        path = values[0]
        
        # 删除虚拟子节点
        children = self.tree.get_children(item_id)
        for child in children:
            if not self.tree.item(child, 'text'):  # 虚拟节点
                self.tree.delete(child)
        
        # 如果已经有真实子节点，不重复加载
        if children and len(children) > 1:
            return
        
        # 加载真实子目录
        self._load_children(item_id, path)
    
    def expand_to_path(self, target_path: str):
        """
        展开到指定路径
        
        Args:
            target_path: 目标路径
        """
        # 分割路径
        parts = target_path.strip('/').split('/')
        
        # 从根节点开始查找
        current_id = ''
        for i, part in enumerate(parts):
            if not part:
                continue
            
            # 在当前层级查找匹配的节点
            children = self.tree.get_children(current_id)
            found = False
            
            for child_id in children:
                values = self.tree.item(child_id, 'values')
                if values:
                    child_path = values[0]
                    if child_path.rstrip('/').endswith(part):
                        current_id = child_id
                        self.tree.item(child_id, open=True)
                        found = True
                        break
            
            if not found:
                break
        
        # 选中最终节点
        if current_id:
            self.tree.selection_set(current_id)
            self.tree.see(current_id)
    
    def get_selected_path(self) -> str:
        """获取选中的路径"""
        selection = self.tree.selection()
        if not selection:
            return ""
        
        item_id = selection[0]
        values = self.tree.item(item_id, 'values')
        
        return values[0] if values else ""
    
    def refresh(self):
        """刷新当前选中的节点"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item_id = selection[0]
        values = self.tree.item(item_id, 'values')
        
        if values:
            path = values[0]
            
            # 删除所有子节点
            for child in self.tree.get_children(item_id):
                self.tree.delete(child)
            
            # 重新加载
            self._load_children(item_id, path)