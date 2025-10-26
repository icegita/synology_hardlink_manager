"""
File operations manager (修复版)
"""

from typing import List, Dict, Optional, Tuple
import time


class FileManager:
    """文件操作管理器"""
    
    def __init__(self, ssh_manager, logger=None):
        self.ssh = ssh_manager
        self.logger = logger
        self.max_retries = 3
        self.retry_delay = 1
    
    def _execute_with_retry(self, command: str, timeout: int = 30) -> Tuple[bool, str, str]:
        """执行命令(带重试机制)"""
        for attempt in range(self.max_retries):
            if not self.ssh.is_connected:
                if self.logger and attempt > 0:
                    self.logger.warning(f"SSH连接断开,尝试重连... ({attempt + 1}/{self.max_retries})")
                return False, "", "SSH连接已断开"
            
            success, output, error = self.ssh.execute_command(command, timeout)
            
            if success:
                return success, output, error
            
            if "Connection" in error or "timeout" in error.lower():
                if attempt < self.max_retries - 1:
                    if self.logger:
                        self.logger.warning(f"命令执行失败,{self.retry_delay}秒后重试... ({attempt + 1}/{self.max_retries})")
                    time.sleep(self.retry_delay)
                    continue
            
            return success, output, error
        
        return False, "", f"命令执行失败,已重试{self.max_retries}次"
    
    def list_directory(self, path: str) -> Tuple[bool, List[Dict], str]:
        """
        列出目录内容(完全重写,修复日期解析)
        """
        if not self.ssh.is_connected:
            return False, [], "未连接到服务器"
        
        try:
            if self.logger:
                self.logger.info(f"正在索引目录: {path}")
            
            # 使用stat命令获取完整信息(包括正确的时间戳)
            # 格式: 文件名|类型|大小|修改时间戳|inode|硬链接数
            cmd = f"""
            for item in "{path}"/*; do
                [ -e "$item" ] || continue
                stat -c '%n|%F|%s|%Y|%i|%h' "$item" 2>/dev/null
            done
            """
            
            success, output, error = self.ssh.execute_command(cmd, timeout=30)
            
            if not success:
                if self.logger:
                    self.logger.error(f"索引失败: {error}")
                return False, [], f"无法访问目录:{error}"
            
            if not output.strip():
                if self.logger:
                    self.logger.info("目录为空")
                return True, [], ""
            
            file_list = []
            lines = output.strip().split('\n')
            
            for line in lines:
                if not line.strip():
                    continue
                
                parts = line.split('|')
                if len(parts) != 6:
                    continue
                
                filepath, file_type_str, size_str, mtime_str, inode_str, nlink_str = parts
                
                # 提取文件名
                filename = filepath.split('/')[-1]
                
                # 跳过系统文件夹
                if '@' in filename or '#' in filename:
                    continue
                
                # 判断类型
                file_type = 'directory' if 'directory' in file_type_str.lower() else 'file'
                
                # 转换时间戳为可读格式
                try:
                    import datetime
                    timestamp = int(mtime_str)
                    dt = datetime.datetime.fromtimestamp(timestamp)
                    mtime = dt.strftime('%Y/%m/%d %H:%M:%S')
                except:
                    mtime = mtime_str
                
                file_info = {
                    'name': filename,
                    'path': filepath,
                    'type': file_type,
                    'size': int(size_str) if size_str.isdigit() else 0,
                    'mtime': mtime,
                    'inode': int(inode_str) if inode_str.isdigit() else 0,
                    'nlink': int(nlink_str) if nlink_str.isdigit() else 1,
                }
                
                file_list.append(file_info)
            
            if self.logger:
                self.logger.success(f"成功索引 {len(file_list)} 个条目")
            
            return True, file_list, ""
            
        except Exception as e:
            error_msg = f"列出目录失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, [], error_msg
    
    def get_file_info(self, filepath: str) -> Optional[Dict]:
        """获取单个文件的详细信息"""
        try:
            cmd = f"stat -c '%F|%s|%Y|%i|%h' '{filepath}' 2>/dev/null"
            success, output, error = self._execute_with_retry(cmd)
            
            if not success or not output.strip():
                return None
            
            parts = output.strip().split('|')
            if len(parts) != 5:
                return None
            
            file_type_str, size_str, mtime_str, inode_str, nlink_str = parts
            
            file_type = 'directory' if 'directory' in file_type_str.lower() else 'file'
            
            import datetime
            try:
                timestamp = int(mtime_str)
                dt = datetime.datetime.fromtimestamp(timestamp)
                mtime = dt.strftime('%Y/%m/%d %H:%M:%S')
            except:
                mtime = mtime_str
            
            filename = filepath.split('/')[-1]
            
            return {
                'name': filename,
                'path': filepath,
                'type': file_type,
                'size': int(size_str) if size_str.isdigit() else 0,
                'mtime': mtime,
                'inode': int(inode_str) if inode_str.isdigit() else 0,
                'nlink': int(nlink_str) if nlink_str.isdigit() else 1,
            }
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"获取文件信息失败 {filepath}: {str(e)}")
            return None
    
    def copy_files(self, sources: List[str], destination: str) -> Tuple[bool, str]:
        """复制文件"""
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            for src in sources:
                src_basename = src.split('/')[-1]
                dst = destination.rstrip('/') + '/' + src_basename
                
                if self.logger:
                    self.logger.info(f"正在复制: {src_basename}")
                
                cmd = f"cp -r '{src}' '{dst}'"
                success, output, error = self.ssh.execute_command(cmd)
                
                if not success:
                    if self.logger:
                        self.logger.error(f"复制失败: {src_basename} - {error}")
                    return False, f"复制失败:{error}"
                
                if self.logger:
                    self.logger.success(f"已复制: {src_basename} → {destination}")
            
            return True, f"成功复制 {len(sources)} 个文件"
            
        except Exception as e:
            error_msg = f"复制失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def move_files(self, sources: List[str], destination: str) -> Tuple[bool, str]:
        """移动文件"""
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            for src in sources:
                src_basename = src.split('/')[-1]
                dst = destination.rstrip('/') + '/' + src_basename
                
                if self.logger:
                    self.logger.info(f"正在移动: {src_basename}")
                
                cmd = f"mv '{src}' '{dst}'"
                success, output, error = self.ssh.execute_command(cmd)
                
                if not success:
                    if self.logger:
                        self.logger.error(f"移动失败: {src_basename} - {error}")
                    return False, f"移动失败:{error}"
                
                if self.logger:
                    self.logger.success(f"已移动: {src_basename} → {destination}")
            
            return True, f"成功移动 {len(sources)} 个文件"
            
        except Exception as e:
            error_msg = f"移动失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def delete_files(self, filepaths: List[str]) -> Tuple[bool, str]:
        """删除文件"""
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            for filepath in filepaths:
                filename = filepath.split('/')[-1]
                
                if self.logger:
                    self.logger.info(f"正在删除: {filename}")
                
                cmd = f"rm -rf '{filepath}'"
                success, output, error = self.ssh.execute_command(cmd)
                
                if not success:
                    if self.logger:
                        self.logger.error(f"删除失败: {filename} - {error}")
                    return False, f"删除失败:{error}"
                
                if self.logger:
                    self.logger.success(f"已删除: {filename}")
            
            return True, f"成功删除 {len(filepaths)} 个文件"
            
        except Exception as e:
            error_msg = f"删除失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def rename_file(self, old_path: str, new_name: str) -> Tuple[bool, str]:
        """重命名文件"""
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            parent_dir = '/'.join(old_path.rstrip('/').split('/')[:-1])
            if not parent_dir:
                parent_dir = '/'
            new_path = parent_dir.rstrip('/') + '/' + new_name
            
            old_name = old_path.split('/')[-1]
            
            if self.logger:
                self.logger.info(f"正在重命名: {old_name} → {new_name}")
            
            cmd = f"mv '{old_path}' '{new_path}'"
            success, output, error = self.ssh.execute_command(cmd)
            
            if not success:
                if self.logger:
                    self.logger.error(f"重命名失败: {error}")
                return False, f"重命名失败:{error}"
            
            if self.logger:
                self.logger.success(f"重命名成功: {new_name}")
            
            return True, "重命名成功"
            
        except Exception as e:
            error_msg = f"重命名失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def create_directory(self, parent_path: str, dir_name: str) -> Tuple[bool, str]:
        """创建目录"""
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            new_dir_path = parent_path.rstrip('/') + '/' + dir_name
            
            if self.logger:
                self.logger.info(f"正在创建文件夹: {dir_name}")
            
            cmd = f"mkdir -p '{new_dir_path}'"
            success, output, error = self.ssh.execute_command(cmd)
            
            if not success:
                if self.logger:
                    self.logger.error(f"创建文件夹失败: {error}")
                return False, f"创建文件夹失败:{error}"
            
            if self.logger:
                self.logger.success(f"已创建文件夹: {dir_name}")
            
            return True, "创建文件夹成功"
            
        except Exception as e:
            error_msg = f"创建文件夹失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def create_hardlink(self, source: str, link_path: str) -> Tuple[bool, str]:
        """创建硬链接"""
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            link_name = link_path.split('/')[-1]
            
            if self.logger:
                self.logger.info(f"正在创建硬链接: {link_name}")
            
            cmd = f"ln '{source}' '{link_path}'"
            success, output, error = self.ssh.execute_command(cmd)
            
            if not success:
                if self.logger:
                    self.logger.error(f"创建硬链接失败: {error}")
                return False, f"创建硬链接失败:{error}"
            
            if self.logger:
                self.logger.success(f"已创建硬链接: {link_name}")
            
            return True, "创建硬链接成功"
            
        except Exception as e:
            error_msg = f"创建硬链接失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg