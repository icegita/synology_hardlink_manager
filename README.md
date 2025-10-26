# Synology Hardlink Manager

一个通过 SSH 连接群晖 NAS，管理文件硬链接的 GUI 工具。

## 功能特性

### 🔗 硬链接管理
- 查看文件的硬链接数量和所有硬链接路径
- 创建硬链接（粘贴为硬链接）
- 全盘扫描硬链接并生成报告
- 删除文件时的硬链接警告

### 📁 文件管理
- 类似 Windows 资源管理器的界面
- 目录树浏览
- 文件复制、剪切、粘贴、删除、重命名
- 多选文件（Ctrl/Shift/复选框）
- 新建文件夹

### 🎨 界面特性
- 深色/浅色主题切换
- 实时操作日志（可折叠）
- 前进/后退/上级目录导航
- 面包屑路径导航
- 完整的右键菜单

### ⚡ 性能优化
- 异步文件加载
- 目录内容缓存
- 自动排除系统文件夹
- 错误自动重试机制

## 安装

### 前置要求

- Python 3.9+
- UV 包管理器
- Windows 操作系统

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd synology_hardlink_manager
```

2. **安装 UV**（如果未安装）
```bash
# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

3. **创建虚拟环境并安装依赖**
```bash
uv venv
.venv\Scripts\Activate.ps1  # Windows PowerShell
uv pip install -e .
```

4. **运行程序**
```bash
python start.py
```

## 使用说明

### 连接到群晖 NAS

1. 启动程序后，会自动弹出连接对话框
2. 输入群晖的 IP 地址、端口（默认22）、用户名和密码
3. 点击"测试连接"验证连接
4. 点击"连接"开始使用

### 文件操作

#### 基础操作
- **浏览文件**: 点击左侧目录树或双击文件夹进入
- **选择文件**: 单击选中，Ctrl+单击多选，Shift+单击范围选择
- **复制文件**: 选中文件后按 `Ctrl+C` 或右键 > 复制
- **粘贴文件**: 进入目标目录后按 `Ctrl+V` 或右键 > 粘贴
- **删除文件**: 选中后按 `Delete` 或右键 > 删除
- **重命名**: 选中文件后按 `F2` 或右键 > 重命名

#### 硬链接操作
- **查看硬链接**: 双击文件或按 `Ctrl+H` 或右键 > 查询硬链接
- **创建硬链接**: 复制文件后，在目标目录按 `Ctrl+Shift+V` 或右键 > 粘贴为硬链接
- **扫描硬链接**: 菜单 > 工具 > 扫描硬链接

### 快捷键

| 快捷键 | 功能 |
|--------|------|
| `Ctrl+C` | 复制 |
| `Ctrl+X` | 剪切 |
| `Ctrl+V` | 粘贴 |
| `Ctrl+Shift+V` | 粘贴为硬链接 |
| `Delete` | 删除 |
| `F2` | 重命名 |
| `Ctrl+N` | 新建文件夹 |
| `Ctrl+A` | 全选 |
| `Ctrl+H` | 查询硬链接 |
| `F5` | 刷新 |
| `Alt+←` | 后退 |
| `Alt+→` | 前进 |
| `Alt+↑` | 上级目录 |
| `Ctrl+L` | 聚焦地址栏 |
| `Ctrl+Q` | 退出程序 |

## 配置

首次运行会在项目根目录生成 `config.ini` 配置文件。

### 配置项说明

```ini
[Connection]
host = 192.168.1.100        # 群晖IP地址
port = 22                   # SSH端口
username = admin            # SSH用户名
save_password = false       # 是否保存密码

[Settings]
default_path = /volume1/Media    # 默认打开路径
min_scan_size_mb = 300          # 扫描最小文件大小（MB）
cache_timeout = 300             # 缓存超时时间（秒）
exclude_system_folders = true   # 是否排除系统文件夹

[UI]
theme = dark                    # 主题（light/dark）
window_width = 1200             # 窗口宽度
window_height = 700             # 窗口高度
log_panel_height = 120          # 日志面板高度
log_panel_collapsed = false     # 日志面板是否折叠

[Logging]
max_logs = 500                  # 最大日志条数
auto_scroll = true              # 自动滚动到最新日志

[Excluded]
# 扫描时排除的系统文件夹
paths = /@database,/@eaDir,/@tmp,/#recycle,/@appstore,/@docker
```

## 项目结构

```
synology_hardlink_manager/
├── start.py                    # 启动脚本
├── pyproject.toml              # 项目配置
├── config.ini                  # 应用配置（自动生成）
├── README.md                   # 说明文档
│
├── src/hardlink_manager/       # 源码目录
│   ├── main.py                 # 程序入口
│   │
│   ├── core/                   # 核心业务逻辑
│   │   ├── logger.py           # 日志管理
│   │   ├── ssh_manager.py      # SSH连接管理
│   │   ├── file_manager.py     # 文件操作
│   │   ├── hardlink_detector.py # 硬链接检测
│   │   └── cache_manager.py    # 缓存管理
│   │
│   ├── gui/                    # GUI界面
│   │   ├── main_window.py      # 主窗口
│   │   ├── connection_dialog.py # 连接对话框
│   │   ├── toolbar.py          # 工具栏
│   │   ├── directory_tree.py   # 目录树
│   │   ├── file_list.py        # 文件列表
│   │   ├── log_panel.py        # 日志面板
│   │   ├── context_menu.py     # 右键菜单
│   │   ├── hardlink_detail_dialog.py    # 硬链接详情
│   │   ├── delete_confirm_dialog.py     # 删除确认
│   │   ├── scan_dialog.py      # 扫描对话框
│   │   └── theme_manager.py    # 主题管理
│   │
│   └── utils/                  # 工具类
│       ├── config.py           # 配置管理
│       ├── formatter.py        # 格式化工具
│       ├── icon_provider.py    # 图标提供
│       └── async_worker.py     # 异步任务
│
└── tests/                      # 测试目录
```

## 开发

### 依赖管理

```bash
# 添加新依赖
uv pip install package-name

# 更新 pyproject.toml 的 dependencies 列表

# 导出依赖
uv pip freeze > requirements.txt
```

### 运行测试

```bash
pytest tests/
```

### 代码格式化

```bash
black src/
flake8 src/
```

## 常见问题

### 1. 连接失败

**问题**: 无法连接到群晖 NAS

**解决方案**:
- 检查群晖 IP 地址和端口是否正确
- 确认群晖已开启 SSH 服务（控制面板 > 终端机和 SNMP > 启用 SSH 服务）
- 检查防火墙设置
- 确认用户名和密码正确

### 2. 权限不足

**问题**: 无法访问某些文件或目录

**解决方案**:
- 确认 SSH 用户有足够的权限
- 建议使用 admin 账户
- 检查文件和目录的权限设置

### 3. 硬链接创建失败

**问题**: 无法创建硬链接

**解决方案**:
- 硬链接只能在同一文件系统（同一卷）内创建
- 无法为文件夹创建硬链接
- 确认目标路径有写入权限

### 4. 扫描速度慢

**问题**: 全盘扫描耗时很长

**解决方案**:
- 增大"最小文件大小"设置，减少扫描文件数
- 限制扫描范围到特定目录
- 系统文件夹已自动排除

## 技术栈

- **Python**: 3.9+
- **GUI**: tkinter + ttk
- **SSH**: paramiko
- **加密**: cryptography
- **包管理**: uv

## 许可证

MIT License

## 作者

icegita

## 致谢

感谢所有贡献者和用户的支持！

## 更新日志

### v0.1.0 (2024-10-25)

#### 功能
- ✅ SSH 连接管理
- ✅ 文件浏览和基础操作
- ✅ 硬链接查询和管理
- ✅ 全盘扫描硬链接
- ✅ 深色/浅色主题
- ✅ 实时日志系统
- ✅ 异步加载优化
- ✅ 缓存机制

#### 已知问题
- 暂不支持拖拽文件
- 暂不支持文件搜索
- 暂不支持软链接

#### 计划功能
- 文件搜索
- 软链接支持
- 批量重命名
- 文件预览
- 多语言支持