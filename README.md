# Notebook Launcher — a desktop launcher for Jupyter Notebook (Windows)

Opens **Jupyter Notebook** from a normal Windows app instead of a `.bat` file:
no console window, no `conda activate`, one icon in the Start menu and taskbar.

> **Unofficial.** Not affiliated with or endorsed by Project Jupyter. Jupyter Notebook is not
> included; this launcher starts the Jupyter Notebook installed in your own Python/conda environment.

[繁體中文說明](#繁體中文)

## Features

- Double-click to open Notebook in your browser — the server runs hidden in the background
- **Small control window with its own taskbar icon** (pin it!): server status, *Open*,
  *Open another folder*, *Stop*, *Settings*; closing it can stop the server (ask / stop / keep)
- **Re-uses a running server** instead of starting a second one
- Open `.ipynb` files: drag onto the icon, *Send to*, or double-click (optional association)
- Finds a Python/conda environment with Jupyter Notebook **automatically on every computer**;
  asks if there are several, and offers to install `notebook` + `ipykernel` if missing
- Choose the **start folder** shown when Notebook opens
- **Stop** running servers from the Start menu (*停止 Notebook*) or the settings window
- **Updates itself** from this repository's latest GitHub Release (auto / ask / off)
- Settings window: environment, start folder, packages, updates, file association, running servers
- Logs: `%LOCALAPPDATA%\NotebookLauncher\launcher_error.log` and `notebook_server.log`

## Requirements

- Windows 10 / 11 (64-bit)
- A Python or conda environment (Jupyter Notebook can be installed by the launcher)

## Install

1. Download `NotebookLauncher-windows.zip` from [Releases](../../releases) and unzip it to a permanent folder.
2. Double-click `Notebook Launcher.exe` (SmartScreen: *More info* → *Run anyway*; the exe is not code-signed).
3. Answer **Yes** to create the Start menu / Desktop / *Send to* shortcuts.
4. Pick the environment if asked. The choice is saved per computer.

## Usage

| Task | How |
|---|---|
| Open Notebook | Start menu / Desktop / taskbar → *Notebook Launcher* |
| Pin to taskbar | While the control window is open: right-click its taskbar icon → *Pin to taskbar* (or right-click the Start-menu entry) |
| Missing Desktop icon | *Settings → 控制視窗與捷徑 → 重新建立捷徑* |
| Open a notebook | Drag a `.ipynb` onto the icon, or right-click → *Send to* → *Notebook Launcher* |
| Stop the server | *Stop* in the control window, Start menu → *停止 Notebook*, or in Notebook: *File → Shut Down* |
| Settings | Start menu → *Notebook Launcher 設定* |
| Change environment quickly | Hold **Shift** while opening |
| See errors live | Double-click `Notebook_debug.bat` |
| Uninstall | *Settings → Apps → Notebook Launcher → Uninstall*, then delete the folder |

Command line: `"Notebook Launcher.exe" [file.ipynb] [--settings] [--choose-env] [--stop] [--debug] [--install] [--uninstall]`

Advanced: extra Jupyter options in `%LOCALAPPDATA%\NotebookLauncher\settings.ini`, e.g. `ExtraArgs=--port=8890`.

### Updates

Checked at most once a day against this repository's latest release (default: install automatically,
effective next start). Only `https://github.com` downloads are accepted; a failed update is rolled back.

**Publishing an update:** bump `APP_VERSION` in `src/notebook_launcher.c`, the version in
`src/notebook_launcher.rc` and `VERSION` in `notebook_launcher.py`, commit, then publish a GitHub
release with a higher tag (e.g. `v1.0.1`). GitHub Actions builds and attaches `NotebookLauncher-windows.zip`.

## Build from source

```
pip install ziglang
cd src
python -m ziglang cc -target x86_64-windows-gnu -O2 -municode "-Wl,--subsystem,windows" ^
    notebook_launcher.c notebook_launcher.rc -o "../Notebook Launcher.exe" ^
    -lole32 -lshell32 -luuid -ladvapi32 -luser32
```

## License and credits

- Notebook Launcher: [MIT License](LICENSE)
- [Jupyter Notebook](https://github.com/jupyter/notebook) © Project Jupyter Contributors, BSD 3-Clause.
  Not included here; installed separately. "Jupyter" is a trademark of its respective owner; this project
  only refers to it to describe compatibility and does not use the Jupyter logo.

---

## 繁體中文

Jupyter Notebook 的 Windows 桌面啟動器（**非官方**，與 Project Jupyter 無關，不包含 Jupyter 本身）。

**安裝**
1. 到 [Releases](../../releases) 下載 `NotebookLauncher-windows.zip`，解壓縮到固定位置。
2. 雙擊 `Notebook Launcher.exe`（SmartScreen：「其他資訊」→「仍要執行」），按「是」建立捷徑。
3. 自動尋找有 Jupyter Notebook 的環境；沒有的話可以一鍵安裝。每台電腦各自記住。

**使用**
- 點 Notebook Launcher：在瀏覽器開啟 Notebook，同時出現一個小控制視窗（工作列有自己的圖示，可按右鍵「釘選到工作列」）；已在執行時直接打開，不重複開伺服器。
- 控制視窗：顯示伺服器狀態，「開啟 Notebook」「開啟其他資料夾」「停止」「設定」；關閉時可選擇一併停止伺服器。
- 桌面沒有圖示：設定 →「控制視窗與捷徑」→「重新建立捷徑」。
- `.ipynb` 拖到圖示上或右鍵「傳送到」直接開啟；也可在設定勾選「雙擊 .ipynb 開啟」。
- 關掉瀏覽器伺服器仍在背景：開始功能表「停止 Notebook」結束。
- 設定：開始功能表「Notebook Launcher 設定」（環境、起始資料夾、套件、更新、檔案關聯、執行中的伺服器）。
- 自動更新：每天最多檢查一次，預設自動安裝（下次開啟生效）。
