import tkinter as tk
from tkinter import ttk

class NewFolderDialog(tk.Toplevel):
    """自定义新建文件夹对话框，用于替换 simpledialog，确保样式一致"""

    def __init__(self, parent, title, prompt, initial_value="新文件夹"):
        super().__init__(parent)
        
        self.title(title)
        self.transient(parent)
        self.grab_set()  # 模态
        
        # 设置固定尺寸和居中逻辑需要获取屏幕尺寸，但我们先设置初始尺寸
        self.geometry("450x150") # 比重命名小一点，因为文件夹名通常较短
        self.resizable(width=False, height=False) # 固定大小
        self.result = None
        
        # --- 布局和控件 (使用 ttk 控件) ---
        
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill="both", expand=True)

        self.label = ttk.Label(main_frame, text=prompt)
        self.label.pack(anchor='w', pady=(5, 5))

        self.entry_var = tk.StringVar(value=initial_value)
        self.entry = ttk.Entry(main_frame, textvariable=self.entry_var, width=60) 
        self.entry.pack(fill='x', expand=True, padx=(0,0), pady=(0, 10))
        self.entry.focus_set()

        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=5)
        
        button_frame.columnconfigure(0, weight=1) 
        
        self.ok_button = ttk.Button(button_frame, text="确定", command=self._on_ok, width=10)
        self.ok_button.grid(row=0, column=1, padx=5)

        self.cancel_button = ttk.Button(button_frame, text="取消", command=self._on_cancel, width=10)
        self.cancel_button.grid(row=0, column=2, padx=5)

        # 绑定回车键和关闭事件
        self.bind("<Return>", lambda event: self._on_ok())
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        
        # 居中逻辑
        self._center_on_screen()


    def _center_on_screen(self):
        """将窗口居中于屏幕"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        
        # 略微向上偏移 (y_offset)
        y_offset = 50 
        
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2) - y_offset
        y = max(0, y) # 确保不超出屏幕顶部
        
        self.geometry(f'+{x}+{y}')
        

    def _on_ok(self):
        """点击确定按钮或按回车"""
        new_name = self.entry_var.get().strip()
        if not new_name:
            messagebox.showwarning("警告", "文件夹名称不能为空", parent=self)
            return
            
        self.result = new_name
        self.destroy()

    def _on_cancel(self):
        """点击取消按钮或关闭窗口"""
        self.result = None
        self.destroy()
        
    def show(self):
        """显示对话框并等待结果"""
        self.wait_window(self)
        return self.result