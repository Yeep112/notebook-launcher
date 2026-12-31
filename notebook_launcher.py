# -*- coding: utf-8 -*-
"""Notebook Launcher v1.4.0 — unofficial launcher for Jupyter Notebook (Windows + macOS).

Started by "Notebook Launcher.exe" (Windows, pythonw.exe) or "Notebook Launcher.app" (macOS):
  * small control window with its own taskbar icon (pin it to the taskbar):
    server status, open / open folder / stop / settings
  * re-uses a notebook server of this environment that is already running,
    otherwise starts one hidden in the chosen start folder
  * opens .ipynb files (drag & drop, Send to, double-click if associated)
  * stops running servers (Start menu "停止 Notebook")
  * one-click install of missing packages
  * checks GitHub for a new release and updates itself (auto / ask / off)
  * settings window (tkinter): environment, start folder, packages, updates,
    .ipynb association, running servers

Not affiliated with Project Jupyter.
https://github.com/Yeep112/notebook-launcher  (MIT License)
"""
import configparser
import datetime
import importlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.parse
import urllib.request
import webbrowser
import zipfile

VERSION = "1.4.0"
APP_NAME = "Notebook Launcher"
APP_KEY = "NotebookLauncher"
APP_ID = "Yeep.NotebookLauncher"     # same as the exe / Start-menu shortcut
SECTION = "Launcher"
REPO = "Yeep112/notebook-launcher"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
IS_WINDOWS = os.name == "nt"
IS_MAC = sys.platform == "darwin"
PLATFORM_TAG = "macos" if IS_MAC else "windows"
ASSET_NAME = f"NotebookLauncher-{PLATFORM_TAG}.zip"
EXE_NAME = "Notebook Launcher.exe"
LAUNCHER_FILE = "notebook_launcher.py"
FILE_EXT = ".ipynb"
FILE_PROGID = "Yeep.NotebookLauncher.ipynb"
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, "notebook_launcher.ico")
# Windows: "Notebook Launcher.exe" next to this file; macOS: the .app's Contents/MacOS/NotebookLauncher
EXE = os.environ.get("LAUNCHER_EXE") or os.path.join(HERE, EXE_NAME)
DEBUG = bool(os.environ.get("LAUNCHER_DEBUG"))
MAX_LOG_BYTES = 1_000_000
MAX_DOWNLOAD_BYTES = 50_000_000
SERVER_START_TIMEOUT = 45          # seconds to wait for a new server
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_CONSOLE = 0x00000010

REQUIRED = [("notebook", "notebook"), ("ipykernel", "ipykernel")]   # (import name, pip name)
CLOSE_ACTIONS = [("ask", "每次詢問"),
                 ("stop", "一併停止 Notebook 伺服器"),
                 ("keep", "讓伺服器繼續在背景執行")]
UPDATE_MODES = [("auto", "自動下載並安裝（建議）"),
                ("ask", "有新版時先詢問"),
                ("off", "不自動檢查")]


# ================================================================ basics
def data_dir():
    if IS_MAC:
        default = os.path.expanduser(f"~/Library/Application Support/{APP_KEY}")
    else:
        default = os.path.join(os.environ.get("LOCALAPPDATA", ""), APP_KEY)
    for path in (os.environ.get("LAUNCHER_DATA_DIR"), default, HERE, tempfile.gettempdir()):
        if not path:
            continue
        try:
            os.makedirs(path, exist_ok=True)
            return path
        except OSError:
            continue
    return HERE


DATA_DIR = data_dir()
LOG_PATH = os.path.join(DATA_DIR, "launcher_error.log")
SERVER_LOG_PATH = os.path.join(DATA_DIR, "notebook_server.log")
SETTINGS_PATH = os.path.join(DATA_DIR, "settings.ini")
CONTROL_PATH = os.path.join(DATA_DIR, "control_window.json")


def norm(path):
    return os.path.normcase(os.path.normpath(os.path.abspath(path)))


def console_python():
    if IS_MAC:          # we run through a link inside the .app; name the env's own python
        candidate = os.path.join(sys.prefix, "bin", "python")
        return candidate if os.path.exists(candidate) else sys.executable
    exe = sys.executable
    if os.path.basename(exe).lower() == "pythonw.exe":
        candidate = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.exists(candidate):
            return candidate
    return exe


def windowless_python():
    exe = sys.executable
    if IS_WINDOWS and os.path.basename(exe).lower() == "python.exe":
        candidate = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(candidate):
            return candidate
    return exe


# Native message boxes (Windows: MessageBoxW, macOS: osascript); IDYES=6, IDNO=7, IDCANCEL=2
MB_ERROR, MB_QUESTION, MB_INFO = 0x10, 0x20, 0x40
MB_YESNO, MB_YESNOCANCEL = 0x04, 0x03
IDYES, IDNO, IDCANCEL = 6, 7, 2


def mac_dialog(text, buttons, default, cancel=None, icon="note"):
    """AppleScript dialog; returns the clicked button text, or None if cancelled.
    The text is passed as an argument, so it never needs escaping."""
    names = ", ".join(f'"{b}"' for b in buttons)
    line = (f'display dialog (item 1 of argv) with title "{APP_NAME}" buttons {{{names}}} '
            f'default button "{default}"')
    if cancel:
        line += f' cancel button "{cancel}"'
    line += f" with icon {icon}"
    args = ["/usr/bin/osascript", "-e", "on run argv", "-e", "activate", "-e", line,
            "-e", "return button returned of result", "-e", "end run", text]
    try:
        result = subprocess.run(args, capture_output=True, text=True)
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def mac_notify(text):
    try:
        subprocess.run(["/usr/bin/osascript", "-e", "on run argv", "-e",
                        f'display notification (item 1 of argv) with title "{APP_NAME}"',
                        "-e", "end run", text], capture_output=True)
    except OSError:
        pass


def message_box(text, flags):
    if IS_MAC:
        if flags & MB_YESNOCANCEL == MB_YESNOCANCEL:
            answer = mac_dialog(text, ["取消", "否", "是"], "是", cancel="取消")
            return {"是": IDYES, "否": IDNO}.get(answer, IDCANCEL)
        if flags & MB_YESNO:
            return IDYES if mac_dialog(text, ["否", "是"], "是") == "是" else IDNO
        mac_dialog(text, ["好"], "好", icon="stop" if flags & MB_ERROR else "note")
        return None
    try:
        import ctypes
        return ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, flags | 0x10000 | 0x40000)
    except Exception:
        print(f"[{APP_NAME}] {text}", file=sys.stderr if sys.stderr else sys.__stdout__)
        return None


def show_message(text):
    message_box(text, MB_ERROR)


def show_info(text):
    message_box(text, MB_INFO)


def ask_yes_no(text):
    return message_box(text, MB_QUESTION | MB_YESNO) == IDYES


def ask_yes_no_cancel(text):
    return message_box(text, MB_QUESTION | MB_YESNOCANCEL)


# ================================================================ settings
# Shared with the exe (Windows: Win32 profile API, UTF-16 + BOM) and with the .app launcher
# script (macOS: UTF-8). key=value without spaces.
def _new_config():
    config = configparser.ConfigParser(interpolation=None)
    config.optionxform = str
    return config


def _read_config():
    config = _new_config()
    try:
        with open(SETTINGS_PATH, "rb") as f:
            raw = f.read()
    except OSError:
        raw = b""
    if raw:
        encodings = ["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig"]
        if IS_WINDOWS:
            encodings.append("mbcs")
        for encoding in encodings:
            try:
                config.read_string(raw.decode(encoding))
                break
            except (UnicodeError, LookupError, configparser.Error):
                config = _new_config()
    if not config.has_section(SECTION):
        config.add_section(SECTION)
    return config


def read_settings():
    return dict(_read_config()[SECTION])


def write_setting(key, value):
    config = _read_config()
    config[SECTION][key] = str(value)
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-16" if IS_WINDOWS else "utf-8") as f:
            config.write(f, space_around_delimiters=False)
    except OSError:
        pass


def start_folder():
    folder = read_settings().get("StartFolder") or ""
    if folder and os.path.isdir(folder):
        return folder
    return os.path.expanduser("~")


# ================================================================ logging
def write_log(text, path=None):
    path = path or LOG_PATH
    try:
        if os.path.exists(path) and os.path.getsize(path) > MAX_LOG_BYTES:
            os.replace(path, path + ".old")
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)
        return path
    except OSError:
        return None


def log_text(kind, text):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return write_log(f"\n===== {stamp}  {kind} =====\n{APP_NAME} {VERSION}, "
                     f"Python {sys.version.split()[0]}\npython : {sys.executable}\n"
                     f"args   : {sys.argv[1:]}\n{text}\n")


def log_exception(kind, exc):
    text = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    if sys.stderr is not None:
        print(text, file=sys.stderr)
    return log_text(kind, text)


def tail(path, lines=12):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-lines:]).strip()
    except OSError:
        return ""


# ================================================================ packages
def module_available(name):
    importlib.invalidate_caches()
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def package_version(name):
    try:
        from importlib import metadata
        return metadata.version(name)
    except Exception:
        return None


def package_status():
    return [(pip_name, module_available(module), package_version(pip_name))
            for module, pip_name in REQUIRED]


PIP_LOG_PATH = os.path.join(DATA_DIR, "pip_install.log")


def pip_install(packages):
    """Windows: pip in a visible console window. macOS: in the background with a
    notification; output goes to pip_install.log."""
    python = console_python()
    inner = (f'"{python}" -m pip install {" ".join(packages)} || '
             f'(echo. & echo Install failed - see the messages above. & pause)')
    try:
        if IS_WINDOWS:
            subprocess.run(f'cmd.exe /c "{inner}"', creationflags=CREATE_NEW_CONSOLE)
        else:
            if IS_MAC:
                mac_notify(f"正在安裝 {', '.join(packages)}，完成後會通知你（約 1～3 分鐘）")
            with open(PIP_LOG_PATH, "a", encoding="utf-8") as log:
                log.write(f"\n===== {datetime.datetime.now():%Y-%m-%d %H:%M:%S}  pip install "
                          f"{' '.join(packages)} =====\n")
                log.flush()
                result = subprocess.run([python, "-m", "pip", "install", *packages],
                                        stdout=log, stderr=subprocess.STDOUT)
            if result.returncode != 0:
                show_message(f"安裝失敗，詳細訊息在：\n{PIP_LOG_PATH}")
    except OSError as exc:
        log_text("pip install failed to start", repr(exc))
        return False
    importlib.invalidate_caches()
    return True


def ensure_packages():
    """Make sure notebook/ipykernel are installed; offer one-click install."""
    missing = [pip_name for module, pip_name in REQUIRED if not module_available(module)]
    if not missing:
        return True
    names = ", ".join(missing)
    progress = "會開一個視窗顯示安裝進度" if IS_WINDOWS else "安裝完成會通知你"
    if not ask_yes_no(f"這個環境缺少：{names}\n\n環境：{sys.prefix}\n\n"
                      f"要現在幫你安裝嗎？\n（{progress}，需要網路，約 1～3 分鐘）"):
        terminal = "命令提示字元" if IS_WINDOWS else "終端機"
        show_message(f"缺少 {names}，無法開啟 Notebook。\n\n可以打開「{terminal}」輸入：\n"
                     f"    \"{console_python()}\" -m pip install {' '.join(missing)}")
        return False
    pip_install(missing)
    still = [pip_name for module, pip_name in REQUIRED if not module_available(module)]
    if still:
        where = "請查看安裝視窗中的錯誤訊息" if IS_WINDOWS else f"詳細訊息在 {PIP_LOG_PATH}"
        show_message(f"{', '.join(still)} 沒有安裝成功，{where}。")
        return False
    return True


# ================================================================ notebook servers
def process_exe(pid):
    """Full path of the executable of a running process (None if unknown)."""
    try:
        if IS_WINDOWS:
            import ctypes
            from ctypes import wintypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, int(pid))   # QUERY_LIMITED_INFORMATION
            if not handle:
                return None
            try:
                size = wintypes.DWORD(1024)
                buffer = ctypes.create_unicode_buffer(1024)
                if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                    return buffer.value
            finally:
                kernel32.CloseHandle(handle)
            return None
        if IS_MAC:
            import ctypes
            try:                                    # libproc: full path of the executable
                libproc = ctypes.CDLL("/usr/lib/libproc.dylib")
                buffer = ctypes.create_string_buffer(4096)
                if libproc.proc_pidpath(int(pid), buffer, 4096) > 0:
                    return buffer.value.decode("utf-8", "replace")
                return None
            except OSError:
                result = subprocess.run(["/bin/ps", "-o", "comm=", "-p", str(int(pid))],
                                        capture_output=True, text=True)
                return result.stdout.strip() or None
        if not os.path.exists(f"/proc/{int(pid)}"):
            return None
        return os.path.realpath(f"/proc/{int(pid)}/exe")
    except Exception:
        return None


def server_root(info):
    return info.get("root_dir") or info.get("notebook_dir") or ""


def server_alive(info, timeout=2):
    url = info.get("url", "")
    token = info.get("token", "")
    try:
        request = urllib.request.Request(f"{url}api/status", headers={
            "Authorization": f"token {token}"} if token else {})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status == 200
    except Exception:
        return False


def running_servers(this_env_only=True):
    """Notebook servers that are alive (and belong to this Python environment)."""
    found = {}
    for module_name in ("jupyter_server.serverapp", "notebook.notebookapp"):
        try:
            module = importlib.import_module(module_name)
            for info in module.list_running_servers():
                if info.get("url"):
                    found[info["url"]] = info
        except Exception:
            continue
    servers = []
    for info in found.values():
        if this_env_only and not belongs_to_this_env(info):
            continue
        if server_alive(info):
            servers.append(info)
    return servers


def env_prefixes():
    """Folders whose python counts as "this environment" (venv: also its base Python;
    macOS: also the .app folder holding the python link)."""
    prefixes = {norm(sys.prefix), norm(sys.base_prefix),
                norm(os.path.dirname(os.path.realpath(sys.executable))),
                norm(os.path.dirname(os.path.abspath(sys.executable)))}
    return {p for p in prefixes if p}


def belongs_to_this_env(info):
    exe = process_exe(info.get("pid", 0))
    if not exe or not os.path.isabs(exe):
        return True                          # cannot tell: assume yes
    paths = {norm(exe), norm(os.path.realpath(exe))}
    return any(path == p or path.startswith(p + os.sep) for path in paths for p in env_prefixes())


def server_url(info, path=None):
    token = info.get("token", "")
    query = f"?token={urllib.parse.quote(token)}" if token else ""
    if path:
        rel = path.replace("\\", "/")
        return f"{info['url']}notebooks/{urllib.parse.quote(rel)}{query}"
    return f"{info['url']}tree{query}"


def path_inside(path, root):
    try:
        return os.path.commonpath([norm(path), norm(root)]) == norm(root)
    except ValueError:                      # different drives
        return False


def open_in_browser(url):
    webbrowser.open(url, new=2)


def start_server(folder, file_name=None, wait=True):
    """Start `python -m notebook` hidden in `folder`; it opens the browser itself."""
    args = [windowless_python() if not DEBUG else console_python(), "-m", "notebook"]
    args += extra_notebook_args()
    if file_name:
        args.append(file_name)
    log = open(SERVER_LOG_PATH, "a", encoding="utf-8")
    log.write(f"\n===== {datetime.datetime.now():%Y-%m-%d %H:%M:%S}  start in {folder} =====\n")
    log.flush()
    kwargs = {"cwd": folder, "stdin": subprocess.DEVNULL}
    if not DEBUG:
        kwargs.update(stdout=log, stderr=subprocess.STDOUT)
        if IS_WINDOWS:
            kwargs["creationflags"] = CREATE_NO_WINDOW
    before = {info.get("url") for info in running_servers(this_env_only=False)}
    process = subprocess.Popen(args, **kwargs)
    if not wait:
        return process
    deadline = time.time() + SERVER_START_TIMEOUT
    while time.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError("Notebook 伺服器啟動失敗。\n\n最後的訊息：\n"
                               + (tail(SERVER_LOG_PATH) or "（沒有輸出）"))
        for info in running_servers(this_env_only=False):
            if info.get("url") not in before and (
                    info.get("pid") == process.pid or norm(server_root(info)) == norm(folder)):
                return process
        time.sleep(0.5)
    return process                           # slow start: keep it running anyway


def extra_notebook_args():
    """Advanced: extra Jupyter options, e.g. ExtraArgs=--port=8890 in settings.ini."""
    import shlex
    text = os.environ.get("LAUNCHER_NOTEBOOK_ARGS") or read_settings().get("ExtraArgs") or ""
    try:
        return shlex.split(text, posix=not IS_WINDOWS)
    except ValueError:
        return []


def open_notebook(file_path=None):
    servers = running_servers()
    if file_path:
        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            show_message(f"找不到檔案：\n{file_path}")
            return
        remember_file(file_path)             # Yeep Hub：最近開過的（帶資料打開只在這裡面找）、卡片上的最近打開（v1.3.0）
        write_hub_status(file_path)
        for info in servers:
            root = server_root(info)
            if root and path_inside(file_path, root):
                open_in_browser(server_url(info, os.path.relpath(file_path, root)))
                return
        start_server(os.path.dirname(file_path), os.path.basename(file_path))
        return

    folder = start_folder()
    preferred = [s for s in servers if norm(server_root(s)) == norm(folder)] or servers
    if preferred:
        open_in_browser(server_url(preferred[0]))
        return
    start_server(folder)


def open_folder(folder):
    """Open Notebook showing `folder` (re-use a server whose root contains it)."""
    for info in running_servers():
        root = server_root(info)
        if root and path_inside(folder, root):
            rel = os.path.relpath(folder, root)
            token = info.get("token", "")
            query = f"?token={urllib.parse.quote(token)}" if token else ""
            sub = "" if rel == "." else urllib.parse.quote(rel.replace("\\", "/"))
            open_in_browser(f"{info['url']}tree/{sub}{query}")
            return
    start_server(folder)


def stop_servers(confirm=True):
    servers = running_servers()
    if not servers:
        show_info("目前沒有執行中的 Notebook。")
        return 0
    roots = "\n".join(f"• {server_root(s) or s.get('url')}" for s in servers)
    if confirm and not ask_yes_no(f"要停止這些 Notebook 伺服器嗎？\n\n{roots}\n\n"
                                  f"還沒儲存的筆記本變更可能會遺失。"):
        return 0
    stopped = 0
    for info in servers:
        try:
            request = urllib.request.Request(f"{info['url']}api/shutdown", data=b"", method="POST",
                                             headers={"Authorization": f"token {info.get('token', '')}"})
            urllib.request.urlopen(request, timeout=5).close()
            stopped += 1
        except Exception as exc:
            log_text("stop server failed", f"{info.get('url')}: {exc!r}")
    if confirm:
        show_info(f"已停止 {stopped} 個 Notebook 伺服器。")
    return stopped


# ================================================================ updates
def parse_version(text):
    numbers = [int(n) for n in re.findall(r"\d+", text or "")[:3]]
    return tuple(numbers + [0] * (3 - len(numbers)))


def is_trusted_download(url):
    parts = urllib.parse.urlparse(url or "")
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and (host == "github.com" or host.endswith(".github.com")
                                        or host.endswith(".githubusercontent.com"))


def fetch_latest_release(timeout=8):
    request = urllib.request.Request(RELEASES_API, headers={
        "User-Agent": f"{APP_KEY}/{VERSION}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.load(response)
    assets = data.get("assets") or []
    asset = next((a for a in assets if a.get("name") == ASSET_NAME), None) or next(
        (a for a in assets if (a.get("name") or "").lower().endswith(".zip")
         and PLATFORM_TAG in (a.get("name") or "").lower()), None)
    tag = data.get("tag_name") or ""
    return {"tag": tag, "version": parse_version(tag), "notes": (data.get("body") or "").strip(),
            "url": asset.get("browser_download_url") if asset else None,
            "page": data.get("html_url") or RELEASES_PAGE}


def download(url, destination):
    if not is_trusted_download(url):
        raise ValueError(f"不安全的下載網址：{url}")
    request = urllib.request.Request(url, headers={"User-Agent": f"{APP_KEY}/{VERSION}"})
    total = 0
    with urllib.request.urlopen(request, timeout=60) as response, open(destination, "wb") as f:
        while True:
            chunk = response.read(1 << 16)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_DOWNLOAD_BYTES:
                raise ValueError("更新檔太大，已取消")
            f.write(chunk)


def app_bundle_path():
    """macOS: path of "Notebook Launcher.app" (None when not running from a bundle)."""
    marker = ".app" + os.sep + "Contents" + os.sep
    for path in (EXE, os.path.abspath(__file__)):
        path = os.path.abspath(path)
        index = path.find(marker)
        if index >= 0:
            return path[:index + 4]
    return None


def apply_update_mac(zip_path, bundle=None):
    """macOS: replace the whole .app with the one in the release zip; the old bundle is
    renamed first and restored if anything fails."""
    bundle = bundle or app_bundle_path()
    if not bundle:
        raise ValueError("找不到 Notebook Launcher.app 的位置，請手動下載更新")
    staging = tempfile.mkdtemp(prefix="nblauncher_update_")
    try:
        with zipfile.ZipFile(zip_path) as archive:
            names = archive.namelist()
            top = next((n.split("/")[0] for n in names if n.split("/")[0].endswith(".app")), None)
            if not top:
                raise ValueError("更新檔裡沒有 .app")
            if f"{top}/Contents/Resources/{LAUNCHER_FILE}" not in names:
                raise ValueError(f"更新檔裡沒有 {LAUNCHER_FILE}")
            for info in archive.infolist():
                parts = info.filename.split("/")
                if parts[0] != top or ".." in parts or info.filename.startswith("/"):
                    continue
                destination = os.path.join(staging, *parts)
                if info.filename.endswith("/"):
                    os.makedirs(destination, exist_ok=True)
                    continue
                if (info.external_attr >> 16) & 0o170000 == 0o120000:     # skip symlinks
                    continue
                os.makedirs(os.path.dirname(destination), exist_ok=True)
                with archive.open(info) as src, open(destination, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                mode = (info.external_attr >> 16) & 0o777
                if mode:
                    os.chmod(destination, mode)
        new_app = os.path.join(staging, top)
        macos_dir = os.path.join(new_app, "Contents", "MacOS")
        for name in os.listdir(macos_dir):
            os.chmod(os.path.join(macos_dir, name), 0o755)
        backup = f"{bundle}.{int(time.time())}.old"
        os.replace(bundle, backup)
        try:
            shutil.move(new_app, bundle)
        except Exception:
            shutil.rmtree(bundle, ignore_errors=True)
            os.replace(backup, bundle)
            raise
        shutil.rmtree(backup, ignore_errors=True)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return [os.path.basename(bundle)]


def apply_update(zip_path, target_dir=None):
    """Replace program files with the release zip's; rename old ones to *.old
    (the exe deletes them next start); roll everything back on failure."""
    if IS_MAC and target_dir is None:
        return apply_update_mac(zip_path)
    target_dir = target_dir or HERE
    staging = tempfile.mkdtemp(prefix="nblauncher_update_")
    replaced = []
    try:
        with zipfile.ZipFile(zip_path) as archive:
            names = [n for n in archive.namelist() if not n.endswith("/")]
            exe_member = next((n for n in names
                               if n.replace("\\", "/").split("/")[-1].lower() == EXE_NAME.lower()), None)
            if not exe_member:
                raise ValueError(f"更新檔裡沒有 {EXE_NAME}")
            prefix = exe_member[:len(exe_member) - len(EXE_NAME)]
            if prefix + "notebook_launcher.py" not in names:
                raise ValueError("更新檔裡沒有 notebook_launcher.py")
            for name in names:
                rest = name[len(prefix):]
                if not name.startswith(prefix) or not rest or "/" in rest or "\\" in rest \
                        or rest in (".", ".."):
                    continue
                with archive.open(name) as src, open(os.path.join(staging, rest), "wb") as dst:
                    shutil.copyfileobj(src, dst)
        stamp = int(time.time())
        for name in sorted(os.listdir(staging)):
            target = os.path.join(target_dir, name)
            backup = None
            if os.path.exists(target):
                backup = f"{target}.{stamp}.old"
                os.replace(target, backup)
            replaced.append((target, backup))
            shutil.copy2(os.path.join(staging, name), target)
    except Exception:
        for target, backup in reversed(replaced):
            try:
                if os.path.exists(target):
                    os.remove(target)
                if backup:
                    os.replace(backup, target)
            except OSError:
                pass
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return [os.path.basename(t) for t, _ in replaced]


def short_notes(notes, limit=600):
    notes = notes or "（沒有提供更新說明）"
    return notes if len(notes) <= limit else notes[:limit] + " …"


def open_page(url):
    try:
        if IS_WINDOWS:
            os.startfile(url)
        elif IS_MAC:
            subprocess.Popen(["/usr/bin/open", url])
        else:
            webbrowser.open(url)
    except Exception:
        pass


def do_update(info):
    zip_path = os.path.join(tempfile.gettempdir(),
                            f"NotebookLauncher-{info['tag'] or 'update'}-{PLATFORM_TAG}.zip")
    try:
        download(info["url"], zip_path)
        apply_update(zip_path)
    except Exception as exc:
        log_exception("update failed", exc)
        if ask_yes_no(f"自動更新失敗：\n{exc}\n\n要打開下載頁面，手動下載 {info['tag']} 嗎？"):
            open_page(info["page"])
        return False
    finally:
        try:
            os.remove(zip_path)
        except OSError:
            pass
    write_setting("InstalledVersion", info["tag"])
    show_info(f"{APP_NAME} 已更新到 {info['tag']}，下次開啟時生效。\n\n"
              f"更新內容：\n{short_notes(info['notes'])}")
    return True


def handle_release(info, interactive, mode):
    if not info or info["version"] <= parse_version(VERSION):
        if interactive:
            show_info(f"已經是最新版本（v{VERSION}）。")
        return "up-to-date"
    tag = info["tag"]
    if not interactive and mode == "ask" and read_settings().get("SkipVersion") == tag:
        return "skipped"
    if not info["url"] or not is_trusted_download(info["url"]):
        if interactive or mode == "ask":
            if ask_yes_no(f"有新版本 {APP_NAME} {tag}（目前 v{VERSION}），\n"
                          f"但沒有可自動安裝的檔案。\n\n要打開下載頁面嗎？"):
                open_page(info["page"])
        return "no-asset"
    if mode == "auto" and not interactive:
        return "updated" if do_update(info) else "failed"
    answer = ask_yes_no_cancel(
        f"有新版本 {APP_NAME} {tag}（目前 v{VERSION}）\n\n更新內容：\n{short_notes(info['notes'])}\n\n"
        f"是：立即更新　　否：下次再說　　取消：略過這個版本")
    if answer == IDYES:
        return "updated" if do_update(info) else "failed"
    if answer == IDCANCEL:
        write_setting("SkipVersion", tag)
        return "skipped"
    return "later"


def daily_update_check():
    settings = read_settings()
    mode = settings.get("UpdateMode", "auto")
    if mode == "off":
        return
    today = datetime.date.today().isoformat()
    if settings.get("LastUpdateCheck") == today:
        return
    try:
        info = fetch_latest_release()
    except Exception as exc:
        log_text("update check skipped", repr(exc))
        return
    write_setting("LastUpdateCheck", today)
    handle_release(info, interactive=False, mode=mode)


# ================================================================ .ipynb association
def association_state():
    """'off', 'registered' (in Open-with list) or 'default'."""
    import winreg
    hkcu = winreg.HKEY_CURRENT_USER
    try:
        winreg.CloseKey(winreg.OpenKey(hkcu, rf"Software\Classes\{FILE_PROGID}"))
    except OSError:
        return "off"
    try:
        with winreg.OpenKey(hkcu, r"Software\Microsoft\Windows\CurrentVersion\Explorer"
                                  rf"\FileExts\{FILE_EXT}\UserChoice") as key:
            choice = winreg.QueryValueEx(key, "ProgId")[0]
    except OSError:
        choice = None
    if choice:
        return "default" if choice == FILE_PROGID else "registered"
    try:
        default = winreg.QueryValue(hkcu, rf"Software\Classes\{FILE_EXT}")
    except OSError:
        default = ""
    return "default" if default == FILE_PROGID else "registered"


def set_association(enable):
    import winreg
    hkcu = winreg.HKEY_CURRENT_USER
    base = rf"Software\Classes\{FILE_PROGID}"
    if enable:
        for path, value in [(base, "Jupyter notebook"),
                            (base + r"\DefaultIcon", f"{EXE},0"),
                            (base + r"\shell\open\command", f'"{EXE}" "%1"')]:
            with winreg.CreateKey(hkcu, path) as key:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, value)
        with winreg.CreateKey(hkcu, rf"Software\Classes\{FILE_EXT}\OpenWithProgids") as key:
            winreg.SetValueEx(key, FILE_PROGID, 0, winreg.REG_NONE, b"")
        with winreg.CreateKey(hkcu, rf"Software\Classes\{FILE_EXT}") as key:
            try:
                current = winreg.QueryValueEx(key, "")[0]
            except OSError:
                current = ""
            if not current:                     # never take over another program's default
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, FILE_PROGID)
    else:
        for path in (base + r"\shell\open\command", base + r"\shell\open", base + r"\shell",
                     base + r"\DefaultIcon", base):
            try:
                winreg.DeleteKey(hkcu, path)
            except OSError:
                pass
        try:
            with winreg.OpenKey(hkcu, rf"Software\Classes\{FILE_EXT}\OpenWithProgids", 0,
                                winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, FILE_PROGID)
        except OSError:
            pass
        try:
            with winreg.OpenKey(hkcu, rf"Software\Classes\{FILE_EXT}", 0,
                                winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
                if winreg.QueryValueEx(key, "")[0] == FILE_PROGID:
                    winreg.DeleteValue(key, "")
        except OSError:
            pass
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)   # SHCNE_ASSOCCHANGED
    except Exception:
        pass


CONFIRM_STEPS = ("Windows 規定「預設開啟程式」必須由你自己確認一次：\n\n"
                 "1. 在任何一個 .ipynb 檔上按右鍵 →「開啟檔案」→「選擇其他應用程式」\n"
                 "2. 選「Notebook Launcher」（沒看到的話，按「更多應用程式」）\n"
                 "3. 按「一律」（或勾選「一律使用此應用程式開啟 .ipynb 檔」）\n\n"
                 "之後在檔案總管雙擊 .ipynb 就會用 Jupyter Notebook 開啟。")


# ================================================================ taskbar identity
def set_app_identity():
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def tag_window(hwnd):
    """Tell the taskbar this window belongs to Notebook Launcher: it shows our icon
    and pinning it pins "Notebook Launcher.exe" instead of pythonw.exe."""
    import ctypes
    import uuid
    from ctypes import POINTER, Structure, byref, c_ubyte, c_uint32, c_ulong, c_ushort, c_void_p, wintypes

    class GUID(Structure):
        _fields_ = [("Data1", c_uint32), ("Data2", c_ushort), ("Data3", c_ushort),
                    ("Data4", c_ubyte * 8)]

    class PROPERTYKEY(Structure):
        _fields_ = [("fmtid", GUID), ("pid", c_uint32)]

    class PROPVARIANT(Structure):        # VT_LPWSTR only; 24 bytes on x64
        _fields_ = [("vt", c_ushort), ("r1", c_ushort), ("r2", c_ushort), ("r3", c_ushort),
                    ("pwszVal", c_void_p), ("pad", c_void_p)]

    def make_guid(text):
        return GUID.from_buffer_copy(uuid.UUID(text).bytes_le)

    appmodel = "9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"
    values = []
    if os.path.exists(EXE):
        values += [(2, f'"{EXE}"'),          # RelaunchCommand
                   (3, f"{EXE},0"),          # RelaunchIconResource
                   (4, APP_NAME)]            # RelaunchDisplayNameResource
    values.append((5, APP_ID))               # AppUserModel ID last

    store = c_void_p()
    hr = ctypes.windll.shell32.SHGetPropertyStoreForWindow(
        wintypes.HWND(hwnd), byref(make_guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")),
        byref(store))
    if hr != 0 or not store:
        return
    vtable = ctypes.cast(ctypes.cast(store, POINTER(c_void_p))[0], POINTER(c_void_p))
    set_value = ctypes.WINFUNCTYPE(ctypes.HRESULT, c_void_p, POINTER(PROPERTYKEY),
                                   POINTER(PROPVARIANT))(vtable[6])
    commit = ctypes.WINFUNCTYPE(ctypes.HRESULT, c_void_p)(vtable[7])
    release = ctypes.WINFUNCTYPE(c_ulong, c_void_p)(vtable[2])
    try:
        for pid, text in values:
            buffer = ctypes.create_unicode_buffer(text)
            value = PROPVARIANT(vt=31, pwszVal=ctypes.cast(buffer, c_void_p))  # VT_LPWSTR
            set_value(store, byref(PROPERTYKEY(make_guid(appmodel), pid)), byref(value))
        commit(store)
    finally:
        release(store)


# ================================================================ startup window (Windows)
# Starting a Notebook server takes a few seconds (up to SERVER_START_TIMEOUT) and the control
# window only appears afterwards. Meanwhile a small "starting" window shows, from a separate
# process so this one runs exactly as before. It appears only if the start takes longer than
# SPLASH_DELAY, and closes when stop_splash() is called or this process ends (its stdin closes).
SPLASH_ARG = "--launcher-splash"
SPLASH_TEXT = "正在啟動 Jupyter Notebook…"
SMALL_TEXT = "#505050"           # grey small print; at least 4.5:1 on a window background (tests/test_gui.py)
SPLASH_DELAY = 0.5                  # seconds before the window appears
SPLASH_LIFETIME = SERVER_START_TIMEOUT + 30
_splash = None


def splash_command(lifetime=SPLASH_LIFETIME):
    return [windowless_python(), os.path.abspath(__file__), SPLASH_ARG, str(lifetime)]


def start_splash(force=False):
    """Show the "starting" window (Windows only, unless force)."""
    global _splash
    if _splash is not None:
        return _splash
    if not force and (not IS_WINDOWS or os.environ.get("LAUNCHER_NO_WINDOW")
                      or os.environ.get("LAUNCHER_NO_SPLASH")):
        return None
    kwargs = {"stdin": subprocess.PIPE, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if IS_WINDOWS:
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        _splash = subprocess.Popen(splash_command(), **kwargs)
    except OSError as exc:
        log_text("startup window failed", repr(exc))
        _splash = None
    return _splash


def stop_splash():
    """Close the "starting" window (no-op when there is none)."""
    global _splash
    process, _splash = _splash, None
    if process is None:
        return
    try:
        process.stdin.close()
    except Exception:
        pass
    try:
        process.wait(timeout=1.5)
    except Exception:
        try:
            process.kill()
        except Exception:
            pass


def run_splash(lifetime=SPLASH_LIFETIME):
    """The "starting" window itself (child process): stays until stdin closes or `lifetime` s."""
    import threading
    done = threading.Event()

    def watch_launcher():
        try:
            while os.read(0, 1024):
                pass
        except OSError:
            pass
        done.set()

    threading.Thread(target=watch_launcher, daemon=True).start()
    if done.wait(SPLASH_DELAY):
        return 0                       # fast start: no window at all
    import tkinter as tk
    from tkinter import ttk
    set_app_identity()
    root = tk.Tk()
    root.title(APP_NAME)
    root.resizable(False, False)
    try:
        root.iconbitmap(default=ICON)
    except Exception:
        pass
    frame = ttk.Frame(root, padding=18)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=SPLASH_TEXT, font=("Segoe UI", 11)).pack(anchor="w")
    ttk.Label(frame, text="第一次開啟可能要等十幾秒，開好會換成控制視窗。",
              foreground=SMALL_TEXT).pack(anchor="w", pady=(4, 10))
    bar = ttk.Progressbar(frame, mode="indeterminate", length=300)
    bar.pack(fill="x")
    bar.start(15)
    root.update_idletasks()
    width, height = root.winfo_reqwidth(), root.winfo_reqheight()
    root.geometry(f"+{max(0, (root.winfo_screenwidth() - width) // 2)}"
                  f"+{max(0, (root.winfo_screenheight() - height) // 3)}")
    if IS_WINDOWS:
        try:
            tag_window(int(root.wm_frame(), 16))
        except Exception:
            pass
    deadline = time.time() + lifetime

    def poll():
        if done.is_set() or time.time() > deadline:
            root.destroy()
            return
        root.after(100, poll)

    root.after(100, poll)
    root.after(50, lambda: print("shown", flush=True) if sys.stdout else None)
    root.mainloop()
    return 0


# ================================================================ tkinter helpers
def put_cursor_at_end_on_click(root):
    """Every text box: clicking (or tabbing) into it puts the cursor after the last character
    and selects nothing, so the text can be edited or added to right away (Yeep rule 2026-12-11).
    bind_class: covers every Entry / Combobox / Spinbox / Text of this Tk, also ones made later."""
    def entry_end(event):
        widget = event.widget

        def move():
            try:
                widget.selection_clear()
                widget.icursor("end")
                widget.xview_moveto(1.0)
            except Exception:
                pass
        widget.after_idle(move)        # after Tk's own click handling placed the cursor

    def text_end(event):
        widget = event.widget

        def move():
            try:
                widget.tag_remove("sel", "1.0", "end")
                widget.mark_set("insert", "end-1c")
                widget.see("insert")
            except Exception:
                pass
        widget.after_idle(move)

    for cls in ("Entry", "TEntry", "TCombobox", "Spinbox", "TSpinbox"):
        root.bind_class(cls, "<FocusIn>", entry_end, add="+")
    root.bind_class("Text", "<FocusIn>", text_end, add="+")


def enter_presses_buttons(root):
    """Keyboard only: Tab to a button or check box, then Enter works like the space bar
    (Tk itself only knows the space bar)."""
    def press(event):
        event.widget.event_generate("<space>")
        return "break"
    for cls in ("TButton", "TCheckbutton"):
        for key in ("<Return>", "<KP_Enter>"):
            root.bind_class(cls, key, press)


def scroll_to(canvas, body, widget, margin=8):
    """Tab reached a widget outside the visible part of a scrolling window: bring it into view."""
    top = widget.winfo_rooty() - body.winfo_rooty()
    total, view = max(1, body.winfo_height()), canvas.winfo_height()
    first = canvas.canvasy(0)
    if top - margin < first:
        canvas.yview_moveto(max(0, top - margin) / total)
    elif top + widget.winfo_height() + margin > first + view:
        canvas.yview_moveto((top + widget.winfo_height() + margin - view) / total)


def run_in_background(root, work, done, poll_ms=100):
    """Run work() in a thread and hand its result to done(result) on the Tk thread
    (Tk may only be touched from the thread that created it). work() raising gives done(None)."""
    import threading
    box = {}
    finished = threading.Event()

    def worker():
        try:
            box["result"] = work()
        except Exception as exc:
            log_exception("background work failed", exc)
        finally:
            finished.set()

    def check():
        if not finished.is_set():
            try:
                root.after(poll_ms, check)
            except Exception:              # window closed meanwhile
                pass
            return
        done(box.get("result"))

    threading.Thread(target=worker, daemon=True).start()
    root.after(poll_ms, check)


def usable_screen_height(window):
    """Screen height left for a window: minus the taskbar / menu bar and the title bar."""
    return window.winfo_screenheight() - 110


# ================================================================ control window
def control_window_running():
    """(pid, hwnd) of an open control window, or None."""
    try:
        with open(CONTROL_PATH, encoding="utf-8") as f:
            data = json.load(f)
        pid, hwnd = int(data.get("pid", 0)), int(data.get("hwnd", 0))
    except (OSError, ValueError, TypeError):
        return None
    if pid == os.getpid():
        return None
    exe = process_exe(pid)
    if not exe or "python" not in os.path.basename(exe).lower():
        return None
    return pid, hwnd


def bring_to_front(hwnd):
    try:
        import ctypes
        user32 = ctypes.windll.user32
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)          # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def run_control_window(initial_file=None, open_first=False):
    """The small window with its own taskbar/Dock icon.
    open_first: open Notebook right after the window appears (macOS flow; files
    double-clicked in Finder arrive as an "open document" event instead)."""
    import threading
    import tkinter as tk
    from tkinter import filedialog, ttk

    root = tk.Tk()
    root.title(APP_NAME)
    root.resizable(False, False)
    try:
        root.iconbitmap(default=ICON)
    except Exception:
        pass
    put_cursor_at_end_on_click(root)
    enter_presses_buttons(root)

    def callback_error(exc_type, exc, tb):
        exc.__traceback__ = tb
        path = log_exception("control window error", exc)
        show_message(f"發生錯誤：\n{exc_type.__name__}: {exc}\n\n完整錯誤記錄在：\n{path}")
    root.report_callback_exception = callback_error

    frame = ttk.Frame(root, padding=14)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=APP_NAME, font=("Segoe UI", 13, "bold")).pack(anchor="w")
    status_var = tk.StringVar(value="檢查中…")
    ttk.Label(frame, textvariable=status_var, wraplength=430, justify="left").pack(anchor="w", pady=(6, 10))

    buttons = ttk.Frame(frame)
    buttons.pack(anchor="w")
    busy = {"value": False}

    def run_busy(action):
        """Run a slow action (starting a server) without freezing the window."""
        if busy["value"]:
            return
        busy["value"] = True
        status_var.set("處理中…")

        def worker():
            try:
                action()
            except Exception as exc:
                path = log_exception("control window action error", exc)
                show_message(f"{exc}\n\n完整錯誤記錄在：\n{path}")
            finally:
                busy["value"] = False

        def wait_done():                      # poll from the Tk thread (Tk is not thread-safe)
            if busy["value"]:
                root.after(300, wait_done)
            else:
                refresh_status()
        threading.Thread(target=worker, daemon=True).start()
        root.after(300, wait_done)

    def choose_folder():
        folder = filedialog.askdirectory(initialdir=start_folder(), title="選擇要在 Notebook 開啟的資料夾",
                                         parent=root)
        if folder:
            run_busy(lambda: open_folder(os.path.normpath(folder)))

    def stop_now():
        stop_servers(confirm=True)
        refresh_status()

    ttk.Button(buttons, text="開啟 Notebook", command=lambda: run_busy(open_notebook)).pack(side="left")
    ttk.Button(buttons, text="開啟其他資料夾…", command=choose_folder).pack(side="left", padx=6)
    ttk.Button(buttons, text="停止", command=stop_now).pack(side="left")
    ttk.Button(buttons, text="設定", command=lambda: run_settings_window(parent=root)).pack(side="left", padx=6)

    tip = ("提示：在 Dock 的圖示按右鍵 →「選項」→「保留在 Dock 中」，之後一鍵開啟。" if IS_MAC else
           "提示：在工作列的圖示按右鍵 →「釘選到工作列」，之後一鍵開啟。")
    ttk.Label(frame, text=tip,
              foreground=SMALL_TEXT).pack(anchor="w", pady=(12, 0))

    status_check = {"running": False}

    def refresh_status():
        """Ask the servers in a background thread (each can take up to 2 s to answer, which
        froze the window every 5 s); the answer is shown from the Tk thread."""
        if busy["value"] or status_check["running"]:
            return
        status_check["running"] = True

        def show(servers):
            status_check["running"] = False
            if busy["value"]:
                return
            if servers:
                lines = [f"● 執行中：{server_root(s) or '?'}\n   {s.get('url')}" for s in servers]
                status_var.set("\n".join(lines))
            else:
                status_var.set("○ 目前沒有執行中的 Notebook")

        run_in_background(root, running_servers, lambda servers: show(servers or []))

    def periodic():
        refresh_status()
        root.after(5000, periodic)

    def on_close():
        servers = running_servers()
        action = read_settings().get("CloseAction", "ask")
        if servers and action == "ask":
            answer = ask_yes_no_cancel("關閉 Notebook Launcher 時，要一併停止 Notebook 伺服器嗎？\n\n"
                                       "是：停止伺服器並關閉（還沒儲存的變更可能遺失）\n"
                                       "否：只關閉這個視窗，伺服器繼續在背景執行\n"
                                       "取消：不關閉\n\n"
                                       "（可以在「設定 → 控制視窗」改成不再詢問）")
            if answer == IDCANCEL:
                return
            if answer == IDYES:
                stop_servers(confirm=False)
        elif servers and action == "stop":
            stop_servers(confirm=False)
        try:
            os.remove(CONTROL_PATH)
        except OSError:
            pass
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    inbox_seen = {"t": 0.0}

    def check_inbox():                       # v1.3.0：視窗回到前面時看一次收件匣（2 秒最多一次，不輪詢）
        now = time.time()
        if now - inbox_seen["t"] < 2.0:
            return
        inbox_seen["t"] = now
        hit, said = file_from_messages(now)
        if hit:
            run_busy(lambda p=hit: open_notebook(p))
        if said:
            status_var.set(said)

    root.bind("<FocusIn>", lambda e: e.widget is root and check_inbox(), add="+")

    opened_document = {"value": False}
    if IS_MAC:
        def open_documents(*paths):          # Finder: double-click / drag onto the Dock icon
            opened_document["value"] = True
            for path in paths:
                if str(path).lower().endswith(FILE_EXT):
                    run_busy(lambda p=str(path): open_notebook(p))
                elif os.path.isdir(str(path)):
                    run_busy(lambda p=str(path): open_folder(p))

        def reopen_application(*_):          # Dock icon clicked while running
            root.deiconify()
            root.lift()

        root.createcommand("::tk::mac::OpenDocument", open_documents)
        root.createcommand("::tk::mac::ReopenApplication", reopen_application)
        root.createcommand("::tk::mac::Quit", on_close)
        root.createcommand("tk::mac::ShowPreferences", lambda: run_settings_window(parent=root))
    root.update_idletasks()
    hwnd = 0
    if IS_WINDOWS:
        try:
            hwnd = int(root.wm_frame(), 16)
            tag_window(hwnd)
        except Exception as exc:
            log_text("taskbar tagging failed", repr(exc))
    try:
        with open(CONTROL_PATH, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "hwnd": hwnd}, f)
    except OSError:
        pass

    def update_check():
        try:
            daily_update_check()
        except Exception as exc:
            log_exception("update check error", exc)
    threading.Thread(target=update_check, daemon=True).start()

    if open_first:
        def first_open():
            if not opened_document["value"]:
                run_busy(lambda: open_notebook(initial_file))
        root.after(700, first_open)

    root.after_idle(stop_splash)        # Windows: the "starting" window gives way to this one
    periodic()
    root.mainloop()


# ================================================================ settings window (tkinter)
def run_settings_window(parent=None, on_ready=None):
    """on_ready(window): called once the window is laid out (for the self-tests)."""
    import tkinter as tk
    from tkinter import filedialog, ttk

    root = tk.Toplevel(parent) if parent is not None else tk.Tk()
    root.title(f"{APP_NAME} 設定（v{VERSION}）")
    root.minsize(560, 0)
    try:
        root.iconbitmap(ICON)
    except Exception:
        pass
    if parent is None:
        put_cursor_at_end_on_click(root)
        enter_presses_buttons(root)
    root.bind("<Escape>", lambda _e: root.destroy())

    if parent is None:
        def callback_error(exc_type, exc, tb):
            exc.__traceback__ = tb
            path = log_exception("settings window error", exc)
            show_message(f"發生錯誤：\n{exc_type.__name__}: {exc}\n\n完整錯誤記錄在：\n{path}")
        root.report_callback_exception = callback_error
    else:
        root.transient(parent)

    pad = {"padx": 10, "pady": 6}

    # The sections scroll; the 關閉 row stays at the bottom. On a small screen (1366×768 at 125 %)
    # the whole window used to be taller than the screen and 關閉 was out of reach.
    bottom = ttk.Frame(root)
    bottom.pack(side="bottom", fill="x")
    ttk.Separator(root, orient="horizontal").pack(side="bottom", fill="x")
    scroller = ttk.Frame(root)
    scroller.pack(side="top", fill="both", expand=True)
    canvas = tk.Canvas(scroller, highlightthickness=0, borderwidth=0)
    scrollbar = ttk.Scrollbar(scroller, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    body = ttk.Frame(canvas)
    body_item = canvas.create_window((0, 0), window=body, anchor="nw")
    body.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(body_item, width=e.width))

    def wheel(event):
        if scrollbar.winfo_ismapped():
            if getattr(event, "num", 0) in (4, 5):          # X11
                step = -1 if event.num == 4 else 1
            else:                                            # Windows: ±120 per notch; macOS: ±1
                step = -int(event.delta / 120) if abs(event.delta) >= 120 else -int(event.delta)
            canvas.yview_scroll(step, "units")
    for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        root.bind(sequence, wheel, add="+")

    def follow_focus(event):
        if isinstance(event.widget, tk.Misc) and str(event.widget).startswith(str(body) + "."):
            scroll_to(canvas, body, event.widget)
    root.bind("<FocusIn>", follow_focus, add="+")

    def section(title):
        frame = ttk.LabelFrame(body, text=title)
        frame.pack(fill="x", **pad)
        return frame

    def fit_to_screen():
        """As tall as the sections, but never taller than the screen; scroll bar only if needed."""
        root.update_idletasks()
        room = usable_screen_height(root) - bottom.winfo_reqheight() - 4
        canvas.configure(width=body.winfo_reqwidth(), height=max(120, min(body.winfo_reqheight(), room)))
        if body.winfo_reqheight() > room:
            scrollbar.pack(side="right", fill="y", before=canvas)
        root.update_idletasks()
        top = max(0, (usable_screen_height(root) - root.winfo_reqheight()) // 2)
        left = max(0, (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2)
        root.geometry(f"+{left}+{top}")

    # --- environment
    env_frame = section("Python / conda 環境")
    env_var = tk.StringVar()
    ttk.Label(env_frame, textvariable=env_var, wraplength=520, justify="left").pack(anchor="w", **pad)

    def refresh_env():
        chosen = read_settings().get("PythonEnv") or sys.prefix
        note = "" if norm(chosen) == norm(sys.prefix) else "\n（已更換，下次開啟時生效）"
        env_var.set(chosen + note)

    def change_env():
        if os.path.exists(EXE):
            subprocess.run([EXE, "--choose-env"])
            refresh_env()
        else:
            show_message(f"找不到 {EXE_NAME}，無法更換環境。")

    ttk.Button(env_frame, text="更換環境…", command=change_env).pack(anchor="w", **pad)

    # --- start folder
    folder_frame = section("起始資料夾（Notebook 開啟時顯示的資料夾）")
    folder_var = tk.StringVar()
    ttk.Label(folder_frame, textvariable=folder_var, wraplength=520, justify="left").pack(anchor="w", **pad)

    def refresh_folder():
        folder_var.set(start_folder())

    def choose_folder():
        chosen = filedialog.askdirectory(initialdir=start_folder(), title="選擇起始資料夾", parent=root)
        if chosen:
            write_setting("StartFolder", os.path.normpath(chosen))
            refresh_folder()

    def reset_folder():
        write_setting("StartFolder", "")
        refresh_folder()

    folder_buttons = ttk.Frame(folder_frame)
    folder_buttons.pack(anchor="w", **pad)
    ttk.Button(folder_buttons, text="選擇資料夾…", command=choose_folder).pack(side="left")
    ttk.Button(folder_buttons, text="使用預設（使用者資料夾）", command=reset_folder).pack(side="left", padx=8)

    # --- packages
    pkg_frame = section("套件")
    pkg_var = tk.StringVar()
    ttk.Label(pkg_frame, textvariable=pkg_var, justify="left").pack(anchor="w", **pad)
    pkg_button = ttk.Button(pkg_frame, text="安裝缺少的套件")
    pkg_button.pack(anchor="w", **pad)

    def refresh_packages():
        status = package_status()
        pkg_var.set("\n".join(f"{'✔' if ok else '✘'}  {name}  {version or ('已安裝' if ok else '未安裝')}"
                              for name, ok, version in status))
        pkg_button.state(["!disabled"] if any(not ok for _, ok, _ in status) else ["disabled"])

    def install_missing():
        missing = [name for name, ok, _ in package_status() if not ok]
        if missing and ask_yes_no(f"要安裝這些套件嗎？\n\n{', '.join(missing)}\n\n環境：{sys.prefix}\n"
                                  f"（會開一個視窗顯示安裝進度，需要網路）"):
            pip_install(missing)
            refresh_packages()

    pkg_button.configure(command=install_missing)

    # --- updates
    upd_frame = section("更新")
    ttk.Label(upd_frame, text=f"目前版本：v{VERSION}").pack(anchor="w", **pad)
    upd_row = ttk.Frame(upd_frame)
    upd_row.pack(anchor="w", **pad)
    ttk.Label(upd_row, text="自動更新：").pack(side="left")
    mode_box = ttk.Combobox(upd_row, state="readonly", width=24, values=[t for _, t in UPDATE_MODES])
    current_mode = read_settings().get("UpdateMode", "auto")
    mode_box.current(next((i for i, (m, _) in enumerate(UPDATE_MODES) if m == current_mode), 0))
    mode_box.pack(side="left")

    def mode_changed(_event=None):
        write_setting("UpdateMode", UPDATE_MODES[mode_box.current()][0])

    def check_now():
        try:
            info = fetch_latest_release()
        except Exception as exc:
            show_message(f"無法連線到 GitHub 檢查更新：\n{exc}")
            return
        write_setting("LastUpdateCheck", datetime.date.today().isoformat())
        handle_release(info, interactive=True, mode=UPDATE_MODES[mode_box.current()][0])

    mode_box.bind("<<ComboboxSelected>>", mode_changed)
    ttk.Button(upd_row, text="立即檢查更新", command=check_now).pack(side="left", padx=8)

    # --- file association (Windows) / Dock + Finder hints (macOS)
    if IS_MAC:
        mac_frame = section("Dock 與 Finder")
        ttk.Label(mac_frame, wraplength=520, justify="left",
                  text="固定在 Dock：在 Dock 的圖示按右鍵 →「選項」→「保留在 Dock 中」。\n"
                       "開啟 .ipynb：把檔案拖到 Dock 圖示上，或在 Finder 對檔案按右鍵 →"
                       "「打開檔案的應用程式」→ Notebook Launcher（可勾選「永遠以此打開」）。"
                  ).pack(anchor="w", **pad)
    assoc_frame = section("檔案關聯") if IS_WINDOWS else ttk.Frame(body)
    assoc_var = tk.BooleanVar()
    assoc_text = tk.StringVar()

    def refresh_assoc():
        try:
            state = association_state()
        except Exception:
            state = "off"
        assoc_var.set(state != "off")
        assoc_text.set({"off": "目前：沒有關聯",
                        "registered": "目前：已加入「開啟檔案」清單，但還不是預設程式（請照提示確認一次）",
                        "default": "目前：雙擊 .ipynb 會用 Notebook Launcher 開啟"}[state])

    def assoc_toggled():
        enable = assoc_var.get()
        try:
            set_association(enable)
        except Exception as exc:
            show_message(f"無法設定檔案關聯：\n{exc}")
        refresh_assoc()
        if enable and assoc_var.get():
            try:
                if association_state() != "default":
                    show_info(CONFIRM_STEPS)
            except Exception:
                pass

    ttk.Checkbutton(assoc_frame, text="在檔案總管雙擊 .ipynb 檔時，用 Notebook Launcher 開啟",
                    variable=assoc_var, command=assoc_toggled).pack(anchor="w", **pad)
    ttk.Label(assoc_frame, textvariable=assoc_text, wraplength=520, justify="left").pack(anchor="w", **pad)

    # --- running servers
    srv_frame = section("執行中的 Notebook")
    srv_var = tk.StringVar()
    ttk.Label(srv_frame, textvariable=srv_var, wraplength=520, justify="left").pack(anchor="w", **pad)

    def refresh_servers():
        servers = running_servers()
        srv_var.set("\n".join(f"• {server_root(s) or s.get('url')}  ({s.get('url')})" for s in servers)
                    or "目前沒有執行中的 Notebook")

    def stop_all():
        stop_servers(confirm=True)
        refresh_servers()

    srv_buttons = ttk.Frame(srv_frame)
    srv_buttons.pack(anchor="w", **pad)
    ttk.Button(srv_buttons, text="停止全部", command=stop_all).pack(side="left")
    ttk.Button(srv_buttons, text="重新整理", command=refresh_servers).pack(side="left", padx=8)

    # --- control window + shortcuts
    ctl_frame = section("控制視窗與捷徑" if IS_WINDOWS else "控制視窗")
    ctl_row = ttk.Frame(ctl_frame)
    ctl_row.pack(anchor="w", **pad)
    ttk.Label(ctl_row, text="關閉控制視窗時：").pack(side="left")
    close_box = ttk.Combobox(ctl_row, state="readonly", width=24, values=[t for _, t in CLOSE_ACTIONS])
    current_close = read_settings().get("CloseAction", "ask")
    close_box.current(next((i for i, (m, _) in enumerate(CLOSE_ACTIONS) if m == current_close), 0))
    close_box.pack(side="left")
    close_box.bind("<<ComboboxSelected>>",
                   lambda _e=None: write_setting("CloseAction", CLOSE_ACTIONS[close_box.current()][0]))

    def recreate_shortcuts():
        if os.path.exists(EXE):
            subprocess.run([EXE, "--install"])
        else:
            show_message(f"找不到 {EXE_NAME}，無法建立捷徑。")

    if IS_WINDOWS:
        ttk.Button(ctl_frame, text="重新建立捷徑（開始功能表、桌面、傳送到）",
                   command=recreate_shortcuts).pack(anchor="w", **pad)

    ttk.Button(bottom, text="關閉", command=root.destroy).pack(side="right", padx=10, pady=10)

    refresh_env()
    refresh_folder()
    refresh_packages()
    if IS_WINDOWS:
        refresh_assoc()
    refresh_servers()
    fit_to_screen()
    if on_ready is not None:
        root.after_idle(lambda: on_ready(root))
    if parent is None:
        root.mainloop()
    else:
        root.grab_set()
        parent.wait_window(root)


# ================================================================ Yeep Hub：即時數據、軟體之間（v1.3.0）
# 格式見 Yeep112/YeepHub 的 docs/integration.md（「即時數據」「軟體之間」）。這個 launcher 不用 yeep-core，照同一個檔案格式自己讀寫：
#   Yeep\status\notebook.json          Yeep Hub 卡片上的「最近打開」（只有檔名，沒有完整路徑）
#   Yeep\inbox\notebook\*.json         別的軟體傳來的訊息（Yeep Hub「用 Notebook Launcher 打開（…）」）
#   Yeep\inbox\_apps\notebook.json     認得第幾版的訊息格式（Yeep Hub 體檢比對）
#   Yeep\inbox\_log.jsonl          拿走時記一筆，Yeep Hub「動態」→「軟體間」才看得到「已收到」
# （Windows 在 %LOCALAPPDATA%，Mac 在 ~/Library/Application Support。）只收 open，而且訊息裡的名字只在自己最近開過的檔案裡比對，
# 不會拿訊息去開任意路徑或執行什麼。任何錯誤都吞掉：不能讓 Notebook Launcher 開不起來。
YEEP_ID = "notebook"
YEEP_MSG_FORMAT = 1
YEEP_EXPIRE_S = 7 * 86400
YEEP_KINDS = ("open", "updated", "prefs", "note")
YEEP_SAFE = re.compile(r"^[A-Za-z0-9_. -]{1,80}$")
SAMPLE_IN_NAME = re.compile(r"^([A-Za-z]{1,3}\d{2,4})(?=[_\- .]|$)")   # 檔名開頭像樣品編號（P038_RT → P038）
RECENT_NAME = "recent_notebooks.json"
RECENT_MAX = 15
ACCEPTS = ("notebook", "sample")                    # 和 Yeep Hub docs/apps.json 的 accepts 一樣


def yeep_dir(kind):
    """kind = "status" 或 "inbox"。測試（LAUNCHER_DATA_DIR）而且沒設 Yeep 的環境變數時放在資料夾裡面，不碰這台電腦真的 Yeep Hub。"""
    status_env = os.environ.get("YEEPHUB_STATUS_DIR")
    if kind == "inbox":
        if os.environ.get("YEEP_MSG_DIR"):
            return os.environ["YEEP_MSG_DIR"]
        if status_env:
            return os.path.join(status_env, "_yeepmsg")
    elif status_env:
        return status_env
    if os.environ.get("LAUNCHER_DATA_DIR"):
        return os.path.join(os.environ["LAUNCHER_DATA_DIR"], "Yeep", kind)
    if IS_MAC:
        base = os.path.expanduser("~/Library/Application Support/Yeep")
    else:
        base = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Yeep")
    return os.path.join(base, kind)


def _yeep_write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def yeep_safe(value):
    """訊息、卡片裡的名字只能有字母、數字、底線、點、減號、空白（不能有 / \\ ..）。不合就 None。"""
    v = str(value or "").strip()
    return v if v and YEEP_SAFE.match(v) and ".." not in v else None


def recent_files():
    """最近開過的檔（完整路徑，新的在前，只留還在的）。只存在這台電腦的資料夾，不進 Yeep Hub。"""
    try:
        with open(os.path.join(DATA_DIR, RECENT_NAME), encoding="utf-8") as f:
            items = json.load(f)
    except (OSError, ValueError):
        return []
    return [p for p in items if isinstance(p, str) and os.path.isfile(p)][:RECENT_MAX] if isinstance(items, list) else []


def remember_file(path):
    try:
        path = os.path.abspath(path)
        items = [path] + [p for p in recent_files() if os.path.normcase(p) != os.path.normcase(path)]
        _yeep_write(os.path.join(DATA_DIR, RECENT_NAME), items[:RECENT_MAX])
    except Exception:  # noqa: BLE001
        pass


def write_hub_status(path=None, now=None):
    """Yeep Hub 卡片的即時數據：最近開的檔名＋context（notebook、樣品編號）。回傳寫好的路徑，沒寫回傳 None。"""
    try:
        now = time.time() if now is None else now
        path = path or (recent_files() or [None])[0]
        n = len(recent_files())
        items = [{"label": "最近打開", "value": os.path.basename(path) if path else "—"},
                 {"label": "最近開過", "value": f"{n} 個"}]
        ctx, line = {}, ""
        if path:
            stem = os.path.splitext(os.path.basename(path))[0]
            line = f"最近打開：{os.path.basename(path)}（{time.strftime('%m/%d %H:%M', time.localtime(now))}）"
            if yeep_safe(stem):
                ctx["notebook"] = stem
            m = SAMPLE_IN_NAME.match(stem)
            if m:
                ctx["sample"] = m.group(1)
        data = {"updated": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now)), "items": items, "line": line[:80]}
        if ctx:
            data["context"] = ctx
        target = os.path.join(yeep_dir("status"), YEEP_ID + ".json")
        _yeep_write(target, data)
        return target
    except Exception:  # noqa: BLE001
        return None


def yeep_announce(now=None):
    try:
        target = os.path.join(yeep_dir("inbox"), "_apps", YEEP_ID + ".json")
        _yeep_write(target, {"msg": YEEP_MSG_FORMAT, "version": VERSION, "t": time.time() if now is None else now})
        return target
    except Exception:  # noqa: BLE001
        return None


def take_messages(now=None):
    """拿走收件匣裡給這個軟體的訊息（拿了就刪，記一筆「已收到」）：[訊息…]，舊的在前；context 只留安全的名字。"""
    now = time.time() if now is None else now
    base = yeep_dir("inbox")
    box = os.path.join(base, YEEP_ID)
    out = []
    try:
        names = sorted(n for n in os.listdir(box) if n.endswith(".json"))
    except OSError:
        return out
    for n in names:
        p = os.path.join(box, n)
        try:
            with open(p, encoding="utf-8") as f:
                m = json.load(f)
            ok = isinstance(m, dict) and m.get("to") == YEEP_ID and m.get("kind") in YEEP_KINDS
        except (OSError, ValueError):
            ok, m = False, None
        try:
            os.remove(p)
        except OSError:
            continue                              # 刪不掉就不算拿到（下次再試，不會做兩次）
        if not ok or now - float(m.get("t") or 0) > YEEP_EXPIRE_S:
            continue
        ctx = m.get("context") if isinstance(m.get("context"), dict) else {}
        m["context"] = {k: yeep_safe(v) for k, v in ctx.items() if isinstance(k, str) and yeep_safe(v)}
        out.append(m)
        try:
            os.makedirs(base, exist_ok=True)
            with open(os.path.join(base, "_log.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps({"id": m.get("id"), "from": m.get("from"), "to": YEEP_ID, "kind": m["kind"], "t": now,
                                    "event": "taken"}, ensure_ascii=False) + "\n")
        except OSError:
            pass
    return out


def find_recent(ctx):
    """訊息說的那個檔：只在最近開過的裡面找。notebook 一樣（大小寫不分）優先；不然檔名裡有樣品編號的、最近的那個。"""
    files = recent_files()
    stem = lambda p: os.path.splitext(os.path.basename(p))[0].lower()      # noqa: E731
    want = (ctx.get("notebook") or "").lower()
    if want:
        hit = next((p for p in files if stem(p) == want), None)
        if hit:
            return hit
    sample = (ctx.get("sample") or "").lower() if "sample" in ACCEPTS else ""
    if sample:
        return next((p for p in files if sample in stem(p)), None)
    return None


def file_from_messages(now=None):
    """收件匣裡「用 Notebook Launcher 打開（…）」→ (要開的檔, 要跟使用者說的話)。都沒有 → (None, "")。"""
    try:
        yeep_announce(now)
        msgs = take_messages(now)
    except Exception:  # noqa: BLE001
        return None, ""
    hit, said = None, ""
    for m in msgs:
        if m.get("kind") != "open" or not m["context"]:
            continue
        found = find_recent(m["context"])
        who = {"yeephub": "Yeep Hub", "lowtempanalysis": "LowTempAnalysis", "magictool": "Magic Tool"}.get(
            m.get("from"), m.get("from") or "別的軟體")
        what = "、".join(str(v) for v in m["context"].values())
        if found:
            hit, said = found, f"{who}：打開 {os.path.basename(found)}"
        else:
            said = (f"{who} 要打開「{what}」，但 Notebook Launcher 最近開過的檔案裡沒有（只在 Notebook Launcher 自己開過的檔案裡找）。"
                    "這次先照平常打開，用「開啟檔案」選一次之後就找得到了。")
        log_text("Yeep Hub", said)
    return hit, said


# ================================================================ main
def parse_args(argv):
    mode, file_path = "open", None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--launcher-settings":
            mode = "settings"
        elif arg == "--stop":
            mode = "stop"
        elif arg == "--open-file" and i + 1 < len(argv):
            file_path = argv[i + 1]
            i += 1
        elif not arg.startswith("--") and file_path is None:
            file_path = arg
        i += 1
    return mode, file_path


def main(argv=None):
    mode, file_path = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if mode == "settings":
            set_app_identity()
            run_settings_window()
            return 0
        if mode == "stop":
            stop_servers(confirm=True)
            return 0
        if not ensure_packages():
            return 1
        hit, said = file_from_messages()     # Yeep Hub「用 Notebook Launcher 打開（P038）」（v1.3.0）
        if hit and not file_path:
            file_path = hit
        elif said and not file_path:
            show_info(said)
        if IS_MAC:
            run_control_window(initial_file=file_path, open_first=True)
            return 0
        start_splash()                      # Windows: "starting" window until the control window
        open_notebook(file_path)
        existing = control_window_running()
        if existing:
            stop_splash()
            bring_to_front(existing[1])     # one control window is enough
            return 0
        if os.environ.get("LAUNCHER_NO_WINDOW"):
            return 0
        set_app_identity()
        run_control_window()
    except Exception as exc:          # noqa: BLE001 - always report
        stop_splash()
        path = log_exception(f"{mode} error", exc)
        show_message(f"{APP_NAME} 發生錯誤：\n\n{exc}\n\n完整錯誤記錄在：\n{path}\n"
                     f"Notebook 伺服器訊息：\n{SERVER_LOG_PATH}")
        return 1
    finally:
        stop_splash()
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == SPLASH_ARG:          # the "starting" window
        sys.exit(run_splash(float(sys.argv[2]) if len(sys.argv) > 2 else SPLASH_LIFETIME))
    code = 1
    try:
        code = main()
    finally:
        if DEBUG:
            try:
                input(f"\n[{APP_NAME}] 按 Enter 關閉這個視窗 ...")
            except Exception:
                pass
    sys.exit(code)
