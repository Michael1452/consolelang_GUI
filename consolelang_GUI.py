#!/usr/bin/env python3
"""
ConsoleLang GUI - Universal Terminal-Controlling App
Supports: Windows, macOS, Linux.
Features: Full UI Customization (Colors, Fonts), Cross-platform, Settings, Extract.
"""

import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import tkinter as tk
import platform
import socket
import datetime
import zipfile
import tarfile
from tkinter import ttk, simpledialog, messagebox, filedialog, colorchooser
from tkinter.scrolledtext import ScrolledText

# --- OS Detection & DPI Fixes ---
IS_WINDOWS = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")

if IS_WINDOWS:
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "consolelang.json")
NO_WINDOW = 0x08000000 if IS_WINDOWS else 0

# --- Default Settings ---
DEFAULT_COLORS = {
    "bg": "#1e1e1e",
    "fg": "#d4d4d4",
    "user_cmd": "#569cd6",
    "system": "#4ec9b0",
    "error": "#f44747",
    "warning": "#dcdcaa",
    "success": "#89d185"
}
DEFAULT_FONT = {"family": "Consolas", "size": 11}

# Command Metadata
COMMAND_INFO = {
    "help": {"func": "Shows the help menu.", "usage": "help"},
    "list": {"func": "Lists files/folders in the current directory.", "usage": "list\nAliases: ls, ll, la"},
    "dir": {"func": "Changes the working directory.", "usage": "dir [path]\ndir (goes back)\ndir ~ (goes home)\nAlias: cd"},
    "find": {"func": "Finds files/folders containing text.", "usage": "find <text>\nAlias: where"},
    "open": {"func": "Opens a file with its default app.", "usage": "open <filename>\nAlias: start"},
    "remove": {"func": "Deletes a file or folder permanently.", "usage": "remove <name>\nAliases: rm, del, delete"},
    "copy": {"func": "Copies a file or folder.", "usage": "copy <src> <dst>\nAlias: cp"},
    "move": {"func": "Moves or renames a file/folder.", "usage": "move <src> <dst>\nAlias: mv"},
    "mkdir": {"func": "Creates a new folder.", "usage": "mkdir <name>\nAlias: md"},
    "cat": {"func": "Reads and prints the contents of a file.", "usage": "cat <file>\nAlias: type"},
    "download": {"func": "Downloads a file from the internet.", "usage": "download <url>\nAliases: wget, curl"},
    "extract": {"func": "Extracts a .zip or .tar archive.", "usage": "extract <file>\nextract <file> <target_dir>\nAliases: unzip, untar"},
    "kill": {"func": "Forcefully kills a running process.", "usage": "kill <exe_name>\nAlias: taskkill, pkill"},
    "ps": {"func": "Lists all currently running processes.", "usage": "ps\nAliases: tasklist"},
    "ip": {"func": "Shows your local IP address.", "usage": "ip\nAlias: ifconfig"},
    "sysinfo": {"func": "Shows OS, CPU, and Python version.", "usage": "sysinfo"},
    "pwd": {"func": "Shows the current working directory.", "usage": "pwd"},
    "echo": {"func": "Prints text to the console.", "usage": "echo <text>"},
    "clear": {"func": "Clears the screen.", "usage": "clear\nAlias: cls"},
    "date": {"func": "Shows the current date and time.", "usage": "date"},
    "df": {"func": "Shows disk space usage.", "usage": "df\nAlias: diskspace"},
    "ping": {"func": "Tests network connectivity.", "usage": "ping <website>"},
    "restart": {"func": "Restarts the computer.", "usage": "restart\nAlias: reboot"},
    "shutdown": {"func": "Turns off the computer.", "usage": "shutdown\nAlias: poweroff"},
    "sleep": {"func": "Puts the computer to sleep.", "usage": "sleep\nAlias: suspend"},
    "lock": {"func": "Locks the computer screen.", "usage": "lock"},
    "whoami": {"func": "Shows the current logged-in user.", "usage": "whoami"},
    "hostname": {"func": "Shows the computer's network name.", "usage": "hostname"},
    "env": {"func": "Shows all environment variables.", "usage": "env"},
}

COMMANDS = {
    "help": 0, "list": 0, "dir": -1, "find": 1, "open": 1, "remove": 1,
    "copy": 2, "move": 2, "mkdir": 1, "cat": 1, "download": 1, "extract": -1, "kill": 1,
    "ps": 0, "ip": 0, "sysinfo": 0, "pwd": 0, "echo": -1, "clear": 0,
    "date": 0, "df": 0, "ping": 1, "restart": 0, "shutdown": 0, "sleep": 0, "lock": 0,
    "whoami": 0, "hostname": 0, "env": 0
}

ALIASES = {
    "cd": "dir", "chdir": "dir", "ls": "list", "ll": "list", "la": "list",
    "rm": "remove", "del": "remove", "erase": "remove", "delete": "remove",
    "cp": "copy", "mv": "move", "md": "mkdir", "type": "cat", "read": "cat",
    "whereami": "pwd", "wget": "download", "curl": "download", "reboot": "restart", 
    "pkill": "kill", "taskkill": "kill", "start": "open", "where": "find", "locate": "find",
    "tasklist": "ps", "ifconfig": "ip", "ipconfig": "ip", "cls": "clear", "diskspace": "df",
    "poweroff": "shutdown", "suspend": "sleep",
    "unzip": "extract", "untar": "extract"
}

FLAG_RE = re.compile(r"^-[aps]+$")
TOKEN_RE = re.compile(r'"([^"]*)"|(\S+)')

# ---------------------------------------------------------------- ToolTip ---
class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tipwindow = None
        self.id = None
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)
        self.widget.bind("<ButtonPress>", self.leave)

    def enter(self, event=None): self.schedule()
    def leave(self, event=None):
        self.unschedule()
        self.hidetip()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(400, self.showtip)

    def unschedule(self):
        id = self.id
        self.id = None
        if id: self.widget.after_cancel(id)

    def showtip(self, event=None):
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + 20
        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(1)
        tw.wm_geometry("+%d+%d" % (x, y))
        
        frame = ttk.Frame(tw, borderwidth=1, relief="solid")
        frame.pack()
        label = tk.Label(frame, text=self.text, justify=tk.LEFT, background="#ffffe0", 
                         foreground="#000000", font=("Consolas", 9), padx=5, pady=5)
        label.pack()

    def hidetip(self):
        tw = self.tipwindow
        self.tipwindow = None
        if tw: tw.destroy()

# ---------------------------------------------------------------- parsing ---
def tokenize(line):
    out = []
    for m in TOKEN_RE.finditer(line):
        out.append(m.group(1) if m.group(1) is not None else m.group(2))
    return out

def parse(line):
    tokens = tokenize(line)
    if not tokens: raise SyntaxError("empty command")
    flags, words = set(), []
    for t in tokens:
        if FLAG_RE.match(t):
            flags.update(t[1:])
        else:
            words.append(t)
    if not words: raise SyntaxError("no command given")
    
    raw_cmd = words[0].lower()
    cmd = ALIASES.get(raw_cmd, raw_cmd)
    
    if cmd not in COMMANDS:
        raise SyntaxError(f"unknown command '{raw_cmd}'")
    args = words[1:]
    expected = COMMANDS[cmd]
    if expected != -1 and len(args) != expected:
        raise SyntaxError(f"'{cmd}' takes {expected} argument(s), got {len(args)}")
    return cmd, args, flags

# ------------------------------------------------------------- translation ---
def translate(cmd, args):
    a = args[0] if args else None
    py_cmds = ("dir", "remove", "open", "help", "copy", "move", "mkdir", "cat", 
               "pwd", "ip", "sysinfo", "clear", "echo", "date", "lock", "whoami", "hostname", "env", "df", "extract")
    if cmd in py_cmds: return None

    if IS_WINDOWS:
        if cmd == "list": return ["cmd", "/c", "dir"]
        if cmd == "find": return ["cmd", "/c", "dir", "/s", "/b", f"*{a}*"]
        if cmd == "download":
            url = a if re.match(r"^[a-z]+://", a, re.I) else "https://" + a
            name = a.rstrip("/").split("/")[-1] or "download.bin"
            if shutil.which("curl"): return ["curl", "-L", "--fail", "-o", name, url]
            safe_url, safe_name = url.replace("'", "''"), name.replace("'", "''")
            return ["powershell", "-NoProfile", "-Command", f"Invoke-WebRequest -Uri '{safe_url}' -OutFile '{safe_name}'"]
        if cmd == "restart": return ["shutdown", "/r", "/t", "0"]
        if cmd == "shutdown": return ["shutdown", "/s", "/t", "0"]
        if cmd == "sleep": return ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]
        if cmd == "kill": return ["taskkill", "/f", "/t", "/im", a]
        if cmd == "ps": return ["tasklist"]
        if cmd == "ping": return ["ping", "-n", "4", a]

    elif IS_MAC:
        if cmd == "list": return ["ls", "-la"]
        if cmd == "find": return ["find", ".", "-name", f"*{a}*"]
        if cmd == "download": return ["curl", "-L", "--fail", "-o", a.rstrip("/").split("/")[-1] or "download.bin", a if re.match(r"^[a-z]+://", a, re.I) else "https://" + a]
        if cmd == "restart": return ["osascript", "-e", 'tell app "System Events" to restart']
        if cmd == "shutdown": return ["osascript", "-e", 'tell app "System Events" to shut down']
        if cmd == "sleep": return ["pmset", "sleepnow"]
        if cmd == "kill": return ["killall", a]
        if cmd == "ps": return ["ps", "aux"]
        if cmd == "ping": return ["ping", "-c", "4", a]

    else: # Linux
        if cmd == "list": return ["ls", "-la"]
        if cmd == "find": return ["find", ".", "-name", f"*{a}*"]
        if cmd == "download": return ["curl", "-L", "--fail", "-o", a.rstrip("/").split("/")[-1] or "download.bin", a if re.match(r"^[a-z]+://", a, re.I) else "https://" + a]
        if cmd == "restart": return ["systemctl", "reboot"]
        if cmd == "shutdown": return ["systemctl", "poweroff"]
        if cmd == "sleep": return ["systemctl", "suspend"]
        if cmd == "kill": return ["pkill", "-9", "-f", a]
        if cmd == "ps": return ["ps", "aux"]
        if cmd == "ping": return ["ping", "-c", "4", a]

    raise ValueError(f"unmapped command: {cmd}")

def fmt_cmd(argv):
    if not argv: return "(internal command)"
    if IS_WINDOWS and hasattr(subprocess, "list2cmdline"):
        return subprocess.list2cmdline(argv)
    return " ".join(map(str, argv))

# ------------------------------------------------------------------ config ---
def hash_pw(pw): return hashlib.sha256(pw.encode("utf-8")).hexdigest()

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f: 
                cfg = json.load(f)
                if "settings" not in cfg:
                    cfg["settings"] = {}
                if "colors" not in cfg["settings"]:
                    cfg["settings"]["colors"] = DEFAULT_COLORS.copy()
                if "font" not in cfg["settings"]:
                    cfg["settings"]["font"] = DEFAULT_FONT.copy()
                return cfg
        except Exception: pass
    return {"settings": {"colors": DEFAULT_COLORS.copy(), "font": DEFAULT_FONT.copy()}}

def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f: json.dump(cfg, f, indent=2)
    except Exception as e: print(f"Warning: {e}")

# --------------------------------------------------------------- execution ---
def execute(cmd, args, terminal_argv):
    if cmd == "help":
        msg = "Available Commands:\n"
        for k in sorted(COMMAND_INFO.keys()):
            msg += f"  {k.ljust(10)} - {COMMAND_INFO[k]['func']}\n"
        return 0, msg

    if cmd == "dir":
        if not args: target = ".."
        else:
            raw_target = args[0].lower()
            if raw_target in ("..", "back"): target = ".."
            elif raw_target in ("~", "home"): target = os.path.expanduser("~")
            else: target = args[0]
        try:
            os.chdir(target)
            return 0, f"Changed directory to {os.getcwd()}"
        except OSError as e: return 1, f"cannot change directory: {e}"

    if cmd == "remove":
        target = args[0]
        try:
            if os.path.isdir(target): shutil.rmtree(target)
            else: os.remove(target)
            return 0, f"Successfully removed {target}"
        except Exception as e: return 1, f"Error: {e}"

    if cmd == "copy":
        src, dst = args[0], args[1]
        try:
            if os.path.isdir(src): shutil.copytree(src, dst)
            else: shutil.copy2(src, dst)
            return 0, f"Copied {src} to {dst}"
        except Exception as e: return 1, f"Error: {e}"

    if cmd == "move":
        src, dst = args[0], args[1]
        try:
            shutil.move(src, dst)
            return 0, f"Moved {src} to {dst}"
        except Exception as e: return 1, f"Error: {e}"

    if cmd == "mkdir":
        try:
            os.makedirs(args[0], exist_ok=True)
            return 0, f"Created directory {args[0]}"
        except Exception as e: return 1, f"Error: {e}"

    if cmd == "cat":
        try:
            with open(args[0], "r", encoding="utf-8") as f: content = f.read()
            return 0, f"--- Contents of {args[0]} ---\n{content}"
        except Exception as e: return 1, f"Error reading file: {e}"

    if cmd == "extract":
        src_file = args[0]
        target_dir = args[1] if len(args) > 1 else "."
        if not os.path.exists(src_file): return 1, f"Error: File not found: {src_file}"
        try:
            os.makedirs(target_dir, exist_ok=True)
            if zipfile.is_zipfile(src_file):
                with zipfile.ZipFile(src_file, 'r') as zip_ref: zip_ref.extractall(target_dir)
                return 0, f"Successfully extracted ZIP: {src_file} -> {target_dir}"
            elif tarfile.is_tarfile(src_file):
                with tarfile.open(src_file, 'r:*') as tar_ref: tar_ref.extractall(target_dir)
                return 0, f"Successfully extracted TAR: {src_file} -> {target_dir}"
            else: return 1, f"Error: Unsupported archive format."
        except Exception as e: return 1, f"Extraction error: {e}"

    if cmd == "pwd": return 0, f"Current Directory: {os.getcwd()}"
    
    if cmd == "whoami":
        try: return 0, f"User: {os.getlogin() if hasattr(os, 'getlogin') else os.environ.get('USER', 'Unknown')}"
        except Exception: return 0, f"User: {os.environ.get('USERNAME', os.environ.get('USER', 'Unknown'))}"
            
    if cmd == "hostname": return 0, f"Hostname: {platform.node()}"
    if cmd == "env": return 0, "\n".join([f"{k}={v}" for k, v in os.environ.items()])

    if cmd == "df":
        try:
            total, used, free = shutil.disk_usage(os.path.abspath(os.sep))
            total_gb, used_gb, free_gb = total / (1024**3), used / (1024**3), free / (1024**3)
            return 0, f"Disk Usage:\nTotal: {total_gb:.2f} GB\nUsed:  {used_gb:.2f} GB ({(used/total)*100:.1f}%)\nFree:  {free_gb:.2f} GB"
        except Exception as e: return 1, f"Error reading disk usage: {e}"

    if cmd == "ip":
        try: return 0, f"Hostname: {socket.gethostname()}\nIP Address: {socket.gethostbyname(socket.gethostname())}"
        except Exception as e: return 1, f"Error getting IP: {e}"

    if cmd == "sysinfo":
        return 0, f"OS: {platform.system()} {platform.release()}\nArchitecture: {platform.machine()}\nPython: {platform.python_version()}"

    if cmd == "date": return 0, f"Current Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

    if cmd == "lock":
        try:
            if IS_WINDOWS: subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
            elif IS_MAC: subprocess.run(["/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession", "-suspend"])
            else: subprocess.run(["loginctl", "lock-session"]) if shutil.which("loginctl") else subprocess.run(["xdg-screensaver", "lock"])
            return 0, "Screen locked."
        except Exception as e: return 1, f"Error locking screen: {e}"

    if cmd == "clear": return -999, ""
    if cmd == "echo": return 0, " ".join(args)

    if cmd == "open":
        target = args[0]
        try:
            if IS_WINDOWS: os.startfile(target)
            elif IS_MAC: subprocess.run(["open", target], check=True)
            else: subprocess.run(["xdg-open", target], check=True)
            return 0, f"Successfully opened {target}"
        except Exception as e: return 1, f"Error: {e}"
            
    if not terminal_argv: return 1, "nothing to execute"

    env = os.environ.copy()
    env["LANG"] = "en_US.UTF-8"
    env["LC_ALL"] = "en_US.UTF-8"
    env["PYTHONIOENCODING"] = "utf-8"

    actual_argv = terminal_argv
    if IS_WINDOWS:
        if terminal_argv[0].lower() == "cmd" and len(terminal_argv) > 2 and terminal_argv[1] == "/c":
            actual_argv = ["cmd", "/c", "chcp 437 >nul && " + " ".join(terminal_argv[2:])]

    try:
        kwargs = {"capture_output": True, "text": True, "timeout": 900, "env": env, "errors": "replace"}
        if IS_WINDOWS: kwargs["creationflags"] = NO_WINDOW
        p = subprocess.run(actual_argv, **kwargs)
        out = ((p.stdout or "") + (p.stderr or "")).strip()
        return p.returncode, out
    except Exception as e: return 1, str(e)

# ------------------------------------------------------------ settings window ---
class SettingsWindow(tk.Toplevel):
    def __init__(self, parent, cfg):
        super().__init__(parent)
        self.title("Settings & Customization")
        self.geometry("480x600")
        self.resizable(False, False)
        self.cfg = cfg
        self.transient(parent)
        self.grab_set()

        # Notebook (Tabs)
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # --- Tab 1: General & Layout ---
        tab_general = ttk.Frame(notebook, padding=10)
        notebook.add(tab_general, text="General")
        
        s = cfg.get("settings", {})
        self.var_a = tk.BooleanVar(value=s.get("allow_a", True))
        self.var_p = tk.BooleanVar(value=s.get("allow_p", True))
        self.var_s = tk.BooleanVar(value=s.get("allow_s", True))

        ttk.Label(tab_general, text="Feature Toggles", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
        ttk.Checkbutton(tab_general, text="Allow -a (Instant execution without confirmation)", variable=self.var_a).pack(anchor="w", pady=4)
        ttk.Checkbutton(tab_general, text="Allow -p (Password bypass on verified session)", variable=self.var_p).pack(anchor="w", pady=4)
        ttk.Checkbutton(tab_general, text="Allow -s (Silent mode, skip progress bar)", variable=self.var_s).pack(anchor="w", pady=4)

        # --- Tab 2: Appearance (Colors & Fonts) ---
        tab_appearance = ttk.Frame(notebook, padding=10)
        notebook.add(tab_appearance, text="Appearance")

        colors = s.get("colors", DEFAULT_COLORS)
        font = s.get("font", DEFAULT_FONT)

        # Fonts
        frm_font = ttk.LabelFrame(tab_appearance, text="Font Settings", padding=10)
        frm_font.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(frm_font, text="Family:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.var_font_family = tk.StringVar(value=font["family"])
        ttk.Combobox(frm_font, textvariable=self.var_font_family, values=["Consolas", "Courier New", "Fira Code", "Ubuntu Mono", "Monospace"], width=15).grid(row=0, column=1, sticky="w", padx=5, pady=5)
        
        ttk.Label(frm_font, text="Size:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.var_font_size = tk.IntVar(value=font["size"])
        ttk.Spinbox(frm_font, from_=8, to=30, textvariable=self.var_font_size, width=5).grid(row=0, column=3, sticky="w", padx=5, pady=5)

        # Colors
        frm_colors = ttk.LabelFrame(tab_appearance, text="Color Palette", padding=10)
        frm_colors.pack(fill=tk.BOTH, expand=True)
        
        self.color_vars = {}
        color_labels = [
            ("bg", "Background Color"),
            ("fg", "Default Text Color"),
            ("user_cmd", "User Command Color"),
            ("system", "System Messages Color"),
            ("error", "Error Messages Color"),
            ("warning", "Warning Messages Color"),
            ("success", "Success Messages Color")
        ]

        for idx, (key, label) in enumerate(color_labels):
            ttk.Label(frm_colors, text=label).grid(row=idx, column=0, sticky="w", pady=5)
            self.color_vars[key] = tk.StringVar(value=colors.get(key, DEFAULT_COLORS[key]))
            
            # Color Button
            btn = tk.Button(frm_colors, bg=colors.get(key, DEFAULT_COLORS[key]), width=4, relief="sunken", command=lambda k=key: self._pick_color(k))
            btn.grid(row=idx, column=1, sticky="w", padx=10)
            self.color_vars[key + "_btn"] = btn

        # --- Save Button ---
        ttk.Button(self, text="Save & Apply", command=self._save).pack(pady=10)

    def _pick_color(self, key):
        color = colorchooser.askcolor(title=f"Select {key} color", color=self.color_vars[key].get())[1]
        if color:
            self.color_vars[key].set(color)
            self.color_vars[key + "_btn"].configure(bg=color)

    def _save(self):
        if "settings" not in self.cfg: self.cfg["settings"] = {}
        self.cfg["settings"]["allow_a"] = self.var_a.get()
        self.cfg["settings"]["allow_p"] = self.var_p.get()
        self.cfg["settings"]["allow_s"] = self.var_s.get()
        
        self.cfg["settings"]["font"] = {
            "family": self.var_font_family.get(),
            "size": self.var_font_size.get()
        }
        
        self.cfg["settings"]["colors"] = {k: v.get() for k, v in self.color_vars.items() if not k.endswith("_btn")}
        
        save_config(self.cfg)
        
        # Notify main app to apply theme
        if hasattr(self.master, "apply_theme"):
            self.master.apply_theme()
            
        self.destroy()

# ------------------------------------------------------------ confirm dialog ---
class ConfigDialog(tk.Toplevel):
    def __init__(self, parent, cmd, args, terminal_argv, cfg, need_pw=True):
        super().__init__(parent)
        self.title("Confirm Execution")
        self.resizable(False, False)
        self.result = False
        self.cfg = cfg
        self.need_pw = need_pw
        self.transient(parent)
        self.grab_set() 

        # Apply current theme to dialog
        c = cfg.get("settings", {}).get("colors", DEFAULT_COLORS)
        f = cfg.get("settings", {}).get("font", DEFAULT_FONT)
        self.configure(bg=c["bg"])

        frm = ttk.Frame(self, padding=16)
        frm.grid(row=0, column=0, sticky="nsew")
        r = 0

        ttk.Label(frm, text="Command to execute:").grid(row=r, column=0, sticky="w"); r += 1
        
        action_text = fmt_cmd(terminal_argv) if terminal_argv else f"(internal) {cmd} {' '.join(args)}"
        if cmd == "dir": action_text = f"Change directory to: {args[0] if args else '.. (parent)'}"
        ttk.Label(frm, text=action_text, font=(f["family"], f["size"], "bold"), foreground=c["fg"], background=c["bg"], wraplength=450, justify="left").grid(row=r, column=0, sticky="w", pady=(5, 12)); r += 1

        self.pw_entry = None
        if self.need_pw:
            ttk.Separator(frm).grid(row=r, column=0, sticky="ew", pady=6); r += 1
            if cfg.get("password_hash"):
                ttk.Label(frm, text="Enter Password:").grid(row=r, column=0, sticky="w"); r += 1
                self.pw_entry = ttk.Entry(frm, show="\u2022", width=35)
                self.pw_entry.grid(row=r, column=0, sticky="w", pady=(5, 0)); r += 1
            else:
                ttk.Label(frm, text="First Time Setup: Set a Password").grid(row=r, column=0, sticky="w"); r += 1
                self.pw_entry = ttk.Entry(frm, show="\u2022", width=35)
                self.pw_entry.grid(row=r, column=0, sticky="w", pady=(5, 0)); r += 1
                ttk.Label(frm, text="Confirm Password:").grid(row=r, column=0, sticky="w", pady=(5, 0)); r += 1
                self.pw2_entry = ttk.Entry(frm, show="\u2022", width=35)
                self.pw2_entry.grid(row=r, column=0, sticky="w"); r += 1

        btns = ttk.Frame(frm)
        btns.grid(row=r, column=0, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Cancel (Esc)", command=self._cancel).grid(row=0, column=0, padx=(0, 8))
        self.exec_btn = ttk.Button(btns, text="Execute (Enter)", command=self._run)
        self.exec_btn.grid(row=0, column=1)

        self.bind("<Return>", lambda e: self._run())
        self.bind("<Escape>", lambda e: self._cancel())

        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() // 2) - (self.winfo_width() // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

        if self.need_pw and self.pw_entry: self.pw_entry.focus_set()
        else: self.exec_btn.focus_set()

    def _run(self):
        if self.need_pw:
            pw = self.pw_entry.get()
            if self.cfg.get("password_hash"):
                if hash_pw(pw) != self.cfg["password_hash"]:
                    messagebox.showerror("Error", "Wrong password.", parent=self); return
            else:
                if not pw:
                    messagebox.showerror("Error", "Password cannot be empty.", parent=self); return
                if pw != self.pw2_entry.get():
                    messagebox.showerror("Error", "Passwords do not match.", parent=self); return
                self.cfg["password_hash"] = hash_pw(pw)
                save_config(self.cfg)
        self.result = True
        self.destroy()

    def _cancel(self):
        self.result = False
        self.destroy()

# ------------------------------------------------------------------ main GUI ---
class ConsoleApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        self.withdraw() 
        selected_dir = filedialog.askdirectory(title="Select Working Directory", initialdir=os.getcwd())
        if selected_dir:
            try: os.chdir(selected_dir)
            except Exception as e: pass

        self.cfg = load_config()
        self.session_verified = False
        
        self.title("ConsoleLang GUI (Universal)")
        self._build_ui()
        self.apply_theme()
        
        # --- Restore Window Geometry Safely ---
        s = self.cfg.get("settings", {})
        if "win_x" in s and "win_y" in s and "win_w" in s and "win_h" in s:
            x, y, w, h = s["win_x"], s["win_y"], s["win_w"], s["win_h"]
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            if 0 <= x < screen_w and 0 <= y < screen_h:
                self.geometry(f"{w}x{h}+{x}+{y}")
            else:
                self.geometry("950x650")
        else:
            self.geometry("950x650")

        sash_pos = s.get("sash_pos", 220)
        self.after(100, lambda: self._restore_sash(sash_pos))
        
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.deiconify()

    def apply_theme(self):
        s = self.cfg.get("settings", {})
        colors = s.get("colors", DEFAULT_COLORS)
        font = s.get("font", DEFAULT_FONT)
        
        # Update UI Font if possible (Tkinter does not fully support theme font changes easily)
        # But we can update the console perfectly
        self.console.configure(
            bg=colors["bg"], 
            fg=colors["fg"], 
            font=(font["family"], font["size"])
        )
        
        # Update Tags
        self.console.tag_config("user_cmd", foreground=colors["user_cmd"], font=(font["family"], font["size"], "bold"))
        self.console.tag_config("system", foreground=colors["system"], font=(font["family"], font["size"]))
        self.console.tag_config("error", foreground=colors["error"], font=(font["family"], font["size"]))
        self.console.tag_config("warning", foreground=colors["warning"], font=(font["family"], font["size"]))
        self.console.tag_config("success", foreground=colors["success"], font=(font["family"], font["size"]))

    def _restore_sash(self, pos):
        try: self.paned.sashpos(0, pos)
        except: pass

    def _on_close(self):
        if "settings" not in self.cfg: self.cfg["settings"] = {}
        self.cfg["settings"]["win_x"] = self.winfo_x()
        self.cfg["settings"]["win_y"] = self.winfo_y()
        self.cfg["settings"]["win_w"] = self.winfo_width()
        self.cfg["settings"]["win_h"] = self.winfo_height()
        try: self.cfg["settings"]["sash_pos"] = self.paned.sashpos(0)
        except: pass
        save_config(self.cfg)
        self.destroy()

    def _build_ui(self):
        ui_font = ("Segoe UI", 10) if IS_WINDOWS else ("Helvetica", 11)
        
        self.paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        left_frame = ttk.Frame(self.paned, width=220)
        self.paned.add(left_frame, weight=1)
        
        ttk.Label(left_frame, text="Available Commands", font=(ui_font[0], 11, "bold")).pack(pady=(5, 5), anchor="w")
        ttk.Label(left_frame, text="(Hover for usage, Click to insert)", font=ui_font, foreground="#666").pack(pady=(0, 10), anchor="w")
        
        self.canvas = tk.Canvas(left_frame, borderwidth=0, background="#f0f0f0")
        scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._bind_scroll(self.canvas)
        self._bind_scroll(self.scrollable_frame)

        for cmd_name in sorted(COMMAND_INFO.keys()):
            info = COMMAND_INFO[cmd_name]
            lbl = ttk.Label(self.scrollable_frame, text=cmd_name, font=("Consolas", 11, "bold"), cursor="hand2", foreground="#005a9e")
            lbl.pack(anchor="w", padx=10, pady=4)
            self._bind_scroll(lbl)
            ToolTip(lbl, f"Function: {info['func']}\nUsage:\n{info['usage']}")
            lbl.bind("<Button-1>", lambda e, c=cmd_name: self._insert_command(c))

        right_frame = ttk.Frame(self.paned)
        self.paned.add(right_frame, weight=4)

        input_frame = ttk.Frame(right_frame)
        input_frame.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(input_frame, text="cl>", font=("Consolas", 12, "bold")).pack(side=tk.LEFT, padx=(0, 5))
        
        self.input_var = tk.StringVar()
        self.entry = ttk.Entry(input_frame, textvariable=self.input_var, font=("Consolas", 12))
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.entry.bind("<Return>", lambda e: self.run_command())
        self.entry.focus_set()

        self.btn_settings = ttk.Button(input_frame, text="⚙️", width=3, command=self._open_settings)
        self.btn_settings.pack(side=tk.RIGHT, padx=(5, 0))
        ToolTip(self.btn_settings, "Open Settings")

        self.btn_run = ttk.Button(input_frame, text="Run", command=self.run_command)
        self.btn_run.pack(side=tk.RIGHT)

        path_frame = ttk.Frame(right_frame)
        path_frame.pack(fill=tk.X, pady=(0, 10))
        self.cwd_var = tk.StringVar(value=f"CWD: {os.getcwd()}")
        ttk.Label(path_frame, textvariable=self.cwd_var, foreground="#666", font=ui_font).pack(side=tk.LEFT)

        self.console = ScrolledText(right_frame, state="disabled", wrap=tk.WORD)
        self.console.pack(fill=tk.BOTH, expand=True)

        status_frame = ttk.Frame(right_frame)
        status_frame.pack(fill=tk.X, pady=(10, 0))

        self.progress = ttk.Progressbar(status_frame, mode="determinate", length=200)
        self.progress.pack(side=tk.LEFT, padx=(0, 10))
        
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(status_frame, textvariable=self.status_var, font=ui_font).pack(side=tk.LEFT)

        self.log("ConsoleLang GUI initialized.")
        self.log(f"OS Detected: {'Windows' if IS_WINDOWS else 'macOS' if IS_MAC else 'Linux/Other'}")
        self.log(f"Working Directory: {os.getcwd()}")
        self.log("Terminal processes are locked to English output (UTF-8).")
        self.log("Type 'help' for commands, or click ⚙️ to customize.\n")

    def _open_settings(self):
        SettingsWindow(self, self.cfg)

    def _bind_scroll(self, widget):
        widget.bind("<MouseWheel>", self._on_mousewheel)
        widget.bind("<Button-4>", self._on_mousewheel)
        widget.bind("<Button-5>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        if IS_WINDOWS:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        elif IS_MAC:
            self.canvas.yview_scroll(int(-1 * event.delta), "units")
        else: 
            if event.num == 4: self.canvas.yview_scroll(-1, "units")
            elif event.num == 5: self.canvas.yview_scroll(1, "units")

    def _insert_command(self, cmd_name):
        current = self.input_var.get()
        if current and not current.endswith(" "): current += " "
        self.input_var.set(current + cmd_name + " ")
        self.entry.focus_set()
        self.entry.icursor(tk.END)

    def log(self, text, tag=None):
        self.console.configure(state="normal")
        self.console.insert(tk.END, text + "\n", tag)
        self.console.see(tk.END)
        self.console.configure(state="disabled")

    def update_cwd(self):
        self.cwd_var.set(f"CWD: {os.getcwd()}")

    def run_command(self):
        line = self.input_var.get().strip()
        if not line: return
        
        self.input_var.set("")
        self.log(f"\n> {line}", "user_cmd")

        try:
            cmd, args, flags = parse(line)
            terminal_argv = translate(cmd, args)
        except (SyntaxError, ValueError) as e:
            self.log(f"Error: {e}", "error")
            return

        if cmd == "help":
            rc, out = execute(cmd, args, terminal_argv)
            self.log(out, "system")
            return

        s = self.cfg.get("settings", {})
        if "a" in flags and not s.get("allow_a", True):
            return self.log("Error: The -a (Instant Execution) flag is disabled in Settings.", "error")
        if "p" in flags and not s.get("allow_p", True):
            return self.log("Error: The -p (Password Bypass) flag is disabled in Settings.", "error")
        if "s" in flags and not s.get("allow_s", True):
            return self.log("Error: The -s (Silent Mode) flag is disabled in Settings.", "error")

        has_pw = bool(self.cfg.get("password_hash"))
        needs_ui = "a" not in flags
        needs_auth = ("p" not in flags) or (not self.session_verified)

        if needs_ui:
            dlg = ConfigDialog(self, cmd, args, terminal_argv, self.cfg, need_pw=needs_auth)
            self.wait_window(dlg)
            if not dlg.result: return self.log("[System] Execution cancelled by user.", "warning")
            self.session_verified = True
            self._do_execute(cmd, args, terminal_argv, flags)
            return

        if needs_auth:
            if not has_pw:
                dlg = ConfigDialog(self, cmd, args, terminal_argv, self.cfg, need_pw=True)
                self.wait_window(dlg)
                if not dlg.result: return self.log("Execution cancelled.", "warning")
                self.session_verified = True
            else:
                pw = simpledialog.askstring("Authentication", "Enter password:", show="\u2022", parent=self)
                if not pw or hash_pw(pw) != self.cfg["password_hash"]:
                    return self.log("Error: Incorrect password.", "error")
                self.session_verified = True

        self._do_execute(cmd, args, terminal_argv, flags)

    def _do_execute(self, cmd, args, terminal_argv, flags):
        action_text = fmt_cmd(terminal_argv) if terminal_argv else f"(internal) {cmd}"
        self.log(f"[System] Executing: {action_text}", "system")
        
        self.btn_run.configure(state="disabled")
        
        if "s" not in flags:
            self.progress.configure(mode="indeterminate")
            self.progress.start(12)
            self.status_var.set("Executing...")
        else:
            self.status_var.set("Executing silently...")

        self.q = queue.Queue()
        threading.Thread(target=self._worker, args=(cmd, args, terminal_argv), daemon=True).start()
        self.after(100, self._poll)

    def _worker(self, cmd, args, terminal_argv):
        rc, out = execute(cmd, args, terminal_argv)
        self.q.put((rc, out))

    def _poll(self):
        try:
            rc, out = self.q.get_nowait()
        except queue.Empty:
            self.after(100, self._poll)
            return

        self.progress.stop()
        self.progress.configure(mode="determinate", value=0)
        self.btn_run.configure(state="normal")
        self.status_var.set("Ready")
        
        self.update_cwd()

        if rc == -999:
            self.console.configure(state="normal")
            self.console.delete("1.0", tk.END)
            self.console.configure(state="disabled")
            self.log("Console cleared.")
            return

        if out: self.log(out)
            
        if rc == 0:
            self.log("[System] ✓ Success (exit code 0)", "success")
        else:
            self.log(f"[System] ✗ Failed (exit code {rc})", "error")

if __name__ == "__main__":
    app = ConsoleApp()
    app.mainloop()
