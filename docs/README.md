# Notebook Launcher：開發與維護說明

給維護這個 repo 的人（和 AI）看。使用者怎麼安裝、怎麼用，看 [README.md](../README.md) 與
[使用說明.txt](使用說明.txt)；發佈的操作步驟看 [發佈與更新.md](../發佈與更新.md)；AI 的工作規則看 [CLAUDE.md](../CLAUDE.md)；每次改了什麼、還沒做完的，看 [worklog.md](worklog.md)（改之前先讀、改完要記）。

## 架構

`Notebook Launcher.exe` 找到環境 → 像 `conda activate` 一樣設定 PATH → 用 `pythonw.exe` 執行 `notebook_launcher.py` → 沿用已在跑的伺服器，或在起始資料夾背景啟動一個，開瀏覽器和控制視窗。
Windows 上啟動伺服器要等的那幾秒，`start_splash()` 另開一個子行程（`notebook_launcher.py --launcher-splash`）顯示「正在啟動…」小視窗：超過 0.5 秒才出現，主行程 `stop_splash()`（關掉它的 stdin）或主行程結束就關；控制視窗出現時（`root.after_idle(stop_splash)`）換掉它。主行程的啟動流程完全沒變。控制視窗每 5 秒查伺服器狀態在背景執行緒（`run_in_background()`），結果回 Tk 主執行緒更新畫面。

| 部分 | 檔案 | 做什麼 |
|---|---|---|
| Windows 啟動器 | `src/notebook_launcher.c`、`src/notebook_launcher.rc` | 找環境、建立與修復捷徑、登記到「應用程式」、啟動 Python；用 zig 編譯成 `Notebook Launcher.exe` |
| 主程式 | `notebook_launcher.py` | 啟動流程、錯誤處理、設定視窗（tkinter）、自動更新 |
| macOS app | `macos/NotebookLauncher`、`macos/Info.plist`、`macos/make_app.py` | 做出 `Notebook Launcher.app` 與 `NotebookLauncher-macos.zip` |
| 版本號 | `tools/versions.py`、`tools/release.json` | 列出、修改、檢查每一處版本號；產生 Release 說明 |
| 收更新 | `收更新.bat`、`tools/receive_update.ps1` | 在使用者電腦上收下 `pending`：確認雲端測試、移動 main、需要時推 tag |
| 雲端測試 | `.github/workflows/test.yml` | 推到 `pending` 時在 Windows（Python 3.12 與 3.9）和 Mac 上打包並跑全部測試 |
| 發佈 | `.github/workflows/release.yml` | 收到版本 tag 時，用測過的 zip 建立 GitHub Release |
| 測試 | `tests/` | pytest：版本號、自動更新、收更新的每一種情況、檔案格式；`tests/test_gui.py` 開真的 Tk 視窗（Linux 用 `xvfb-run -a`，沒有顯示器就略過） |

## 需要的環境

- 一個 conda 或一般 Python 環境，裡面要有 `notebook`（缺少時可以讓啟動器詢問後安裝 `notebook` + `ipykernel`）。
- Python 3.9 以上。量測電腦是 Python 3.9 + qcodes 0.38.1，所以程式必須能在 3.9 執行。
- 實驗室慣例的環境名稱是 `qcodes`（例如 `E:\Anaconda\envs\qcodes`）。

## 啟動器用的是哪個環境

1. `%LOCALAPPDATA%\NotebookLauncher\settings.ini` 裡存過、而且仍然有效的環境，就用它。
2. 沒有的話，從 conda 的 `environments.txt`、`CONDA_EXE`、登錄檔、`PATH` 和常見安裝位置收集候選，
   只留下裝了 `notebook` 的環境：
   - 只有一個：直接用。
   - 有好幾個，而且其中剛好一個叫 `qcodes`：用 `qcodes`。
   - 其他情況：逐一詢問，或讓使用者自己選資料夾。
3. 選好的環境存回 `settings.ini`，每台電腦各自記住。按住 Shift 開啟（或 `--choose-env`）可以重選。

注意：Python 除了環境本身的 `site-packages`，也會讀**目前登入的 Windows 使用者**的個人套件目錄
（`%APPDATA%\Python\Python3X\site-packages`），而且個人目錄裡的同名套件優先。所以同一個環境，
換一個 Windows 帳號開，可能用到不同版本的 qcodes。要確認實際載入的是哪一套：

```
"<環境資料夾>\python.exe" -c "import qcodes, sys; print(qcodes.__version__, qcodes.__file__, sys.version)"
```

## 設定、紀錄與更新

- 設定與紀錄：`%LOCALAPPDATA%\NotebookLauncher\`（`settings.ini`、`launcher_error.log`、`notebook_server.log`）；Mac 是 `~/Library/Application Support/NotebookLauncher/`。
- 看即時錯誤：雙擊 `Notebook_debug.bat`。
- 設定視窗：開始功能表「Notebook Launcher 設定」或 `"Notebook Launcher.exe" --settings`。
- 自動更新：每天最多檢查一次 GitHub 最新的 Release（自動／先詢問／關閉），下次開啟生效；
  只接受 `https://github.com` 的下載，失敗會還原。
- 會改動環境的功能：缺少 `notebook` / `ipykernel` 等套件時，詢問後用 pip 安裝到所選環境。都會先詢問。

## 測試

```
python -m pytest -q -rs tests
```

雲端測試（推到 `pending` 時自動執行，收更新.bat 會等三個都通過）：

| 名稱 | 平台 | 內容 |
|---|---|---|
| `test-windows` | Windows、Python 3.12 | 編譯 `Notebook Launcher.exe`、打包 `NotebookLauncher-windows.zip`、全部測試（含實際安裝 zip、收更新） |
| `test-macos` | macOS、Python 3.12 | 做出 `Notebook Launcher.app`、打包 `NotebookLauncher-macos.zip`、全部測試（含實際換一次 app） |
| `test-windows-py39` | Windows、Python 3.9 | 用量測電腦的 Python 版本跑全部測試 |

## 發佈

步驟在 [發佈與更新.md](../發佈與更新.md)。簡短版：改好並測過後推到 `pending` → 雲端測試全過 →
在 `D:\notebook-launcher` 雙擊 `收更新.bat`。版本號變了，收更新會推 `vX.Y.Z` tag，`release.yml` 建立 Release，
同事的 Notebook Launcher 會自動更新；版本號沒變，就只更新 GitHub 上的 main。

## 常見問題

| 狀況 | 原因與處理 |
|---|---|
| 關掉瀏覽器後伺服器還在跑 | 正常：伺服器在背景。用控制視窗的「停止」、開始功能表「停止 Notebook」或 `--stop` 結束。 |
| 工作列或開始功能表的圖示變成空白 | 資料夾搬走後，捷徑的圖示路徑還指向舊位置。開一次新位置的 `Notebook Launcher.exe`，`repair_links()` 會自動修正捷徑（含工作列釘選）；還是空白就登出再登入。 |
| 搬了資料夾 | 開一次新位置的 `Notebook Launcher.exe`：原本登記的 exe 不在了，會自動在新位置重建捷徑與「應用程式」登記。 |
| 開起來用到不對的環境 | 按住 Shift 開啟重選；或檢查 `settings.ini` 的環境路徑，以及上面「啟動器用的是哪個環境」。 |
| 雲端測試說版本號不一致 | 有地方的版本號沒改到：用 `python tools/versions.py` 列出，`python tools/versions.py X.Y.Z` 一次改齊。 |
| 收更新停下來 | 看 [發佈與更新.md](../發佈與更新.md) 的「出問題時」。 |
