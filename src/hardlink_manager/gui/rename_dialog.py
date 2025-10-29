import tkinter as tk
from tkinter import ttk

class RenameDialog(tk.Toplevel):
    """自定义重命名对话框，使用 ttk 控件以保持样式兼容性"""

    def __init__(self, parent, title, prompt, initial_value):
        # 继承 tk.Toplevel
        super().__init__(parent)
        
        # 确保窗口标题和模态设置
        self.title(title)
        self.transient(parent)
        self.grab_set()  # 模态
        
        # ✅ 尺寸设置：使用 geometry 强制设置宽度，确保输入框有空间
        self.geometry("550x150") 
        self.result = None
        
        # --- 布局和控件 ---
        
        # 主框架 (使用 ttk.Frame 以继承样式)
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill="both", expand=True)

        # 提示标签：使用 ttk.Label
        # 提示信息改为两行显示，避免标签太长拉伸窗口
        self.label = ttk.Label(main_frame, text=prompt)
        self.label.pack(anchor='w', pady=(5, 0))

        # 当前值标签：显示旧文件名
        self.current_value_label = ttk.Label(main_frame, text=f"(当前名称: {initial_value})")
        self.current_value_label.pack(anchor='w', pady=(0, 5))


        # 输入框：使用 ttk.Entry
        self.entry_var = tk.StringVar(value=initial_value)
        # width=80 用于指导布局管理器分配空间，但 geometry 仍是主导
        self.entry = ttk.Entry(main_frame, textvariable=self.entry_var, width=80) 
        self.entry.pack(fill='x', expand=True, padx=(0,0), pady=(0, 10))
        self.entry.focus_set()

        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=5)
        
        # 按钮居中或靠右
        button_frame.columnconfigure(0, weight=1) # 左侧弹性空间
        
        # 确定按钮：使用 ttk.Button
        self.ok_button = ttk.Button(button_frame, text="确定", command=self._on_ok, width=10)
        self.ok_button.grid(row=0, column=1, padx=5)

        # 取消按钮：使用 ttk.Button
        self.cancel_button = ttk.Button(button_frame, text="取消", command=self._on_cancel, width=10)
        self.cancel_button.grid(row=0, column=2, padx=5)


        # 绑定回车键和关闭事件
        self.bind("<Return>", lambda event: self._on_ok())
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        
    # --- 逻辑方法保持不变 ---

    def _on_ok(self):
        """点击确定按钮或按回车"""
        self.result = self.entry_var.get()
        self.destroy()

    def _on_cancel(self):
        """点击取消按钮或关闭窗口"""
        self.result = None
        self.destroy()
        
    def show(self):
        """显示对话框并等待结果 (居中可选)"""
        # 确保窗口居中
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        # 设置窗口位置（使用 geometry，但只修改位置部分）
        self.geometry(f'+{x}+{y}') 
        
        self.wait_window(self)
        return self.result