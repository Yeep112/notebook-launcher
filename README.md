# Notebook Launcher — a desktop launcher for Jupyter Notebook (Windows + macOS)

Opens **Jupyter Notebook** from a normal Windows or macOS app instead of a `.bat` file:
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

**Privacy:** no account, no statistics; it only contacts GitHub (updates) and the package index when you agree to install something. What is stored, and how to delete everything: [docs/隱私.md](docs/隱私.md) (Traditional Chinese).

## Requirements

- Windows 10 / 11 (64-bit), or macOS 10.13 or newer (Intel or Apple silicon)
- A Python or conda environment (Jupyter Notebook can be installed by the launcher)

## Install (Windows)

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

**Publishing an update:** see [發佈與更新.md](發佈與更新.md). In short: set the version with `python tools/versions.py X.Y.Z`, add a `## vX.Y.Z` section to `CHANGELOG.md` and push to the `pending` branch. When the cloud tests (real Windows + Mac) pass, double-click `收更新.bat`: it moves `main` and pushes the tag `vX.Y.Z`, and GitHub Actions publishes the release with the tested `NotebookLauncher-windows.zip` and `NotebookLauncher-macos.zip`, which every installed copy picks up.

## macOS

1. Download `NotebookLauncher-macos.zip` from [Releases](../../releases), unzip, and drag
   **Notebook Launcher.app** to *Applications*.
2. The app is not notarized by Apple, so the first start is blocked: right-click → *Open* → *Open*
   (macOS 15+: try once, then *System Settings → Privacy & Security → Open Anyway*).
   If macOS says the app is "damaged": `xattr -dr com.apple.quarantine "/Applications/Notebook Launcher.app"`
3. It finds a conda environment with Jupyter Notebook (prefers `qcodes`) or asks, and offers to install it.
4. The control window appears and Notebook opens in your browser. **Keep in Dock:** right-click the
   Dock icon → *Options* → *Keep in Dock*.
5. Open `.ipynb` files by dropping them on the Dock icon or with Finder's *Open With → Notebook Launcher*.
6. Quit with the control window or ⌘Q (asks whether to stop the server, configurable in Settings).
7. Logs: `~/Library/Application Support/NotebookLauncher/`

The `.app` is built from `macos/` with `python macos/make_app.py` (GitHub Actions does it for every release).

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
- 會連到哪裡、怎麼全部刪掉：[誰看得到你的資料](docs/隱私.md)。

**Mac**
- 下載 `NotebookLauncher-macos.zip`，解壓縮後把 Notebook Launcher.app 拖到「應用程式」。第一次打開：右鍵 →「打開」（macOS 15 以上到「系統設定 → 隱私權與安全性」按「強制打開」）。
- 固定在 Dock：Dock 圖示按右鍵 →「選項」→「保留在 Dock 中」。
- `.ipynb` 拖到 Dock 圖示上即可開啟；⌘Q 結束。
