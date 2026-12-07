# 開發紀錄（給接手的對話 / AI 看）

每次改程式都在這裡記一段：改了什麼、改了哪些檔案、為什麼這樣做、還沒做完的。
**開始改之前先讀這份**，再到 GitHub 看 `pending` 和 `claude/*` 分支有沒有還沒發佈的工作，
新的工作要接在它們後面（不然推 pending 會蓋掉別人的）。
新的一段寫在最上面（`---` 下面）。使用者看的更新說明在 `CHANGELOG.md`；這份寫給開發的人，可以寫技術細節。

---

## 2026-12-07 Release 說明空白的 bug（版本號不變：v1.2.1）

- **Release 說明是空的（inspectr-launcher v1.5.4 先遇到，同一套工具）**：`release.yml` 呼叫 `tools/versions.py --notes "$TAG"`，TAG 是 `v1.5.4`，
  但 `notes()` 只認 `1.5.4`，所以印出空白，`gh release create --notes-file` 就發了空白說明的 Release。
  12-06 建流程時就有，這是第一次推標籤發版才遇到。
- `tools/versions.py`：`notes()` 去掉開頭的 `v`。`tests/test_versions.py`：`--notes v9.8.7`、`notes("v" + VERSION)` 也要讀得到。
- `.github/workflows/release.yml`：說明是空的就 `exit 1`、不發佈；Release 已存在時，說明「只有空白或換行」也算空的，會補上。
  `tests/test_files.py`：`test_the_release_never_publishes_empty_notes`。
- notebook-launcher 還沒用新流程發過版，所以還沒有空白說明的 Release。

## 2026-12-07 加入 docs/worklog.md（版本號不變：v1.2.1）

- 新增 `docs/worklog.md`（這份），規則和 Magic Tool 一樣；`CLAUDE.md`、`AGENTS.md` 固定規則第一條：
  開始改之前先讀 worklog、看 `pending` / `claude/*` 分支，改完記進 worklog。`docs/README.md` 開頭加連結。
- 往回補了到目前為止每一版的紀錄（下面）。
- `tests/test_files.py`：`docs/worklog.md` 要存在，`CLAUDE.md` 要提到它。
- 為什麼：使用者在好幾個對話改不同的軟體，每個 repo 的對話都要看得到別的對話做過什麼。

## 2026-12-07 收更新也等 pending 新加的雲端測試（版本號不變：v1.2.1）

- `tools/receive_update.ps1`：要等的雲端測試 = 這台電腦的 `tools/release.json` 加上 pending 裡的（`Checks-At`，取聯集，
  存在 `$script:NeedChecks`，`Summarize-Checks` 改用它）。
- 為什麼：上一版把 `test-windows-py39` 加進 `release.json`，但收更新是用電腦上舊的 release.json，
  那一次只等了 test-windows、test-macos。取聯集而不是只用 pending 的：pending 少列也不會略過電腦原本就在等的測試。
- `tests/test_receiver.py`：新加的測試還在跑 / 沒通過就不收；pending 不能拿掉電腦已經在等的測試。
  `World.pending(checks=...)` 可以改那一版的 release.json。
- `發佈與更新.md`：雲端測試的說明。

## 2026-12-07 CLAUDE.md、AGENTS.md、docs/README.md、雲端 Python 3.9（版本號不變：v1.2.1）

- 新增 `CLAUDE.md` 與 `AGENTS.md`（內容完全相同，`tests/test_files.py` 檢查）、`docs/README.md`（架構、環境、
  啟動器用哪個環境、設定與紀錄、測試、常見問題）。
- `.github/workflows/test.yml`：新增 `test-windows-py39`（量測電腦是 Python 3.9 + qcodes 0.38.1），
  步驟同 test-windows 但不上傳 zip（`release.yml` 合併 artifact 時不會撞名）；`tools/release.json` 的 `checks` 加上它。
- 打包只放 `docs/*.txt`（使用說明），`docs/README.md` 不進 zip；`test_the_zip_has_no_developer_documents` 檢查。
- 3.9 第一次就抓到：`tests/test_receiver.py` 用了 `Path.write_text(newline=)`（3.10 才有），改成 `write_bytes`。
- 使用者決定：只改文件時維持原版號，收更新只移動 main、不發 Release。
- 還沒做：3.9 的雲端測試沒有裝 qcodes 0.38.1 / plottr；「禁止安裝套件」的設定等量測電腦要用時再做。

## 2026-12-06 pending → 收更新.bat 流程（另一個對話）

- `.github/workflows/test.yml`：推到 `pending` 或 `claude/*` 時，Windows 編譯 exe、Mac 做出 app、打包 zip、跑全部測試，zip 實際安裝一次。
- `.github/workflows/release.yml`：推上版本 tag 時用測過的 zip 建 Release（說明取自 `CHANGELOG.md`）；可以 dry_run 只演練。
- `收更新.bat` + `tools/receive_update.ps1`：確認雲端測試全過 → main 移到 pending → 版本號較新才推 tag；
  等待時顯示大約還剩幾分鐘；從 pending 開的 Pull Request 不重跑測試，「略過」不算通過。
- `tools/versions.py`（所有版本號一起改、一起檢查）、`tools/release.json`、`CHANGELOG.md`、`發佈與更新.md`、`tests/`。

## 2026-12-03 v1.2.1 工作列 / 開始功能表圖示變空白、整理 repo

- 原因：資料夾從「下載」搬到 `D:\` 後，Windows 只更新捷徑的目標、沒更新圖示路徑，舊資料夾刪掉後圖示就空白。
- `src/notebook_launcher.c`：每次開啟 `repair_links()` 修正自己的捷徑（開始功能表、桌面、傳送到、工作列 / 開始功能表釘選），
  `registered_exe_gone()`：登記的 exe 不在了就安靜地 `install(1)` 重建。程式碼和 inspectr-launcher 的同一段相同。
- 整理 repo：之前用網頁上傳的檔案都在最外層，v1.2.0 的 exe 其實是用 `src/` 裡舊的 v1.1.0 原始碼 build 的；
  搬回 `src/`、`macos/`、`docs/`、`.github/workflows/`。
