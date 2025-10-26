"""
Hardlink detection and query
"""

from typing import List, Tuple, Dict, Optional
import os


class HardlinkDetector:
    """硬链接检测器"""
    
    # 群晖系统文件夹排除列表
    EXCLUDED_PATHS = [
        '/@database',
        '/@eaDir',
        '/@tmp',
        '/#recycle',
        '/@appstore',
        '/@docker',
        '/.@',
    ]
    
    def __init__(self, ssh_manager, logger=None):
        """
        初始化硬链接检测器
        
        Args:
            ssh_manager: SSH管理器实例
            logger: 日志记录器
        """
        self.ssh = ssh_manager
        self.logger = logger
    
    def get_hardlink_count(self, filepath: str) -> Optional[int]:
        """
        获取文件的硬链接数
        
        Args:
            filepath: 文件路径
            
        Returns:
            硬链接数，失败返回None
        """
        if not self.ssh.is_connected:
            return None
        
        try:
            # stat -c '%h': 获取硬链接数
            cmd = f"stat -c '%h' '{filepath}' 2>/dev/null"
            success, output, error = self.ssh.execute_command(cmd)
            
            if success and output.strip().isdigit():
                return int(output.strip())
            
            return None
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"获取硬链接数失败：{str(e)}")
            return None
    
    def get_inode(self, filepath: str) -> Optional[int]:
        """
        获取文件的inode号
        
        Args:
            filepath: 文件路径
            
        Returns:
            inode号，失败返回None
        """
        if not self.ssh.is_connected:
            return None
        
        try:
            # stat -c '%i': 获取inode号
            cmd = f"stat -c '%i' '{filepath}' 2>/dev/null"
            success, output, error = self.ssh.execute_command(cmd)
            
            if success and output.strip().isdigit():
                return int(output.strip())
            
            return None
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"获取inode失败：{str(e)}")
            return None
    
    def find_all_hardlinks(self, filepath: str) -> Tuple[bool, List[str], str]:
        """
        查找文件的所有硬链接路径
        
        Args:
            filepath: 文件路径
            
        Returns:
            (成功标志, 路径列表, 错误信息)
        """
        if not self.ssh.is_connected:
            return False, [], "未连接到服务器"
        
        try:
            if self.logger:
                self.logger.info(f"正在查询硬链接: {filepath}")
            
            # 获取inode号
            inode = self.get_inode(filepath)
            if inode is None:
                return False, [], "无法获取文件inode"
            
            if self.logger:
                self.logger.info(f"文件inode: {inode}")
            
            # 获取文件所在的卷（如 /volume1）
            volume = self._get_volume_from_path(filepath)
            if not volume:
                return False, [], "无法确定文件所在卷"
            
            if self.logger:
                self.logger.info(f"在卷 {volume} 中查找 inode {inode}...")
            
            # 构建排除路径的find命令
            exclude_conditions = []
            for excluded in self.EXCLUDED_PATHS:
                exclude_conditions.append(f"-path '{volume}{excluded}*' -prune -o")
            
            exclude_str = ' '.join(exclude_conditions)
            
            # 使用find命令查找相同inode的所有文件
            cmd = f"find '{volume}' -xdev {exclude_str} -inum {inode} -type f -print 2>/dev/null | head -100"
            success, output, error = self.ssh.execute_command(cmd, timeout=60)
            
            if not success:
                if self.logger:
                    self.logger.error(f"查询硬链接失败: {error}")
                return False, [], f"查询失败：{error}"
            
            paths = [p.strip() for p in output.strip().split('\n') if p.strip()]
            
            if self.logger:
                self.logger.success(f"找到 {len(paths)} 个硬链接")
            
            return True, paths, ""
            
        except Exception as e:
            error_msg = f"查询硬链接失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, [], error_msg
        """
        查找文件的所有硬链接路径
        
        Args:
            filepath: 文件路径
            
        Returns:
            (成功标志, 路径列表, 错误信息)
        """
        if not self.ssh.is_connected:
            return False, [], "未连接到服务器"
        
        try:
            if self.logger:
                self.logger.info(f"正在查询硬链接：{os.path.basename(filepath)}")
            
            # 获取inode号
            inode = self.get_inode(filepath)
            if inode is None:
                return False, [], "无法获取文件inode"
            
            # 获取文件所在的卷（如 /volume1）
            volume = self._get_volume_from_path(filepath)
            if not volume:
                return False, [], "无法确定文件所在卷"
            
            # 构建排除路径的find命令
            exclude_conditions = []
            for excluded in self.EXCLUDED_PATHS:
                exclude_conditions.append(f"-path '{volume}{excluded}*' -prune -o")
            
            exclude_str = ' '.join(exclude_conditions)
            
            # 使用find命令查找相同inode的所有文件
            # -xdev: 不跨文件系统
            cmd = f"find '{volume}' -xdev {exclude_str} -inum {inode} -type f -print 2>/dev/null"
            success, output, error = self.ssh.execute_command(cmd, timeout=60)
            
            if not success:
                if self.logger:
                    self.logger.error(f"查询硬链接失败：{error}")
                return False, [], f"查询失败：{error}"
            
            paths = [p.strip() for p in output.strip().split('\n') if p.strip()]
            
            if self.logger:
                self.logger.success(f"找到 {len(paths)} 个硬链接")
            
            return True, paths, ""
            
        except Exception as e:
            error_msg = f"查询硬链接失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, [], error_msg
    
    def _get_volume_from_path(self, filepath: str) -> Optional[str]:
        """
        从文件路径中提取卷名
        
        Args:
            filepath: 文件路径
            
        Returns:
            卷路径（如 /volume1），失败返回None
        """
        parts = filepath.strip('/').split('/')
        if parts and parts[0].startswith('volume'):
            return f"/{parts[0]}"
        return None
    
    def should_exclude_path(self, path: str) -> bool:
        """
        判断路径是否应该被排除
        
        Args:
            path: 文件路径
            
        Returns:
            True表示应该排除
        """
        for excluded in self.EXCLUDED_PATHS:
            if excluded in path:
                return True
        return False
    
    def scan_directory(self, target_dir: str, min_size_mb: int = 300,
                      progress_callback=None) -> Tuple[bool, Dict, str]:
        """
        全盘扫描硬链接（类似原有脚本）
        
        Args:
            target_dir: 目标目录
            min_size_mb: 最小文件大小（MB）
            progress_callback: 进度回调函数 callback(current, total, current_file)
            
        Returns:
            (成功标志, 扫描结果字典, 错误信息)
            结果格式: {
                'total_files': int,
                'hardlinked_files': int,
                'inode_map': {inode: [paths...]},
            }
        """
        if not self.ssh.is_connected:
            return False, {}, "未连接到服务器"
        
        try:
            if self.logger:
                self.logger.info(f"开始全盘扫描（最小文件：{min_size_mb} MB）")
            
            min_size_bytes = min_size_mb * 1024 * 1024
            
            # 构建排除路径的find命令
            exclude_conditions = []
            for excluded in self.EXCLUDED_PATHS:
                exclude_conditions.append(f"-path '{target_dir}{excluded}*' -prune -o")
            
            exclude_str = ' '.join(exclude_conditions)
            
            # find命令：查找大于指定大小的文件，排除系统目录
            # -type f: 只查找文件
            # -size +NM: 大于N MB
            cmd = (f"find '{target_dir}' -xdev {exclude_str} "
                   f"-type f -size +{min_size_mb}M "
                   f"-printf '%i|%s|%p\\n' 2>/dev/null")
            
            success, output, error = self.ssh.execute_command(cmd, timeout=600)
            
            if not success:
                if self.logger:
                    self.logger.error(f"扫描失败：{error}")
                return False, {}, f"扫描失败：{error}"
            
            # 解析结果
            inode_map = {}
            lines = output.strip().split('\n')
            
            for i, line in enumerate(lines):
                if not line:
                    continue
                
                parts = line.split('|', 2)
                if len(parts) != 3:
                    continue
                
                inode_str, size_str, filepath = parts
                
                try:
                    inode = int(inode_str)
                    size = int(size_str)
                    
                    if inode not in inode_map:
                        inode_map[inode] = []
                    
                    inode_map[inode].append({
                        'path': filepath,
                        'size': size,
                    })
                    
                    # 进度回调
                    if progress_callback and i % 10 == 0:
                        progress_callback(i + 1, len(lines), filepath)
                        
                except ValueError:
                    continue
            
            # 统计结果
            total_files = sum(len(paths) for paths in inode_map.values())
            hardlinked_files = sum(len(paths) for paths in inode_map.values() if len(paths) > 1)
            
            result = {
                'total_files': total_files,
                'hardlinked_files': hardlinked_files,
                'inode_map': inode_map,
            }
            
            if self.logger:
                self.logger.success(
                    f"扫描完成：找到 {total_files} 个大文件，其中 {hardlinked_files} 个有硬链接"
                )
            
            return True, result, ""
            
        except Exception as e:
            error_msg = f"扫描失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, {}, error_msg
    
    def export_scan_to_csv(self, scan_result: Dict, output_path: str) -> Tuple[bool, str]:
        """
        导出扫描结果到CSV（在远程服务器上生成）
        
        Args:
            scan_result: 扫描结果
            output_path: CSV文件路径（远程路径）
            
        Returns:
            (成功标志, 消息)
        """
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            inode_map = scan_result.get('inode_map', {})
            
            # 准备CSV内容
            csv_lines = ['文件路径,硬链接数,inode号,文件大小(MB),所有关联路径']
            
            # 先输出有硬链接的文件
            for inode, file_list in inode_map.items():
                if len(file_list) > 1:
                    for file_info in file_list:
                        path = file_info['path']
                        size_mb = file_info['size'] / (1024 * 1024)
                        all_paths = ';'.join([f['path'] for f in file_list])
                        
                        csv_lines.append(
                            f'"{path}",{len(file_list)},{inode},{size_mb:.2f},"{all_paths}"'
                        )
            
            # 再输出无硬链接的文件
            for inode, file_list in inode_map.items():
                if len(file_list) == 1:
                    file_info = file_list[0]
                    path = file_info['path']
                    size_mb = file_info['size'] / (1024 * 1024)
                    
                    csv_lines.append(
                        f'"{path}",1,{inode},{size_mb:.2f},"{path}"'
                    )
            
            csv_content = '\n'.join(csv_lines)
            
            # 写入CSV文件
            # 使用echo和重定向（注意转义）
            csv_content_escaped = csv_content.replace("'", "'\\''")
            cmd = f"echo '{csv_content_escaped}' > '{output_path}'"
            
            success, output, error = self.ssh.execute_command(cmd)
            
            if not success:
                return False, f"导出CSV失败：{error}"
            
            if self.logger:
                self.logger.success(f"CSV报告已生成：{output_path}")
            
            return True, f"CSV报告已保存到：{output_path}"
            
        except Exception as e:
            error_msg = f"导出CSV失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg