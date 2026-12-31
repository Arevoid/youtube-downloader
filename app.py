import io
import json
import multiprocessing as mp
import os
from pathlib import Path
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from urllib.request import urlopen

import core

CONFIG = Path(os.getenv('APPDATA', Path.home())) / 'YTDownloader' / 'folder.txt'


PREFS = CONFIG.with_name('preferences.json')


def load_preferences():
    try:
        data = json.loads(PREFS.read_text(encoding='utf8'))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


def default_folder():
    try:
        return CONFIG.read_text(encoding='utf8')
    except OSError:
        pass
    if os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as key:
                return os.path.expandvars(winreg.QueryValueEx(key, '{374DE290-123F-4565-9164-39C4925E467B}')[0])
        except OSError:
            pass
    return str(Path.home() / 'Downloads')


def thumbnail(row, url, results):
    try:
        from PIL import Image
        with urlopen(url, timeout=6) as response:
            img = Image.open(io.BytesIO(response.read(3000000)))
            img.thumbnail((96, 54))
            results.put((row, img.copy()))
    except Exception:
        pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('YouTube 下载助手')
        self.geometry('900x690')
        self.minsize(740, 520)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        self.busy = self.closing = False
        self.images = {}
        self.results = queue.Queue()
        self.folder = tk.StringVar(value=default_folder())
        self.current = tk.BooleanVar(value=True)
        self.quality = tk.StringVar(value=core.QUALITIES[0])
        self.status = tk.StringVar(value='请粘贴链接并解析')
        pad = dict(sticky='ew', padx=16, pady=6)
        ttk.Label(self, text='YouTube 链接（每行一个）').grid(row=0, **pad)
        self.links = tk.Text(self, height=4, wrap='none', font=('Segoe UI', 11))
        self.links.grid(row=1, **pad)
        bar = ttk.Frame(self)
        bar.grid(row=2, **pad)
        self.check = ttk.Checkbutton(bar, text='含播放列表时只下当前视频', variable=self.current)
        self.check.pack(side='left')
        self.parse = ttk.Button(bar, text='解析链接', command=self.analyze)
        self.parse.pack(side='right')
        ttk.Style().configure('Treeview', rowheight=60)
        box = ttk.Frame(self)
        box.grid(row=3, sticky='nsew', padx=16)
        self.tree = ttk.Treeview(box, columns=('title', 'time', 'state'))
        for name, label, width in zip(('#0','title','time','state'), ('封面','标题','时长','状态'), (110,310,80,330)):
            self.tree.heading(name, text=label, anchor='w')
            self.tree.column(name, width=width, stretch=name in ('title','state'))
        scroll = ttk.Scrollbar(box, command=self.tree.yview)
        scroll.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill='both', expand=True)
        path = ttk.Frame(self)
        path.grid(row=4, **pad)
        ttk.Entry(path, textvariable=self.folder, state='readonly').pack(side='left', expand=True, fill='x')
        self.choose = ttk.Button(path, text='保存到…', command=self.select_folder)
        self.choose.pack(side='left')
        ttk.Button(path, text='打开文件夹', command=self.open_folder).pack(side='left')
        prefs = load_preferences()
        extra = ttk.Frame(self)
        extra.grid(row=5, **pad)
        ttk.Label(extra, text='登录状态').pack(side='left')
        self.login = ttk.Combobox(extra, values=core.LOGINS, width=18, state='readonly')
        self.cookiefile = prefs.get('cookiefile', '')
        self.source = prefs.get('login')
        if self.source not in core.LOGINS or not isinstance(self.cookiefile, str):
            self.source, self.cookiefile = core.LOGINS[0], ''
        self.login.set(self.source)
        self.login.pack(side='left', padx=6)
        self.login.bind('<<ComboboxSelected>>', self.select_login)
        self.cc = tk.BooleanVar(value=prefs.get('cc') is True)
        self.cc_check = ttk.Checkbutton(extra, text='同时下载 CC 字幕', variable=self.cc,
                                        command=self.save_preferences)
        self.cc_check.pack(side='left', padx=12)
        ttk.Label(extra, text='字幕语言').pack(side='left')
        self.language = ttk.Combobox(extra, values=list(core.LANGS), width=10, state='readonly')
        lang = prefs.get('language')
        self.language.set(lang if lang in list(core.LANGS) else '中文优先')
        self.language.pack(side='left', padx=6)
        self.language.bind('<<ComboboxSelected>>', self.save_preferences)
        actions = ttk.Frame(self)
        actions.grid(row=6, **pad)
        self.combo = ttk.Combobox(actions, values=core.QUALITIES, textvariable=self.quality, state='readonly')
        self.combo.pack(side='left')
        self.start = ttk.Button(actions, text='下载列表', command=self.download, state='disabled')
        self.start.pack(side='right')
        self.cancel = ttk.Button(actions, text='取消全部', command=self.stop, state='disabled')
        self.cancel.pack(side='right', padx=6)
        self.progress = ttk.Progressbar(self)
        self.progress.grid(row=7, **pad)
        ttk.Label(self, textvariable=self.status, wraplength=690).grid(row=8, **pad)
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.after(100, self.paint)

    def select_login(self, event):
        if self.login.get() == core.LOGINS[-1]:
            path = filedialog.askopenfilename(title='选择 cookies.txt',
                                              filetypes=[('Cookies', '*.txt'), ('所有文件', '*')])
            if not path:
                self.login.set(self.source)
                return
            self.cookiefile = path
        else:
            self.cookiefile = ''
        self.source = self.login.get()
        self.save_preferences()

    def save_preferences(self, event=None):
        data = dict(login=self.source, cookiefile=self.cookiefile,
                    cc=self.cc.get(), language=self.language.get())
        try:
            PREFS.parent.mkdir(parents=True, exist_ok=True)
            PREFS.write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')
        except OSError:
            messagebox.showwarning('提示', '无法记住登录和字幕设置，本次仍可使用。')

    def select_folder(self):
        folder = filedialog.askdirectory(initialdir=self.folder.get())
        if folder:
            self.folder.set(folder)
            try:
                CONFIG.parent.mkdir(parents=True, exist_ok=True)
                CONFIG.write_text(folder, encoding='utf8')
            except OSError:
                messagebox.showwarning('提示', '无法记住目录，本次仍可使用。')

    def open_folder(self):
        try:
            os.makedirs(self.folder.get(), exist_ok=True)
            os.startfile(self.folder.get())
        except OSError:
            messagebox.showerror('提示', '无法打开目录，请重新选择。')

    def paint(self):
        while not self.results.empty():
            row, img = self.results.get()
            if self.tree.exists(row):
                from PIL import ImageTk
                self.images[row] = ImageTk.PhotoImage(img)
                self.tree.item(row, image=self.images[row])
        self.after(100, self.paint)

    def add(self, url, title):
        row = self.tree.insert('', 'end', values=(title, '—', '等待解析' if url else '链接无效'))
        if url:
            self.pending.append((row, url))
        return row

    def analyze(self):
        self.tree.delete(*self.tree.get_children())
        self.images.clear()
        self.pending, self.ready = [], []
        for line in self.links.get('1.0', 'end').splitlines():
            if line.strip():
                self.add(core.normalize(line, self.current.get()), line.strip())
        self.run(None)

    def download(self):
        self.pending = self.ready.copy()
        for row, _ in self.pending:
            self.tree.set(row, 'state', '等待下载')
        self.run(self.folder.get())

    def run(self, folder):
        self.busy = True
        self.cancelled = False
        self.login_error = False
        self.target = folder
        self.success = self.failed = 0
        for widget in (self.parse, self.start, self.choose, self.combo, self.login, self.language, self.cc_check,
                       self.check, self.links):
            widget.configure(state='disabled')
        self.cancel.configure(state='normal')
        self.advance()

    def advance(self):
        if not self.pending or self.cancelled:
            for row, _ in self.pending:
                self.tree.set(row, 'state', '已取消')
            self.busy = False
            if self.closing:
                self.destroy()
                return
            for widget in (self.parse, self.choose, self.cc_check, self.check, self.links):
                widget.configure(state='normal')
            for widget in (self.combo, self.login, self.language):
                widget.configure(state='readonly')
            self.start.configure(state='normal' if self.ready else 'disabled')
            self.cancel.configure(state='disabled')
            summary = f'下载成功 {self.success} 项，失败 {self.failed} 项' if self.target else f'解析到 {len(self.ready)} 个可下载视频'
            if self.login_error:
                summary += '\n' + core.LOGIN_TIP
            self.status.set(('已取消 · ' if self.cancelled else '') + summary)
            if self.target and not self.cancelled:
                if messagebox.askyesno('任务结束', summary + '\n打开保存文件夹？'):
                    self.open_folder()
            return
        self.row, self.url = self.pending.pop(0)
        self.tree.see(self.row)
        self.tree.set(self.row, 'state', '正在下载' if self.target else '正在解析')
        self.progress['value'] = 0
        self.status.set(self.tree.set(self.row, 'title'))
        self.receiver, sender = mp.Pipe(False)
        self.proc = mp.Process(target=core.worker, args=(self.url, self.target, self.quality.get(), sender.send,
                          self.source, self.cookiefile, self.language.get() if self.cc.get() else None))
        self.proc.start()
        sender.close()
        self.after(80, self.poll)

    def poll(self):
        row = self.row
        try:
            while self.receiver.poll():
                event, *data = self.receiver.recv()
                if self.cancelled:
                    continue
                if event == 'entry':
                    self.add(core.normalize('https://youtu.be/'+data[0]), data[1] or data[0])
                elif event == 'meta':
                    self.tree.set(row, 'title', data[0])
                    self.tree.set(row, 'time', data[1] or '—')
                    if data[2]:
                        threading.Thread(target=thumbnail, args=(row, data[2], self.results), daemon=True).start()
                elif event in ('error', 'done'):
                    if event == 'error':
                        state = data[0]
                        self.login_error |= state == core.LOGIN_TIP
                        self.failed += 1
                    elif self.target:
                        state = '已完成'
                        self.success += 1
                        self.progress['value'] = 100
                    elif '/playlist?' in self.url:
                        state = '列表已展开'
                    else:
                        state = '待下载'
                        self.ready.append((row, self.url))
                    self.tree.set(row, 'state', state)
                    self.finish()
                    return
                else:
                    self.tree.set(row, 'state', event)
                    self.progress['value'] = data[0]
                    self.status.set(data[1])
        except (EOFError, OSError):
            self.tree.set(row, 'state', '已取消' if self.cancelled else '任务异常退出，请重试')
            self.failed += int(not self.cancelled)
            self.finish()
            return
        self.after(80, self.poll)

    def finish(self):
        self.receiver.close()
        self.proc.join()
        self.proc.close()
        self.advance()

    def stop(self):
        self.cancelled = True
        if self.proc.is_alive():
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(self.proc.pid), '/T', '/F'],
                               creationflags=subprocess.CREATE_NO_WINDOW)
            if self.proc.is_alive():
                self.proc.terminate()

    def close(self):
        if self.busy:
            self.closing = True
            self.stop()
        else:
            self.destroy()


if __name__ == '__main__':
    mp.freeze_support()
    App().mainloop()
