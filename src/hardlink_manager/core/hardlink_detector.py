"""
Hardlink detection and query (完整修复版 - 缓存机制+CSV编码)
"""

from typing import List, Tuple, Dict, Optional
import base64


class HardlinkDetector:
    """硬链接检测器"""
    
    EXCLUDED_PATHS = [
        '/@database', '/@eaDir', '/@tmp', '/#recycle', 
        '/@appstore', '/@docker', '/.@',
    ]
    
    def __init__(self, ssh_manager, logger=None):
        self.ssh = ssh_manager
        self.logger = logger
        # 硬链接路径缓存: {文件路径: [硬链接路径列表]}
        self.hardlink_cache = {}
    
    def clear_cache(self):
        """清除所有缓存"""
        self.hardlink_cache.clear()
        if self.logger:
            self.logger.info("已清除硬链接缓存")
    
    def clear_directory_cache(self, directory: str):
        """清除指定目录的缓存"""
        keys_to_delete = [k for k in self.hardlink_cache.keys() 
                         if k.startswith(directory.rstrip('/') + '/')]
        for key in keys_to_delete:
            del self.hardlink_cache[key]
        
        if self.logger:
            self.logger.info(f"已清除目录缓存: {directory} ({len(keys_to_delete)}个文件)")
    
    def get_hardlink_count(self, filepath: str) -> Optional[int]:
        """获取文件的硬链接数"""
        if not self.ssh.is_connected:
            return None
        
        try:
            cmd = f"stat -c '%h' '{filepath}' 2>/dev/null"
            success, output, error = self.ssh.execute_command(cmd, timeout=5)
            
            if success and output.strip().isdigit():
                count = int(output.strip())
                if self.logger:
                    self.logger.info(f"文件硬链接数: {count}")
                return count
            
            return None
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"获取硬链接数失败:{str(e)}")
            return None
    
    def get_inode(self, filepath: str) -> Optional[int]:
        """获取文件的inode号"""
        if not self.ssh.is_connected:
            return None
        
        try:
            cmd = f"stat -c '%i' '{filepath}' 2>/dev/null"
            success, output, error = self.ssh.execute_command(cmd, timeout=5)
            
            if success and output.strip().isdigit():
                return int(output.strip())
            
            return None
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"获取inode失败:{str(e)}")
            return None
    
    def get_file_size(self, filepath: str) -> Optional[int]:
        """获取文件大小"""
        if not self.ssh.is_connected:
            return None
        
        try:
            cmd = f"stat -c '%s' '{filepath}' 2>/dev/null"
            success, output, error = self.ssh.execute_command(cmd, timeout=5)
            
            if success and output.strip().isdigit():
                return int(output.strip())
            
            return None
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"获取文件大小失败:{str(e)}")
            return None
    
    def _get_share_root(self, filepath: str) -> Optional[str]:
        """
        获取文件所在的共享文件夹根目录
        例如: /volume1/Media/TV/xxx.mkv -> /volume1/Media
        """
        parts = filepath.strip('/').split('/')
        if len(parts) >= 2 and parts[0].startswith('volume'):
            return f"/{parts[0]}/{parts[1]}"
        return None
    
    def find_all_hardlinks(self, filepath: str, use_cache: bool = True) -> Tuple[bool, List[str], str]:
        """
        查找文件的所有硬链接路径(核心修复+缓存)
        返回所有硬链接的完整路径列表
        """
        # 检查缓存
        if use_cache and filepath in self.hardlink_cache:
            if self.logger:
                self.logger.info(f"从缓存获取硬链接: {filepath.split('/')[-1]} (毫秒级)")
            return True, self.hardlink_cache[filepath], ""
        
        if not self.ssh.is_connected:
            if self.logger:
                self.logger.error("SSH未连接")
            return False, [], "未连接到服务器"
        
        try:
            if self.logger:
                self.logger.info(f"开始获取硬链接路径: {filepath.split('/')[-1]}")
            
            # 1. 获取inode
            inode = self.get_inode(filepath)
            if inode is None:
                if self.logger:
                    self.logger.error("无法获取文件inode")
                return False, [], "无法获取文件inode"
            
            if self.logger:
                self.logger.info(f"文件inode: {inode}")
            
            # 2. 获取文件大小
            file_size = self.get_file_size(filepath)
            if file_size is None:
                if self.logger:
                    self.logger.warning("无法获取文件大小,将不使用大小过滤")
            
            # 3. 获取共享文件夹根目录
            share_root = self._get_share_root(filepath)
            if not share_root:
                if self.logger:
                    self.logger.error("无法确定共享文件夹")
                return False, [], "无法确定共享文件夹"
            
            if self.logger:
                self.logger.info(f"扫描范围: {share_root}")
            
            # 4. 构建find命令
            exclude_conditions = []
            for excluded in self.EXCLUDED_PATHS:
                exclude_conditions.append(f"-path '{share_root}{excluded}*' -prune -o")
            
            exclude_str = ' '.join(exclude_conditions)
            
            # 5. 执行查询(使用优化的find命令)
            if file_size:
                # 有文件大小,使用大小过滤
                cmd = f"find '{share_root}' -xdev {exclude_str} -type f -size {file_size}c -inum {inode} -print 2>/dev/null"
            else:
                # 没有文件大小,只用inode
                cmd = f"find '{share_root}' -xdev {exclude_str} -type f -inum {inode} -print 2>/dev/null"
            
            if self.logger:
                self.logger.info("正在执行查询...")
            
            success, output, error = self.ssh.execute_command(cmd, timeout=60)
            
            if not success:
                if self.logger:
                    self.logger.error(f"查询失败: {error}")
                return False, [], f"查询失败:{error}"
            
            # 6. 解析结果
            if not output or not output.strip():
                if self.logger:
                    self.logger.warning("未找到任何硬链接路径")
                return True, [], ""
            
            paths = [p.strip() for p in output.strip().split('\n') if p.strip()]
            
            # 存入缓存
            self.hardlink_cache[filepath] = paths
            
            if self.logger:
                self.logger.success(f"成功找到 {len(paths)} 个硬链接路径")
                for i, path in enumerate(paths[:5], 1):
                    self.logger.info(f"  {i}. {path}")
                if len(paths) > 5:
                    self.logger.info(f"  ... 还有 {len(paths)-5} 个路径")
            
            return True, paths, ""
            
        except Exception as e:
            error_msg = f"查询硬链接失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, [], error_msg
    
    def should_exclude_path(self, path: str) -> bool:
        """判断路径是否应该被排除"""
        for excluded in self.EXCLUDED_PATHS:
            if excluded in path:
                return True
        return False
    
    def scan_directory(self, target_dir: str, min_size_mb: int = 300,
                      progress_callback=None) -> Tuple[bool, Dict, str]:
        """全盘扫描硬链接"""
        if not self.ssh.is_connected:
            return False, {}, "未连接到服务器"
        
        try:
            if self.logger:
                self.logger.info(f"开始全盘扫描(最小: {min_size_mb} MB)")
            
            min_size_bytes = min_size_mb * 1024 * 1024
            
            exclude_conditions = []
            for excluded in self.EXCLUDED_PATHS:
                exclude_conditions.append(f"-path '{target_dir}{excluded}*' -prune -o")
            
            exclude_str = ' '.join(exclude_conditions)
            
            cmd = (f"find '{target_dir}' -xdev {exclude_str} "
                   f"-type f -size +{min_size_mb}M "
                   f"-printf '%i|%s|%p\\n' 2>/dev/null")
            
            success, output, error = self.ssh.execute_command(cmd, timeout=600)
            
            if not success:
                if self.logger:
                    self.logger.error(f"扫描失败: {error}")
                return False, {}, f"扫描失败:{error}"
            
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
                    
                    if progress_callback and i % 10 == 0:
                        progress_callback(i + 1, len(lines), filepath)
                        
                except ValueError:
                    continue
            
            total_files = sum(len(paths) for paths in inode_map.values())
            hardlinked_files = sum(len(paths) for paths in inode_map.values() if len(paths) > 1)
            
            result = {
                'total_files': total_files,
                'hardlinked_files': hardlinked_files,
                'inode_map': inode_map,
            }
            
            if self.logger:
                self.logger.success(f"扫描完成: {total_files} 个文件, {hardlinked_files} 个有硬链接")
            
            return True, result, ""
            
        except Exception as e:
            error_msg = f"扫描失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, {}, error_msg
    
    def export_scan_to_csv(self, scan_result: Dict, output_path: str) -> Tuple[bool, str]:
        """导出扫描结果到CSV(UTF-8编码)"""
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        try:
            inode_map = scan_result.get('inode_map', {})
            
            # CSV头部带BOM标记,确保Excel正确识别UTF-8
            csv_lines = ['\ufeff文件路径,硬链接数,inode号,文件大小(MB),所有关联路径']
            
            for inode, file_list in inode_map.items():
                if len(file_list) > 1:
                    for file_info in file_list:
                        path = file_info['path']
                        size_mb = file_info['size'] / (1024 * 1024)
                        all_paths = ';'.join([f['path'] for f in file_list])
                        
                        csv_lines.append(
                            f'"{path}",{len(file_list)},{inode},{size_mb:.2f},"{all_paths}"'
                        )
            
            for inode, file_list in inode_map.items():
                if len(file_list) == 1:
                    file_info = file_list[0]
                    path = file_info['path']
                    size_mb = file_info['size'] / (1024 * 1024)
                    
                    csv_lines.append(
                        f'"{path}",1,{inode},{size_mb:.2f},"{path}"'
                    )
            
            csv_content = '\n'.join(csv_lines)
            
            # 使用echo命令并指定UTF-8编码写入
            # 先将内容base64编码避免特殊字符问题
            csv_bytes = csv_content.encode('utf-8')
            csv_b64 = base64.b64encode(csv_bytes).decode('ascii')
            
            cmd = f"echo '{csv_b64}' | base64 -d > '{output_path}'"
            
            success, output, error = self.ssh.execute_command(cmd)
            
            if not success:
                return False, f"导出CSV失败:{error}"
            
            if self.logger:
                self.logger.success(f"CSV已保存: {output_path}")
            
            return True, f"CSV已保存到:{output_path}"
            
        except Exception as e:
            error_msg = f"导出CSV失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg