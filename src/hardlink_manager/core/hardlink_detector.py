"""
Hardlink detection and query (完整修复版 - 缓存机制+CSV编码)
"""

from typing import List, Tuple, Dict, Optional
import base64
import datetime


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
    def _extract_share_root(self, target_dir: str) -> str:
        """从路径中提取群晖共享文件夹的根目录 (e.g., /volume1/Media)"""
        # 假设群晖路径结构为 /volumeX/ShareName/...
        parts = target_dir.strip('/').split('/')
        if len(parts) >= 2 and parts[0].startswith('volume'):
            # 根目录为 /volumeX/ShareName
            return f"/{parts[0]}/{parts[1]}"
        # 如果不是标准结构，则返回 /volume1 作为保底
        return "/volume1"

    def scan_directory(self, target_dir: str, min_size_mb: int = 300,
                      progress_callback=None) -> Tuple[bool, Dict, str]:
        """扫描指定目录下的文件，并在其共享目录根目录中查询其所有硬链接路径。(修复统计计数)"""
        if not self.ssh.is_connected:
            return False, {}, "未连接到服务器"
        
        try:
            # 1. 确定扫描和搜索的根目录
            search_root = self._extract_share_root(target_dir) # 例如 /volume1/Media
            
            if self.logger:
                self.logger.info(f"开始扫描目标目录: {target_dir}")
                self.logger.info(f"硬链接搜索范围限定在: {search_root}")
                self.logger.info(f"最小文件大小: {min_size_mb} MB")
            
            # 文件大小过滤逻辑 (>= N 字节)
            min_size_bytes = min_size_mb * 1024 * 1024
            find_size_arg_bytes = max(0, min_size_bytes - 1)
            
            if self.logger:
                self.logger.info(f"find 字节阈值: >= {min_size_bytes} 字节 (find -size +{find_size_arg_bytes}c)")

            # --- 第一步：提取目标目录内所有符合条件的大文件 inode ---
            
            exclude_conditions = []
            for excluded in self.EXCLUDED_PATHS:
                exclude_conditions.append(f"-path '{target_dir.rstrip('/')}{excluded}*' -prune -o")
            exclude_str = ' '.join(exclude_conditions)
            
            # 仅扫描 target_dir 及其子目录，获取其所有大文件的 inode
            cmd_get_inodes = (
                f"find '{target_dir}' {exclude_str} "
                f"-type f -size +{find_size_arg_bytes}c "
                f"-printf '%i|%s|%p\\n' 2>/dev/null"
            )
            
            success, output, error = self.ssh.execute_command(cmd_get_inodes, timeout=300)
            
            if not success:
                if self.logger:
                    self.logger.error(f"第一步扫描失败: {error}")
                return False, {}, f"第一步扫描失败:{error}"
            
            lines = output.strip().split('\n')
            
            if not output.strip():
                if self.logger:
                    self.logger.warning("未找到任何满足条件的大文件。")
                return True, {'total_files': 0, 'hardlinked_files': 0, 'inode_map': {}}, ""
            
            # 收集所有独特的 inode 号
            unique_inodes = set()
            for line in lines:
                if not line: continue
                parts = line.split('|', 2)
                if len(parts) != 3: continue
                try:
                    unique_inodes.add(int(parts[0]))
                except ValueError:
                    continue

            # --- 第二步：在共享目录根目录中查询所有关联路径 ---
            
            inode_query = ' -o '.join([f'-inum {i}' for i in unique_inodes])
            if not inode_query: 
                return True, {'total_files': 0, 'hardlinked_files': 0, 'inode_map': {}}, ""

            # 在 search_root 范围内，根据 inode 号查找所有关联路径
            cmd_find_links = (
                f"find '{search_root}' -xdev -type f \\( {inode_query} \\) "
                f"-printf '%i|%s|%p\\n' 2>/dev/null"
            )
            
            success, output_links, error_links = self.ssh.execute_command(cmd_find_links, timeout=300)
            
            if not success:
                if self.logger:
                    self.logger.error(f"第二步查询失败: {error_links}")
                return False, {}, f"第二步查询失败:{error_links}"

            # --- 第三步：整合结果与统计修复 ---
            
            inode_map = {}
            all_link_lines = output_links.strip().split('\n')
            
            for line in all_link_lines:
                if not line: continue
                parts = line.split('|', 2)
                if len(parts) != 3: continue
                
                try:
                    inode = int(parts[0])
                    size = int(parts[1])
                    filepath = parts[2]
                    
                    if inode not in inode_map:
                        inode_map[inode] = []
                    
                    # 避免重复添加路径（如果 find 结果本身有重复）
                    is_new_path = True
                    for entry in inode_map[inode]:
                        if entry['path'] == filepath:
                            is_new_path = False
                            break
                    
                    if is_new_path:
                        inode_map[inode].append({
                            'path': filepath,
                            'size': size,
                        })
                except ValueError:
                    continue

            # 最终筛选：只保留包含源文件路径的 inode 组
            final_inode_map = {}
            target_dir_prefix = target_dir.rstrip('/') + '/'
            
            source_file_count = 0
            hardlinked_source_count = 0

            for inode, file_list in inode_map.items():
                is_source_file = False
                
                # 检查此 inode 组中是否有文件路径在 target_dir 内部
                for file_info in file_list:
                    if file_info['path'].startswith(target_dir_prefix):
                        is_source_file = True
                        break
                
                if is_source_file:
                    final_inode_map[inode] = file_list
                    source_file_count += 1
                    if len(file_list) > 1:
                        hardlinked_source_count += 1
            
            # 使用修正后的统计结果
            result = {
                'total_files': source_file_count,         # 8 个文件
                'hardlinked_files': hardlinked_source_count, # 8 个有硬链接
                'inode_map': final_inode_map,             
            }
            
            if self.logger:
                # 修复日志输出的统计结果
                self.logger.success(f"扫描完成: {source_file_count} 个文件, {hardlinked_source_count} 个有硬链接")
            
            return True, result, ""
            
        except Exception as e:
            error_msg = f"扫描失败:{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, {}, error_msg
    
    def export_scan_to_csv(self, scan_result: Dict, output_path: str, target_dir: str) -> Tuple[bool, str]:
        """导出扫描结果到CSV(UTF-8编码，硬链接路径分列展示)"""
        if not self.ssh.is_connected:
            return False, "未连接到服务器"
        
        target_dir_prefix = target_dir.rstrip('/') + '/' # 用于判断源路径

        try:
            inode_map = scan_result.get('inode_map', {})
            
            # 1. 预处理数据，找出最大的硬链接数 (决定需要的列数)
            max_hardlink_count = 0
            # 存储处理后的数据，方便后续统一生成CSV行
            processed_data = [] 

            for inode, file_list in inode_map.items():
                
                # 找到 Source Path 和 Link Paths
                source_path = None
                link_paths = []
                
                # 遍历文件列表，区分源路径和非源路径
                for file_info in file_list:
                    path = file_info['path']
                    if path.startswith(target_dir_prefix):
                        source_path = path # 找到源文件作为 CSV 行的主路径
                    else:
                        link_paths.append(path) # 非源路径作为关联路径

                if not source_path:
                    continue
                
                hardlink_count = len(file_list)
                
                # 记录最大的硬链接数 (减去源路径本身，得到额外的链接数)
                num_link_columns = hardlink_count - 1
                max_hardlink_count = max(max_hardlink_count, num_link_columns)
                
                file_size = file_list[0]['size']
                size_mb = file_size / (1024 * 1024)

                # 存储这组数据
                processed_data.append({
                    'is_hardlink_group': hardlink_count > 1,
                    'source_path': source_path,
                    'hardlink_count': hardlink_count,
                    'inode': inode,
                    'size_mb': size_mb,
                    'link_paths': link_paths,
                })

            # 2. 动态构建 CSV 头部
            header = ['文件路径', '硬链接数', 'inode号', '文件大小(MB)']
            # 动态添加关联路径列
            for i in range(1, max_hardlink_count + 1):
                header.append(f'关联路径{i}')
                
            csv_lines = [','.join(header)]
            
            # 3. 填充 CSV 行数据，并按硬链接/单文件排序
            hardlink_files_data = [] # 硬链接数 > 1 的文件列表
            single_files_data = []   # 硬链接数 == 1 的文件列表

            for data in processed_data:
                # 基础列数据
                csv_row = [
                    f'"{data["source_path"]}"',
                    str(data["hardlink_count"]),
                    str(data["inode"]),
                    f'"{data["size_mb"]:.2f} MB"',
                ]
                
                # 填充动态关联路径列
                for i in range(max_hardlink_count):
                    if i < len(data['link_paths']):
                        # 如果有路径，则用双引号包围
                        csv_row.append(f'"{data["link_paths"][i]}"')
                    else:
                        # 否则留空，确保列数对齐
                        csv_row.append('')
                
                # 转换为逗号分隔的字符串
                csv_line_str = ','.join(csv_row)

                if data['is_hardlink_group']:
                    hardlink_files_data.append(csv_line_str)
                else:
                    single_files_data.append(csv_line_str)
            
            # 按参考代码的顺序，先硬链接，后普通文件
            csv_lines.extend(hardlink_files_data)
            csv_lines.extend(single_files_data)
            
            csv_content = '\n'.join(csv_lines)
            
            # --- 远程写入 Base64 逻辑 (保持不变) ---
            
            timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            # 不再使用 UTF-8 BOM，避免多次追加导致乱码问题，让用户在 Excel 中手动选择 UTF-8
            # 但是由于您要求编码不变，我们保留上次修复时引入的BOM逻辑以兼容Excel首次打开
            bom = '\ufeff' 
            
            # 当目标文件已存在时，按你要求追加：先空一行，再一行时间戳，再写入新增内容
            append_payload = f"\n{timestamp}\n{csv_content}"
            
            csv_bytes_new = (bom + csv_content).encode('utf-8')
            csv_b64_new = base64.b64encode(csv_bytes_new).decode('ascii')
            
            csv_bytes_append = append_payload.encode('utf-8')
            csv_b64_append = base64.b64encode(csv_bytes_append).decode('ascii')

            # 远端判断并执行：若文件存在则追加(不带BOM)，否则新建(带BOM)
            cmd = (
                f"if [ -f '{output_path}' ]; then "
                f"echo '{csv_b64_append}' | base64 -d >> '{output_path}'; "
                f"else echo '{csv_b64_new}' | base64 -d > '{output_path}'; fi"
            )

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