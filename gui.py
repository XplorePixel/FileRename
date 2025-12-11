import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from processor import FileReader, FilenameProcessor, Config
import os


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('FileRename 批量重命名工具 v1.0  by Xplorer')
        self.geometry('800x500')

        # 设置窗口图标
        try:
            self.iconbitmap('FR.ico')  # Windows 系统
            # Mac/Linux 系统用：self.iconphoto(True, tk.PhotoImage(file='rename_icon.png'))
        except:
            pass  
        
        self._build_ui()

    def _build_ui(self):
        frm_top = ttk.Frame(self)
        frm_top.pack(fill='x', padx=8, pady=8)

        ttk.Label(frm_top, text='目录:').pack(side='left')
        self.dir_var = tk.StringVar()
        self.dir_entry = ttk.Entry(frm_top, textvariable=self.dir_var, width=60)
        self.dir_entry.pack(side='left', padx=4)
        ttk.Button(frm_top, text='浏览', command=self.browse_dir).pack(side='left')

        options = ttk.Frame(self)
        options.pack(fill='x', padx=8)

        self.remove_spaces_var = tk.BooleanVar()
        self.remove_brackets_var = tk.BooleanVar()
        self.lower_var = tk.BooleanVar()
        self.upper_var = tk.BooleanVar()

        ttk.Checkbutton(options, text='空格->_', variable=self.remove_spaces_var).pack(side='left', padx=6)
        ttk.Checkbutton(options, text='括号->_', variable=self.remove_brackets_var).pack(side='left', padx=6)
        ttk.Checkbutton(options, text='字母转小写', variable=self.lower_var).pack(side='left', padx=6)
        ttk.Checkbutton(options, text='字母转大写', variable=self.upper_var).pack(side='left', padx=6)
        
        prefix_suffix_frame  = ttk.Frame(self)
        prefix_suffix_frame.pack(fill='x', pady=(5, 0)) 

        self.prefix_index = tk.BooleanVar()
        self.prefix_var = tk.StringVar()
        self.prefix_num = tk.StringVar()
        self.suffix_var = tk.StringVar()
        ttk.Label(prefix_suffix_frame, text='前缀:').pack(side='left', padx=(10,2))
    
        ttk.Entry(prefix_suffix_frame, textvariable=self.prefix_var, width=12).pack(side='left')
        ttk.Checkbutton(prefix_suffix_frame, text='前缀编号', 
                        variable=self.prefix_index,
                        command=self._toggle_prefix_num).pack(side='left', padx=6)
        self.prefix_num_entry = ttk.Entry(
            prefix_suffix_frame, 
            textvariable=self.prefix_num, 
            width=4,
            state="disabled"  # 初始禁用，只有勾选后才可用
            )
        self.prefix_num_entry.pack(side='left')
        ttk.Label(prefix_suffix_frame, text='后缀:').pack(side='left', padx=(6,2))
        ttk.Entry(prefix_suffix_frame, textvariable=self.suffix_var, width=12).pack(side='left')

        bottom_opts = ttk.Frame(self)
        bottom_opts.pack(fill='x', padx=8, pady=(6,0))

        ttk.Label(bottom_opts, text='替换映射（old:new,old2:new2）:').pack(side='left')
        self.replace_var = tk.StringVar()
        ttk.Entry(bottom_opts, textvariable=self.replace_var, width=40).pack(side='left', padx=6)

        ttk.Label(bottom_opts, text='扩展名过滤（逗号分隔，如 txt,jpg，可留空）:').pack(side='left', padx=(10,2))
        self.ext_var = tk.StringVar()
        ttk.Entry(bottom_opts, textvariable=self.ext_var, width=18).pack(side='left')

        btns = ttk.Frame(self)
        btns.pack(fill='x', padx=8, pady=8)
        ttk.Button(btns, text='👁️预览', command=self.preview).pack(side='left', padx=6)
        ttk.Button(btns, text='✅ 执行重命名', command=self.do_rename).pack(side='left', padx=6)
        ttk.Button(btns, text='❌ 退出', command=self.quit).pack(side='right')

        # Treeview for preview
        cols = ('orig', 'new')
        self.tree = ttk.Treeview(self, columns=cols, show='headings')
        self.tree.heading('orig', text='原文件名')
        self.tree.heading('new', text='新文件名')
        self.tree.column('orig', width=380)
        self.tree.column('new', width=380)
        self.tree.pack(fill='both', expand=True, padx=8, pady=4)

        status = ttk.Frame(self)
        status.pack(fill='x', padx=8, pady=(0,8))
        self.status_var = tk.StringVar()
        ttk.Label(status, textvariable=self.status_var).pack(side='left')

    def browse_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.dir_var.set(d)

    def _gather_config(self) -> Config:
        replace_map = self._parse_replace_map(self.replace_var.get())
        exts = self._parse_exts(self.ext_var.get())
        cfg = Config(
            remove_spaces=self.remove_spaces_var.get(),
            remove_brackets=self.remove_brackets_var.get(),
            to_lower=self.lower_var.get(),
            to_upper=self.upper_var.get(),
            prefix=self.prefix_var.get(),
            prefix_index=self.prefix_index.get(),
            prefix_num=self.prefix_num.get(),
            suffix=self.suffix_var.get(),
            replace_map=replace_map,
            extensions=exts,
        )
        return cfg
    def _toggle_prefix_num(self):
        """根据前缀编号复选框状态，启用/禁用起始编号输入框"""
        if self.prefix_index.get():
            # 勾选时启用输入框
            self.prefix_num_entry.config(state="normal")
        else:
            # 未勾选时禁用输入框
            self.prefix_num_entry.config(state="disabled")
    def _parse_replace_map(self, text: str) -> dict:
        res = {}
        if not text:
            return res
        pairs = [p.strip() for p in text.split(',') if p.strip()]
        for p in pairs:
            if ':' in p:
                old, new = p.split(':', 1)
                res[old] = new
        return res

    def _parse_exts(self, text: str) -> list:
        if not text:
            return None
        parts = [p.strip().lower() for p in text.split(',') if p.strip()]
        # strip leading dots if provided
        parts = [p[1:] if p.startswith('.') else p for p in parts]
        return parts

    def preview(self):
        d = self.dir_var.get()
        if not d or not os.path.isdir(d):
            messagebox.showerror('错误', '请选择有效目录')
            return
        cfg = self._gather_config()
        reader = FileReader(d, cfg.extensions)
        files = reader.list_files()
        proc = FilenameProcessor(cfg)
        mapping = proc.preview_many(files)

        # clear tree
        for i in self.tree.get_children():
            self.tree.delete(i)

        changed = 0
        for orig, new in mapping.items():
            if orig != new:
                changed += 1
            self.tree.insert('', 'end', values=(orig, new))

        self.status_var.set(f'文件数: {len(files)}，将改变: {changed}')

    def do_rename(self):
        d = self.dir_var.get()
        if not d or not os.path.isdir(d):
            messagebox.showerror('错误', '请选择有效目录')
            return
        # gather mapping from treeview
        items = self.tree.get_children()
        if not items:
            messagebox.showinfo('提示', '请先点击“预览”以生成重命名映射')
            return
        mapping = {}
        changes = 0
        for iid in items:
            orig, new = self.tree.item(iid, 'values')
            mapping[orig] = new
            if orig != new:
                changes += 1

        if changes == 0:
            messagebox.showinfo('提示', '没有需要修改的文件名')
            return

        ok = messagebox.askyesno('确认', f'确定要重命名 {changes} 个文件吗？此操作会修改磁盘上的文件。')
        if not ok:
            return

        cfg = self._gather_config()
        proc = FilenameProcessor(cfg)
        applied = proc.rename_files(d, mapping)

        messagebox.showinfo('完成', f'已重命名 {len(applied)} 个文件')
        # refresh preview
        self.preview()


if __name__ == '__main__':
    app = App()
    app.mainloop()
