"""
SSH connection manager
"""

import paramiko
from typing import Optional, Tuple
import socket


class SSHManager:
    """SSH连接管理器"""
    
    def __init__(self, logger=None):
        """
        初始化SSH管理器
        
        Args:
            logger: 日志记录器
        """
        self.ssh_client: Optional[paramiko.SSHClient] = None
        self.sftp_client: Optional[paramiko.SFTPClient] = None
        self.logger = logger
        self.is_connected = False
        
        # 连接信息
        self.host: Optional[str] = None
        self.port: int = 22
        self.username: Optional[str] = None
    
    def connect(self, host: str, port: int, username: str, password: str = None,
                key_filename: str = None, timeout: int = 10) -> Tuple[bool, str]:
        """
        建立SSH连接
        
        Args:
            host: 主机地址
            port: 端口号
            username: 用户名
            password: 密码
            key_filename: 密钥文件路径
            timeout: 超时时间（秒）
            
        Returns:
            (成功标志, 消息)
        """
        try:
            if self.logger:
                self.logger.info(f"正在连接到 {host}:{port}")
            
            # 创建SSH客户端
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # 连接参数
            connect_kwargs = {
                'hostname': host,
                'port': port,
                'username': username,
                'timeout': timeout,
            }
            
            if password:
                connect_kwargs['password'] = password
            if key_filename:
                connect_kwargs['key_filename'] = key_filename
            
            # 建立连接
            self.ssh_client.connect(**connect_kwargs)
            
            # 保存连接信息
            self.host = host
            self.port = port
            self.username = username
            self.is_connected = True
            
            if self.logger:
                self.logger.success(f"已连接到 {host}:{port}")
            
            return True, "连接成功"
            
        except paramiko.AuthenticationException:
            error_msg = "认证失败：用户名或密码错误"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
            
        except paramiko.SSHException as e:
            error_msg = f"SSH错误：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
            
        except socket.timeout:
            error_msg = "连接超时：请检查网络和主机地址"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
            
        except socket.error as e:
            error_msg = f"网络错误：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
            
        except Exception as e:
            error_msg = f"连接失败：{str(e)}"
            if self.logger:
                self.logger.error(error_msg)
            return False, error_msg
    
    def disconnect(self):
        """断开SSH连接"""
        try:
            if self.sftp_client:
                self.sftp_client.close()
                self.sftp_client = None
            
            if self.ssh_client:
                self.ssh_client.close()
                self.ssh_client = None
            
            self.is_connected = False
            
            if self.logger:
                self.logger.info("已断开SSH连接")
                
        except Exception as e:
            if self.logger:
                self.logger.error(f"断开连接时出错：{str(e)}")
    
    def execute_command(self, command: str, timeout: int = 30) -> Tuple[bool, str, str]:
        """
        执行远程命令
        
        Args:
            command: 要执行的命令
            timeout: 超时时间（秒）
            
        Returns:
            (成功标志, 标准输出, 标准错误)
        """
        if not self.is_connected or not self.ssh_client:
            return False, "", "未连接到服务器"
        
        try:
            stdin, stdout, stderr = self.ssh_client.exec_command(command, timeout=timeout)
            
            output = stdout.read().decode('utf-8', errors='ignore')
            error = stderr.read().decode('utf-8', errors='ignore')
            exit_status = stdout.channel.recv_exit_status()
            
            return exit_status == 0, output, error
            
        except socket.timeout:
            return False, "", "命令执行超时"
            
        except Exception as e:
            return False, "", f"执行命令失败：{str(e)}"
    
    def get_sftp(self) -> Optional[paramiko.SFTPClient]:
        """
        获取SFTP客户端
        
        Returns:
            SFTP客户端实例，失败返回None
        """
        if not self.is_connected or not self.ssh_client:
            if self.logger:
                self.logger.error("无法获取SFTP：未连接到服务器")
            return None
        
        try:
            if not self.sftp_client:
                self.sftp_client = self.ssh_client.open_sftp()
            return self.sftp_client
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"获取SFTP失败：{str(e)}")
            return None
    
    def test_connection(self) -> Tuple[bool, str]:
        """
        测试连接是否正常
        
        Returns:
            (成功标志, 消息)
        """
        if not self.is_connected:
            return False, "未连接"
        
        success, output, error = self.execute_command("echo 'test'", timeout=5)
        if success:
            return True, "连接正常"
        else:
            return False, f"连接异常：{error}"
    
    def reconnect(self) -> Tuple[bool, str]:
        """
        重新连接（使用上次的连接信息）
        
        Returns:
            (成功标志, 消息)
        """
        if not self.host or not self.username:
            return False, "无连接信息"
        
        if self.logger:
            self.logger.info("正在尝试重新连接...")
        
        # 注意：重连时无法获取上次的密码，需要外部处理
        return False, "需要重新输入密码"