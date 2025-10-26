"""
Application entry point
"""

import sys
import tkinter as tk
from tkinter import messagebox
from .gui import MainWindow


def main():
    """主函数"""
    try:
        # 创建并运行主窗口
        app = MainWindow()
        app.run()
        
    except Exception as e:
        # 全局异常处理
        error_msg = f"程序发生错误:\n{str(e)}"
        print(error_msg, file=sys.stderr)
        
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("错误", error_msg)
        except:
            pass
        
        sys.exit(1)


if __name__ == '__main__':
    main()