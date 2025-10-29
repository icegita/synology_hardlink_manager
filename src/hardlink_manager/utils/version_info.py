try:
    # ----------------------------------------------------
    # 版本信息结构 (仅供 pyinstaller-versionfile 等工具使用)
    # ----------------------------------------------------
    VSVersionInfo(
      ffi=FixedFileInfo(
        # 文件版本：主, 次, 修订, 内部
        filevers=(1, 5, 0, 0),
        # 产品版本：主, 次, 修订, 内部
        prodvers=(1, 5, 0, 0),
        mask=0x3f,
        flags=0x0,
        OS=0x4,
        fileType=0x1,
        subtype=0x0,
        date=(0, 0)
        ),
      kids=[
        StringFileInfo(
          [
          StringTable(
            '080404b0', # 简体中文 (0804) + Unicode (04b0)
            [
            StringStruct('CompanyName', 'iCeGiTa'),
            StringStruct('FileDescription', '群晖硬链接管理助手'),
            StringStruct('FileVersion', '1.5.0.0'),
            StringStruct('InternalName', 'synology_hardlink_manager'),
            # StringStruct('LegalCopyright', 'Copyright © 2025 iCeGiTa. All rights reserved.'),
            StringStruct('ProductName', '群晖硬链接管理助手'),
            StringStruct('ProductVersion', '1.5.0.0')])
          ]),
        VarFileInfo([VarStruct('Translation', [0x804, 1200])])
      ]
    )

except NameError:
    # 如果找不到 VSVersionInfo 等定义，则忽略此结构。
    # 这在应用程序正常运行时发生。
    pass
    
# ----------------------------------------------------
# 方便应用内代码自动提取的版本常量
# ----------------------------------------------------

APP_NAME = "Synology Hardlink Manager  |  群晖硬链接管理助手"
AUTHOR = "iCeGiTa"
VERSION_MAJOR_MINOR = "1.5"
FULL_VERSION = "1.5.0.0"