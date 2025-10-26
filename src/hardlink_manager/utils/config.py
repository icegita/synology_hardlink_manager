"""
Configuration file manager
"""

import configparser
import os
from typing import Any, Optional
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class ConfigManager:
    """配置文件管理器（带密码加密）"""
    
    DEFAULT_CONFIG = {
        'Connection': {
            'host': '192.168.1.100',
            'port': '22',
            'username': 'admin',
            'save_password': 'false',
        },
        'Settings': {
            'default_path': '/volume1/Media',
            'min_scan_size_mb': '300',
            'cache_timeout': '300',
            'exclude_system_folders': 'true',
        },
        'UI': {
            'theme': 'dark',
            'window_width': '1000',
            'window_height': '650',
            'log_panel_height': '120',
            'log_panel_collapsed': 'false',
            'show_hidden_files': 'false',
            'column_widths': 'name:300,size:100,links:80,inode:100,time:180,paths:200',
        },
        'Logging': {
            'max_logs': '500',
            'auto_scroll': 'true',
        },
        'Excluded': {
            'paths': '/@database,/@eaDir,/@tmp,/#recycle,/@appstore,/@docker',
        },
    }
    
    def __init__(self, config_path: str = 'config.ini'):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config = configparser.ConfigParser()
        
        # 初始化加密密钥
        self._init_encryption_key()
        
        # 加载或创建配置
        if os.path.exists(config_path):
            self.load()
        else:
            self.create_default()
    
    def _init_encryption_key(self):
        """初始化加密密钥（基于机器ID）"""
        try:
            # 使用机器特定信息作为盐
            import platform
            machine_id = f"{platform.node()}-{platform.machine()}".encode()
            
            # 使用PBKDF2HMAC生成密钥
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b'synology_hardlink_manager_salt',
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(kdf.derive(machine_id))
            self.cipher = Fernet(key)
        except Exception as e:
            print(f"初始化加密失败: {e}")
            # 使用默认密钥
            self.cipher = Fernet(Fernet.generate_key())
    
    def create_default(self):
        """创建默认配置文件"""
        for section, options in self.DEFAULT_CONFIG.items():
            self.config[section] = options
        
        self.save()
    
    def load(self):
        """加载配置文件"""
        try:
            self.config.read(self.config_path, encoding='utf-8')
            
            # 确保所有必要的section存在
            for section in self.DEFAULT_CONFIG.keys():
                if not self.config.has_section(section):
                    self.config.add_section(section)
                    
        except Exception as e:
            print(f"加载配置失败：{e}，使用默认配置")
            self.create_default()
    
    def save(self):
        """保存配置文件"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                self.config.write(f)
        except Exception as e:
            print(f"保存配置失败：{e}")
    
    def get(self, section: str, option: str, fallback: Any = None) -> str:
        """
        获取配置值
        
        Args:
            section: 配置节
            option: 配置项
            fallback: 默认值
            
        Returns:
            配置值
        """
        try:
            return self.config.get(section, option, fallback=fallback)
        except:
            return fallback
    
    def get_int(self, section: str, option: str, fallback: int = 0) -> int:
        """获取整数配置值"""
        try:
            return self.config.getint(section, option, fallback=fallback)
        except:
            return fallback
    
    def get_bool(self, section: str, option: str, fallback: bool = False) -> bool:
        """获取布尔配置值"""
        try:
            return self.config.getboolean(section, option, fallback=fallback)
        except:
            return fallback
    
    def set(self, section: str, option: str, value: Any):
        """
        设置配置值
        
        Args:
            section: 配置节
            option: 配置项
            value: 配置值
        """
        if not self.config.has_section(section):
            self.config.add_section(section)
        
        self.config.set(section, option, str(value))
    
    def get_excluded_paths(self) -> list:
        """获取排除路径列表"""
        paths_str = self.get('Excluded', 'paths', '')
        return [p.strip() for p in paths_str.split(',') if p.strip()]
    
    def get_column_widths(self) -> dict:
        """获取列宽度配置"""
        widths_str = self.get('UI', 'column_widths', '')
        widths = {}
        
        for item in widths_str.split(','):
            if ':' in item:
                col, width = item.split(':', 1)
                try:
                    widths[col.strip()] = int(width.strip())
                except ValueError:
                    pass
        
        return widths
    
    def set_column_widths(self, widths: dict):
        """设置列宽度配置"""
        widths_list = [f"{col}:{width}" for col, width in widths.items()]
        self.set('UI', 'column_widths', ','.join(widths_list))
    
    def save_password(self, host: str, username: str, password: str):
        """
        保存加密的密码
        
        Args:
            host: 主机地址
            username: 用户名
            password: 密码
        """
        try:
            # 加密密码
            encrypted = self.cipher.encrypt(password.encode())
            encrypted_str = base64.b64encode(encrypted).decode()
            
            # 保存到配置
            key = f"password_{host}_{username}"
            if not self.config.has_section('Passwords'):
                self.config.add_section('Passwords')
            self.config.set('Passwords', key, encrypted_str)
            self.save()
        except Exception as e:
            print(f"保存密码失败: {e}")
    
    def get_password(self, host: str, username: str) -> Optional[str]:
        """
        获取解密的密码
        
        Args:
            host: 主机地址
            username: 用户名
            
        Returns:
            解密的密码，失败返回None
        """
        try:
            key = f"password_{host}_{username}"
            if not self.config.has_section('Passwords'):
                return None
            
            encrypted_str = self.config.get('Passwords', key, fallback=None)
            if not encrypted_str:
                return None
            
            # 解密密码
            encrypted = base64.b64decode(encrypted_str.encode())
            decrypted = self.cipher.decrypt(encrypted)
            return decrypted.decode()
        except Exception as e:
            print(f"获取密码失败: {e}")
            return None
    
    def delete_password(self, host: str, username: str):
        """
        删除保存的密码
        
        Args:
            host: 主机地址
            username: 用户名
        """
        try:
            key = f"password_{host}_{username}"
            if self.config.has_section('Passwords'):
                self.config.remove_option('Passwords', key)
                self.save()
        except Exception as e:
            print(f"删除密码失败: {e}")