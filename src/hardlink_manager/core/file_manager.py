"""
File operations manager
"""

from typing import List, Dict, Optional, Tuple
import os
import time


class FileManager:
    """文件操作管理器"""
    
    def __init__(self, ssh_manager, logger=None):
        """
        初始化文件管理器
        
        Args:
            ssh_manager: SSH管理器实例
            logger: 日志记录器
        """
        self.ssh = ssh_manager
        self.logger = logger
        self.max_retries = 3
        self.retry_delay = 1  # 秒
    
    def _execute_with_retry(self, command: str, timeout: int = 30) -> Tuple[bool, str, str]:
        """
        执行命令（带重试机制）
        
        Args:
            command: 命令
            timeout: 超时时间
            
        Returns:
            (成功标志, 输出, 错误)
        """
        for attempt in range(self.max_retries):
            if not self.ssh.is_connected:
                # 尝试重连
                if self.logger and attempt > 0:
                    self.logger.warning(f"SSH连接断开，尝试重连... ({attempt + 1}/{self.max_retries})")
                return False, "", "SSH连接已断开"
            
            success, output, error = self.ssh.execute_command(command, timeout)
            
            if success:
                return success, output, error
            
            # 检查是否是网络错误
            if "Connection" in error or "timeout" in error.lower():
                if attempt < self.max_retries - 1:
                    if self.logger:
                        self.logger.warning(f"命令执行失败，{self.retry_delay}秒后重试... ({attempt + 1}/{self.max_retries})")
                    time.sleep(self.retry_delay)
                    continue
            
            # 其他错误直接返回
            return success, output, error
        
        return False, "", f"命令执行失败，已重试{self.max_retries}次"
    
    def list_directory(self, path: str) -> Tuple[bool, List[Dict], str]:
        """
        列出目录内容（简化版，最快速）
        
        Args:
            path: 目录路径
            
        Returns:
            (成功标志, 文件列表, 错误信息)
        """
        if not self.ssh.is_connected:
            return False, [], "未连接到服务器"
        
        try:
            if self.logger:
                self.logger.info(f"正在列出目录: {path}")
            
            # 使用简单的 ls -la 命令
            cmd = f"ls -la '{path}' 2>/dev/null | head -100"
            success, output, error = self.ssh.execute_command(cmd, timeout=15)
            
            if not success:
                if self.logger:
                    self.logger.error(f"ls命令失败: {error}")
                return False, [], f"无法访问目录：{error}"
            
            if not output.strip():
                return True, [], ""
            
            file_list = []
            lines = output.strip().split('\n')
            
            if self.logger:
                self.logger.info(f"解析 {len(lines)} 行输出...")
            
            for line in lines[1:]:  # 跳过第一行（total）
                if not line.strip():
                    continue
                
                parts = line.split()
                if len(parts) < 9:
                    continue
                
                # 解析文件名（处理空格）
                filename = ' '.join(parts[8:])
                
                # 跳过 . 和 ..
                if filename in ['.', '..']:
                    continue
                
                # 构建路径（统一使用正斜杠）
                filepath = path.rstrip('/') + '/' + filename
                
                # 判断类型
                file_type = 'directory' if line[0] == 'd' else 'file'
                
                # 解析时间（ls -la 格式）
                try:
                    from datetime import datetime
                    # ls -la 输出格式通常是: "Oct 26 23:01" 或 "Oct 26  2024"
                    # parts[5]=月, parts[6]=日, parts[7]=时间或年份
                    month_str = parts[5]
                    day_str = parts[6]
                    time_or_year = parts[7]
                    
                    # 判断是时间还是年份
                    if ':' in time_or_year:
                        # 格式: "Oct 26 23:01" - 当年的文件
                        current_year = datetime.now().year
                        time_parts = time_or_year.split(':')
                        hour = int(time_parts[0])
                        minute = int(time_parts[1])
                        
                        # 解析月份
                        month_map = {
                            'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4,
                            'May': 5, 'Jun': 6, 'Jul': 7, 'Aug': 8,
                            'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
                        }
                        month = month_map.get(month_str, 1)
                        day = int(day_str)
                        
                        mtime = f"{current_year}/{month:02d}/{day:02d} {hour:02d}:{minute:02d}:00"
                    else:
                        # 格式: "Oct 26  2024" - 往年的文件
                        year = int(time_or_year)
                        month_map = {
                            'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4,
                            'May': 5, 'Jun': 6, 'Jul': 7, 'Aug': 8,
                            'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
                        }
                        month = month_map.get(month_str, 1)
                        day = int(day_str)
                        
                        mtime = f"{year}/{month:02d}/{day:02d} 00:00:00"
                except:
                    mtime = ' '.join(parts[5:8])
                
                # 简单信息（从 ls -la 解析）
                file_info = {
                    'name': filename,
                    'path': filepath,
                    'type': file_type,
                    'size': int(parts[4]) if parts[4].isdigit() else 0,
                    'mtime': mtime,
                    'inode': 0,  # 默认为0，需要时单独查询
                    'nlink': int(parts[1]) if parts[1].isdigit() else 1,
                }
                
                # 如果硬链接数>1，获取inode
                if file_info['nlink'] > 1 and file_type == 'file':
                    inode_info = self._get_inode_only(filepath)
                    if inode_info:
                        file_info['inode'] = inode_info
                
                file_list.append(file_info)
            
            if self.logger:
                self.logger.success(f"成功加载 {len(file_list)} 个项目")
            
            return True, file_list, ""
            
        except Exception as e:
            error_msg = f"列出目录失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, [], error_msg
        """
        列出目录内容
        
        Args:
            path: 目录路径
            
        Returns:
            (成功标志, 文件列表, 错误信息)
            文件列表格式: [{'name': str, 'type': 'file'/'directory', 'size': int, 
                          'mtime': str, 'inode': int, 'nlink': int}, ...]
        """
        if not self.ssh.is_connected:
            return False, [], "未连接到服务器"
        
        try:
            # 使用 ls 和 stat 命令获取文件信息
            # ls -A: 显示所有文件（包括隐藏文件，但不包括 . 和 ..）
            cmd = f"ls -A '{path}' 2>/dev/null"
            success, output, error = self._execute_with_retry(cmd)
            
            if not success:
                return False, [], f"无法访问目录：{error}"
            
            if not output.strip():
                # 空目录
                return True, [], ""
            
            file_list = []
            filenames = output.strip().split('\n')
            
            for filename in filenames:
                if not filename:
                    continue
                
                filepath = os.path.join(path, filename)
                file_info = self._get_file_stat(filepath)
                
                if file_info:
                    file_list.append(file_info)
            
            return True, file_list, ""
            
        except Exception as e:
            error_msg = f"列出目录失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, [], error_msg
    
    def _get_inode_only(self, filepath: str) -> Optional[int]:
        """
        只获取inode号（快速方法）
        
        Args:
            filepath: 文件路径
            
        Returns:
            inode号，失败返回None
        """
        try:
            cmd = f"stat -c '%i' '{filepath}' 2>/dev/null"
            success, output, error = self.ssh.execute_command(cmd, timeout=5)
            
            if success and output.strip().isdigit():
                return int(output.strip())
            
            return None
        except:
            return None
    
    def _get_file_stat(self, filepath: str) -> Optional[Dict]:
        """
        获取文件状态信息
        
        Args:
            filepath: 文件路径
            
        Returns:
            文件信息字典，失败返回None
        """
        try:
            # stat命令格式：%F=文件类型 %s=大小 %Y=修改时间戳 %i=inode %h=硬链接数
            cmd = f"stat -c '%F|%s|%Y|%i|%h' '{filepath}' 2>/dev/null"
            success, output, error = self._execute_with_retry(cmd)
            
            if not success or not output.strip():
                return None
            
            parts = output.strip().split('|')
            if len(parts) != 5:
                return None
            
            file_type_str, size_str, mtime_str, inode_str, nlink_str = parts
            
            # 判断文件类型
            if 'directory' in file_type_str.lower():
                file_type = 'directory'
            else:
                file_type = 'file'
            
            # 转换时间戳为可读格式
            from datetime import datetime
            try:
                mtime_timestamp = int(mtime_str)
                mtime = datetime.fromtimestamp(mtime_timestamp).strftime('%Y/%m/%d %H:%M:%S')
            except:
                mtime = mtime_str
            
            # 提取文件名（使用正斜杠）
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
    
    def get_file_info(self, filepath: str) -> Optional[Dict]:
        """
        获取单个文件的详细信息（公开接口）
        
        Args:
            filepath: 文件路径
            
        Returns:
            文件信息字典
        """
        return self._get_file_stat(filepath)
    
    def copy_files(self, sources: List[str], destination: str) -> Tuple[bool, str]:
        """
        复制文件
        
        Args:
            sources: 源文件路径列表
            destination: 目标目录
            
        Returns:
            (成功标志, 消息)
        """
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            for src in sources:
                src_basename = src.split('/')[-1]
                dst = destination.rstrip('/') + '/' + src_basename
                
                if self.logger:
                    self.logger.info(f"正在复制：{src_basename}")
                
                # cp -r: 递归复制（支持目录）
                cmd = f"cp -r '{src}' '{dst}'"
                success, output, error = self.ssh.execute_command(cmd)
                
                if not success:
                    if self.logger:
                        self.logger.error(f"复制失败：{src_basename} - {error}")
                    return False, f"复制失败：{error}"
                
                if self.logger:
                    self.logger.success(f"复制完成：{src_basename} -> {destination}")
            
            return True, f"成功复制 {len(sources)} 个文件"
            
        except Exception as e:
            error_msg = f"复制失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def move_files(self, sources: List[str], destination: str) -> Tuple[bool, str]:
        """
        移动文件
        
        Args:
            sources: 源文件路径列表
            destination: 目标目录
            
        Returns:
            (成功标志, 消息)
        """
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            for src in sources:
                src_basename = src.split('/')[-1]
                dst = destination.rstrip('/') + '/' + src_basename
                
                if self.logger:
                    self.logger.info(f"正在移动：{src_basename}")
                
                cmd = f"mv '{src}' '{dst}'"
                success, output, error = self.ssh.execute_command(cmd)
                
                if not success:
                    if self.logger:
                        self.logger.error(f"移动失败：{src_basename} - {error}")
                    return False, f"移动失败：{error}"
                
                if self.logger:
                    self.logger.success(f"移动完成：{src_basename} -> {destination}")
            
            return True, f"成功移动 {len(sources)} 个文件"
            
        except Exception as e:
            error_msg = f"移动失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def delete_files(self, filepaths: List[str]) -> Tuple[bool, str]:
        """
        删除文件
        
        Args:
            filepaths: 文件路径列表
            
        Returns:
            (成功标志, 消息)
        """
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            for filepath in filepaths:
                filename = os.path.basename(filepath)
                
                if self.logger:
                    self.logger.info(f"正在删除：{filename}")
                
                # rm -rf: 递归强制删除
                cmd = f"rm -rf '{filepath}'"
                success, output, error = self.ssh.execute_command(cmd)
                
                if not success:
                    if self.logger:
                        self.logger.error(f"删除失败：{filename} - {error}")
                    return False, f"删除失败：{error}"
                
                if self.logger:
                    self.logger.success(f"删除完成：{filename}")
            
            return True, f"成功删除 {len(filepaths)} 个文件"
            
        except Exception as e:
            error_msg = f"删除失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def rename_file(self, old_path: str, new_name: str) -> Tuple[bool, str]:
        """
        重命名文件
        
        Args:
            old_path: 原文件路径
            new_name: 新文件名（不含路径）
            
        Returns:
            (成功标志, 消息)
        """
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            # 获取父目录（使用正斜杠）
            parent_dir = '/'.join(old_path.rstrip('/').split('/')[:-1])
            if not parent_dir:
                parent_dir = '/'
            new_path = parent_dir.rstrip('/') + '/' + new_name
            
            if self.logger:
                self.logger.info(f"正在重命名：{os.path.basename(old_path)} -> {new_name}")
            
            cmd = f"mv '{old_path}' '{new_path}'"
            success, output, error = self.ssh.execute_command(cmd)
            
            if not success:
                if self.logger:
                    self.logger.error(f"重命名失败：{error}")
                return False, f"重命名失败：{error}"
            
            if self.logger:
                self.logger.success(f"重命名完成：{new_name}")
            
            return True, "重命名成功"
            
        except Exception as e:
            error_msg = f"重命名失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def create_directory(self, parent_path: str, dir_name: str) -> Tuple[bool, str]:
        """
        创建目录
        
        Args:
            parent_path: 父目录路径
            dir_name: 新目录名
            
        Returns:
            (成功标志, 消息)
        """
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            new_dir_path = parent_path.rstrip('/') + '/' + dir_name
            
            if self.logger:
                self.logger.info(f"正在创建目录：{dir_name}")
            
            cmd = f"mkdir -p '{new_dir_path}'"
            success, output, error = self.ssh.execute_command(cmd)
            
            if not success:
                if self.logger:
                    self.logger.error(f"创建目录失败：{error}")
                return False, f"创建目录失败：{error}"
            
            if self.logger:
                self.logger.success(f"创建目录完成：{dir_name}")
            
            return True, "创建目录成功"
            
        except Exception as e:
            error_msg = f"创建目录失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def create_hardlink(self, source: str, link_path: str) -> Tuple[bool, str]:
        """
        创建硬链接
        
        Args:
            source: 源文件路径
            link_path: 硬链接路径
            
        Returns:
            (成功标志, 消息)
        """
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            if self.logger:
                self.logger.info(f"正在创建硬链接：{os.path.basename(link_path)}")
            
            cmd = f"ln '{source}' '{link_path}'"
            success, output, error = self.ssh.execute_command(cmd)
            
            if not success:
                if self.logger:
                    self.logger.error(f"创建硬链接失败：{error}")
                return False, f"创建硬链接失败：{error}"
            
            if self.logger:
                self.logger.success(f"创建硬链接完成：{os.path.basename(link_path)}")
            
            return True, "创建硬链接成功"
            
        except Exception as e:
            error_msg = f"创建硬链接失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg