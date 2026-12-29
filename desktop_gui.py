"""CDRSA-AI Windows setup. GUI discovery and configuration never open UART."""
import ctypes
import json
import subprocess
from doubao_link import registered_scheme, chat_link, summary
import os
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from serial.tools.list_ports import comports
from desktop_setup import check_path, VERSION, clients, snapshot, plan, deployment, apply, Client
from fixture import detect

NAVY, TEAL, BG, MUTED = "#102640", "#007969", "#f1f5f9", "#52677d"
ROOT = Path(__file__).resolve().parent
PAYLOAD = (ROOT if getattr(sys, "frozen", False) else ROOT / "dist") / "CDRSA-AI.exe"
QUICK = PAYLOAD.with_name("CDRSA-Check.exe")


def label(parent, text, size=10, color=NAVY, bold=False, **kw):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=("Microsoft YaHei UI", size, "bold" if bold else "normal"), **kw)


def button(parent, text, command, primary=False):
    return tk.Button(parent, text=text, bg=TEAL if primary else "#e3ebf4",
                     fg="white" if primary else NAVY, cursor="hand2", relief="flat",
                     padx=13, pady=5, command=command, font=("Microsoft YaHei UI", 10, "bold"))


class Setup:
    def __init__(self, root):
        self.root = root
        self.base = Path(os.environ["LOCALAPPDATA"]) / "CDRSA-AI"
        self.control = tk.BooleanVar()
        self.replace = tk.BooleanVar()
        self.diagnostic = tk.BooleanVar()
        self.extra = []
        root.title("CDRSA-AI  ·  MCP 安装助手")
        root.configure(bg=BG)
        root.option_add("*Font", "{Microsoft YaHei UI} 10")
        head = tk.Frame(root, bg=NAVY, padx=22, pady=13)
        head.pack(fill="x")
        label(head, "CDRSA-AI   /   MCP 安装助手", 15, "white", True).pack(side="left")
        label(head, "WINDOWS    ·    " + VERSION, 9, "#78e4cb", True).pack(side="right")
        bar = tk.Frame(root, bg=BG, padx=18, pady=11)
        bar.pack(side="bottom", fill="x")
        button(bar, "安装到所选客户端", self.install, True).pack(side="right")
        button(bar, "移除配置", lambda: self.install(True)).pack(side="left")
        button(bar, "调用回执", self.history).pack(side="left", padx=4)
        button(bar, "查看路径", self.paths).pack(side="left", padx=8)
        self.count = label(bar, "", color=MUTED)
        self.count.pack(side="right", padx=15)
        canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(root, command=canvas.yview)
        scroll.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        canvas.configure(yscrollcommand=scroll.set)
        root.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-int(e.delta / 120), "units"))
        body = tk.Frame(canvas, bg=BG)
        window = canvas.create_window(0, 0, window=body, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        device = tk.Frame(body, bg="white", padx=15, pady=12)
        device.pack(fill="x", padx=18, pady=(14, 0))
        row = tk.Frame(device, bg="white")
        row.pack(fill="x")
        label(row, "01   控制板", 11, TEAL, True).pack(side="left")
        button(row, "重新检测", self.scan).pack(side="right")
        self.combo = ttk.Combobox(row, state="readonly", width=50)
        self.combo.pack(side="left", fill="x", expand=True, padx=14)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.control.set(False))
        self.check(device, "启用电源和 ROM 短接控制（默认仅 UART）", self.control).pack(anchor="w", pady=(6, 0))
        self.check(device, "只安装连接自检工具（不使用串口，单独注册为 CDRSA-AI-Check）",
                   self.diagnostic).pack(anchor="w")
        section = tk.Frame(body, bg="white", padx=15, pady=10)
        section.pack(fill="x", padx=18, pady=10)
        row = tk.Frame(section, bg="white")
        row.pack(fill="x")
        self.heading = label(row, "", 11, TEAL, True)
        self.heading.pack(side="left")
        button(row, "指定 MCP 文件…", self.custom).pack(side="right")
        self.options = tk.Frame(section, bg="white")
        self.options.pack(fill="x", pady=6)
        self.check(section, "允许备份后替换已有的 CDRSA-AI 同名配置", self.replace).pack(anchor="w")
        label(body, "豆包使用本地自检与摘要分享，未注册云端 MCP。多个客户端请勿同时控制同一板卡。",
              9, MUTED, wraplength=650, justify="left").pack(anchor="w", padx=21, pady=(0, 4))
        self.scan()
        root.update_idletasks()
        w = max(body.winfo_reqwidth() + 60, head.winfo_reqwidth(), bar.winfo_reqwidth()+80)
        h = body.winfo_reqheight() + head.winfo_reqheight() + bar.winfo_reqheight() + 8
        root.geometry(f"{min(w,root.winfo_screenwidth()-40)}x{min(h,root.winfo_screenheight()-100)}")
        root.minsize(min(w, 590), 400)

    def check(self, parent, text, var, color=NAVY):
        return tk.Checkbutton(parent, variable=var, text=text, bg="white", fg=color,
                              activebackground="white", anchor="w", command=self.update)

    def update(self):
        self.count.config(text=f"已选 {len(self.selected())} 项")

    def selected(self):
        return [c for c, v in self.rows if v.get()]

    def scan(self):
        self.control.set(False)
        self.replace.set(False)
        self.boards = detect(comports())
        choices = [f"CH347F    UART0 {b.a}    UART1 {b.b}    ····{b.serial[-4:]}" for b in self.boards]
        self.combo["values"] = choices
        if len(choices) == 1:
            self.combo.current(0)
        else:
            self.combo.set("请选择控制板" if choices else "未找到唯一 A/B 配对，请检查驱动与接线")
        for w in self.options.winfo_children():
            w.destroy()
        found = clients(Path.home(), Path(os.environ["APPDATA"]), self.base.parent)
        self.heading.config(text=f"02   智能体    ·    检测到 {sum(c.found for c in found)} 项")
        self.rows = []
        for i, c in enumerate(self.extra + found):
            var = tk.BooleanVar(value=c in self.extra)
            self.rows.append((c, var))
            self.options.columnconfigure(i % 2, weight=1, uniform="pair")
            self.check(self.options, c.title + ("   ✓ 已检测" if c.found else "   未检测"),
                       var, NAVY if c.found else MUTED).grid(row=i//2, column=i%2, sticky="ew", pady=1)
        self.update()

    def custom(self):
        file = filedialog.askopenfilename(title="选择已有 mcpServers 格式 JSON", filetypes=[("JSON","*.json")])
        if file:
            import json
            try:
                path = Path(file)
                if not isinstance(json.loads(path.read_text(encoding="utf-8-sig"))["mcpServers"], dict):
                    raise ValueError
            except Exception:
                messagebox.showerror("无法识别", "只可选择已有 mcpServers 对象的 JSON 配置。")
                return
            self.extra = [Client("指定文件 · " + path.name[:18], path, True)]
            self.scan()

    def paths(self):
        messagebox.showinfo("所选配置路径", "\n\n".join(f"{c.title}\n{c.path}" for c in self.selected())
                            or "请先勾选智能体。")

    def install(self, remove=False):
        try:
            self.run(remove)
        except Exception as exc:
            messagebox.showerror("已停止", str(exc))

    def history(self):
        logs = []
        for path in [*(self.base / VERSION).glob("*/health.jsonl"), self.base / "Doubao" / VERSION / "health.jsonl"]:
            if path.is_symlink() or not path.is_file():
                continue
            for line in path.read_text(encoding="utf8").splitlines()[-12:]:
                try:
                    event = json.loads(line)
                    logs.append(f"{event['time'][:19]} UTC  {event['client'][:32]}  {event['receipt']}")
                except (TypeError, ValueError, KeyError):
                    continue
        messagebox.showinfo("近期调用 · 客户端自报名称", "\n".join(sorted(logs, reverse=True)[:12])
                            or "暂无 cdrsa_health 调用回执。")

    def doubao(self):
        exe = self.base / "Doubao" / VERSION / "CDRSA-AI.exe"
        data = PAYLOAD.read_bytes()
        existing = snapshot(exe)
        if existing is None:
            apply([(exe, None, data)])
        elif existing != data:
            raise ValueError("豆包自检文件与安装包不符，已停止。")
        test = subprocess.run([str(exe), "--local-health"], timeout=40, capture_output=True,
                              creationflags=subprocess.CREATE_NO_WINDOW, encoding="utf8", errors="replace")
        if test.returncode:
            raise ValueError("豆包本地 MCP 自检失败，未启动对话。")
        event = json.loads(test.stdout)
        if event["hardware_commands"] != 0 or event["version"] != VERSION:
            raise ValueError("自检结果不符。")
        scheme = registered_scheme()
        receipt = event["receipt"]
        text = summary(receipt)
        dialog = tk.Toplevel(self.root)
        dialog.title("豆包 · 本地自检通过")
        dialog.configure(bg="white", padx=18, pady=18)
        dialog.transient(self.root)
        dialog.geometry(f"+{self.root.winfo_rootx()+40}+{self.root.winfo_rooty()+60}")
        label(dialog, "本地自检通过", 13, TEAL, True).pack(anchor="w")
        label(dialog, "仅分享以下摘要，请在豆包中自行确认发送。", color=MUTED).pack(anchor="w", pady=6)
        label(dialog, text, wraplength=430, justify="left").pack(anchor="w", pady=6)
        work = scheme == "doubaowork"
        status = label(dialog, "若未预填，可返回这里复制摘要。" if work else
                       "复制后在豆包输入框按 Ctrl+V，不会自动发送。", color=MUTED)
        status.pack(anchor="w", pady=6)

        def copy_summary():
            dialog.clipboard_clear()
            dialog.clipboard_append(text)
            status.configure(text="已复制摘要，可粘贴到豆包输入框。")

        def open_chat():
            try:
                if not work:
                    copy_summary()
                    os.startfile(chat_link("doubao", receipt))
                    return
                os.startfile(chat_link(scheme, receipt))
                status.configure(text="已请求打开豆包。若未预填，可复制摘要。")
            except OSError:
                status.configure(text="无法打开豆包，请复制摘要。")

        row = tk.Frame(dialog, bg="white")
        row.pack(fill="x", pady=(10, 0))
        button(row, "打开豆包工作并预填" if work else "复制并打开豆包网页版", open_chat, True).pack(side="left")
        button(row, "复制摘要", copy_summary).pack(side="left", padx=6)
        button(row, "关闭", dialog.destroy).pack(side="right")
        dialog.grab_set()

    def run(self, remove):
        targets = self.selected()
        if not targets:
            raise ValueError("请先勾选智能体。")
        files = {}
        paths = {}
        if self.diagnostic.get() and self.control.get():
            raise ValueError("连接自检模式不能启用电源控制。")
        connector = any(c.mode == "connector" for c in targets)
        targets = [c for c in targets if c.mode != "connector"]
        if connector and remove:
            raise ValueError("豆包没有注册 MCP 条目。请取消勾选豆包。")
        if not targets:
            self.doubao()
            return
        if remove:
            exe = self.base / VERSION / "placeholder/CDRSA-AI.exe"
        elif self.diagnostic.get():
            for c in targets:
                payload = QUICK if c.title == "WorkBuddy" else PAYLOAD
                paths[c.path] = check_path(self.base, payload)
                if paths[c.path] not in files:
                    files[paths[c.path]] = payload.read_bytes()
        else:
            index = self.combo.current()
            if index < 0 or self.boards[index] not in detect(comports()):
                raise ValueError("请检查 CH347F 双串口并重新检测。")
            board = self.boards[index]
            exe, files = deployment(self.base, board, self.control.get(), PAYLOAD)
        changes = []
        for path, content in files.items():
            prev = snapshot(path)
            if prev is None:
                changes.append((path, None, content))
            elif prev != content:
                raise ValueError(f"安装副本与预期不符，请检查 {path}")
        pending = []
        for client in targets:
            target_exe = paths[client.path] if paths else exe
            change = plan(client, target_exe, remove, self.replace.get(), self.diagnostic.get())
            if change:
                changes.append(change)
                pending.append(client.title)
        warning = "仅移除本安装器管理的配置，保留服务文件和备份。" if remove else (
            "仅连接自检，工具名 cdrsa_health" if self.diagnostic.get() else f"UART0 {board.a}   UART1 {board.b}   板卡尾号 {board.serial[-4:]}\n" +
            ("启用真实电源与短接控制" if self.control.get() else "仅 UART 收发"))
        if changes and not messagebox.askokcancel("确认配置", warning + "\n\n" +
                "、".join(pending) + "\n\n写入前自动备份。请先结束正在进行的硬件任务，避免客户端重载导致断电。"):
            return
        backups = apply(changes)
        info = f"变更 {len(pending)} 项配置，已备份 {len(backups)} 个文件。\n备份位于配置文件旁。"
        if not remove:
            info += "\n请在安全时重新连接客户端，先查看工具列表。"
            if self.diagnostic.get():
                info += "\n请让智能体调用 CDRSA-AI-Check 的 cdrsa_health，再通过「调用回执」核对。"
            if any(c.title == "WorkBuddy" for c in targets):
                key = "CDRSA-AI-Check" if self.diagnostic.get() else "CDRSA-AI"
                info += (f"\n\nWorkBuddy 请在「连接器」核对 {key} 的命令与参数，"
                         "按客户端提示确认信任并启用。更换路径后可能需要重新确认。"
                         "\n请在新任务中验证，连接成功后仍可能因未受信任而被移除。")
        messagebox.showinfo("配置完成", info)
        if connector:
            self.doubao()


if __name__ == "__main__":
    ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    if "--check" in sys.argv:
        root.withdraw()
        app = Setup(root)
        root.update_idletasks()
        if not PAYLOAD.is_file() or not QUICK.is_file() or not app.rows:
            raise SystemExit(1)
        root.destroy()
    else:
        Setup(root)
        root.mainloop()
