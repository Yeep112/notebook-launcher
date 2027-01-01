# 開發紀錄（給接手的對話 / AI 看）

每次改程式都在這裡記一段：改了什麼、改了哪些檔案、為什麼這樣做、還沒做完的。
**開始改之前先讀這份**，再到 GitHub 看 `pending` 和 `claude/*` 分支有沒有還沒發佈的工作，
新的工作要接在它們後面（不然推 pending 會蓋掉別人的）。
新的一段寫在最上面（`---` 下面）。使用者看的更新說明在 `CHANGELOG.md`；這份寫給開發的人，可以寫技術細節。

---

## 進行中

- **`claude/rules` 上等著的（2027-01-01，Yeep Hub 對話，只改規則，跟著下一版一起收）**：使用者 21:21「如果開始跑測試了 新加的任何功能都可以並進下一個版本 不要因此打斷測試 寫進所有軟體的repo中」。`CLAUDE.md`（有整份規則的 `AGENTS.md` 也是）多一節「測試跑起來以後，新加的功能併進下一版」。

開工時在這裡寫一行：誰（哪個對話／主題）、佔了哪個版本（同時推 `claim/<版本>` 分支）、正在改哪些檔案、開始時間；推上 `pending` 後移掉。

（目前沒有）

## v1.4.0（2026-12-31，Yeep Hub 對話）— 給別人用之前的 20 件事，剩下的三件補完｜狀態：已推 pending

使用者 2026-12-31 13:44「好 把沒有完成的都做完」。
- `docs/隱私.md`、README（中英文）；`SMALL_TEXT`、`enter_presses_buttons`、`scroll_to`、設定視窗的 Esc；`tests/test_gui.py` 四個新測試。
- 解除安裝不會刪 `%LOCALAPPDATA%\NotebookLauncher` 的紀錄。沒有改行為，寫在說明裡。
- `claude/rules` 上等著的一起合進來：
  - **`claude/rules` 分支，等下一版合進來一起收**（2026-12-29，Yeep Hub 對話；使用者 20:03 同意）：`.github/claim_cleanup.py` 多清 `claude/*`（內容全部在 main、14 天沒動、不是 `claude/rules` 才刪；有沒發佈過的就留著）。和 yeep-core 1.18.0 同一份，只動 `.github/`，程式沒有改。

## v1.3.5（2026-12-28，Yeep Hub 對話）— 雲端工作加時間上限，停住了會自己結束｜狀態：已推 pending
- 看到的：使用者 12-28 01:30 收了 v1.3.4，main 和標籤都推上去了，但是 Release 一直沒有出現（網站還是 v1.3.3）。發佈那一次（run 52143538586）的 `test-macos` 從 01:15 停到 07:16，被 GitHub 的六小時上限取消，`publish` 就沒有跑。同一個 commit 在 pending 上那次的 Mac 測試 94 秒就過了。
- 改了：`test.yml` 每個工作 `timeout-minutes: 20`、`release.yml` 15；測試加 `-o faulthandler_timeout=120`，停住兩分鐘就把停在哪一行印出來。`tests/test_files.py` 檢查每個工作都有上限。程式沒有改。
- 推上 pending 後又停住一次，這次是 `test-windows`（run 52318371574），被 20 分鐘的上限結束；GitHub 逾時結束的工作不留紀錄，所以改成測試自己停兩分鐘就結束、印出停在哪一行（`faulthandler_exit_on_timeout`）。
- **發佈時不重新測**：同一個 commit 在 pending 上已經全部通過、zip 也在，`release.yml` 就直接用那一份（新的 `tools/tested_run.py`，只認這個 repo 推到 pending、全部通過的那一次）；找不到才重新測。少一次停住的機會，收更新也少等約 5 分鐘。
- `test_background_work_does_not_freeze_the_window` 數一秒內動了幾次，雲端 Mac 忙的時候只有 9 次（要 10 次）就沒過：改成看背景忙的那段時間視窗有沒有在動。
- **還不知道是哪一個測試停住**：那次的紀錄什麼都沒印（pytest -q 一行 72 個才印）。實驗分支上 Windows、Mac 重複跑了約 80 輪都沒有停住，很少發生。下次再停住，紀錄裡就看得到。
- v1.3.4 不補發：這一版收了，Release 直接從 v1.3.3 到 v1.3.5。

## v1.3.4（2026-12-27，Tallomi 對話）— 共用規則加「測試：通過的不重跑，被打斷只補跑剩下的」（只改規則）｜狀態：已推 pending
- 使用者 2026-12-27 19:36（Tallomi 對話）：「如果之前全部通過 就不用重跑了？」「對於其他軟體也是如此 一起放入repo吧」。`CLAUDE.md`、`AGENTS.md` 加一節「測試：通過的不重跑，被打斷只補跑剩下的」（原稿在 Yeep Hub 的 `CLAUDE.md`，用它的 `tools/privacy_rule.py --write` 放）；程式沒有改。
- 同一版再加一節「只改規則，不單獨出一版」（使用者 21:58 從建議清單選的）：以後只改規則放在 `claude/rules` 分支，跟著下一個有功能的版本一起收；隱私、更新的保護這幾種照舊馬上出。這一版還沒收，所以疊在同一版，版本號不變。

## v1.3.3 再加一筆（2026-12-26，Yeep Hub 對話）— 收更新時由現在這一版先檢查新版｜狀態：已推 pending（和「只改規則」那一筆同一版，還沒收）
- 使用者 2026-12-25 的規則「舊版檢查新版」，12-26 21:50 同意接上這裡（最後兩個還沒接的）。`CLAUDE.md`、`AGENTS.md` 補上那一節。
- 新檔 `tools/gate_check.py`、`tools/gate.json`、`tools/yeep_core/`（yeep-core 1.16.0 的 updategate、vendor）。`tools/receive_update.ps1`：雲端測試過、你按過「收下」之後，改任何東西之前叫它。
  結束碼 77 才繼續；按 N、關視窗、當掉、找不到 Python、少了檔，一律停下來、什麼都不改（結果 `gate`）。`-Yes` 和 Yeep Hub 的確認都不能代替。
- 檢查那一行直接寫在主程式、不包成函式：PowerShell 會把函式裡的輸出收走，Python 就不知道自己有視窗可以問。
- 只動開發用的檔，給同事的 zip 沒有變，版本號不變。**v1.3.2 的收更新還沒有這個檢查，所以收這一版時不會問，下一版才開始。**
- 測試：`tests/test_receiver.py`、`tests/test_gate_check.py`。

## v1.3.3（2026-12-26，Yeep Hub 對話）— 隱私規則加「擁有者和使用者分開」（只改規則）｜狀態：已推 pending
- 使用者 2026-12-26 19:13（Yeep Hub 對話）：分享出去的都是使用者介面、不能從使用者介面回溯擁有者模式，寫進所有 repo。`CLAUDE.md`（有完整規則的 `AGENTS.md` 也是）隱私那一節加「擁有者和使用者分開」；程式沒有改。

## v1.3.2（2026-12-25，Yeep Hub 對話）— 隱私規則加「規則和詢問不算保障」（只改規則）｜狀態：已推 pending

使用者 00:53 要求：Daybook 的隱私規則多的那一段「規則和詢問不算保障」（使用者 2026-12-24 說的）放進每個軟體。
- `CLAUDE.md`、`AGENTS.md` 那一節多四行（原稿在 Yeep Hub 的 `CLAUDE.md`，用 `tools/privacy_rule.py --write` 放過來）。程式沒有改。這個 repo 還沒有 `docs/隱私.md`，第一次改到資料出口時再建。

## v1.3.1（2026-12-24，Yeep Hub 對話）— 會涉及使用者隱私的改動先問（只改規則）｜狀態：已推 pending

使用者 20:39 要求寫進每個 Yeep 軟體的 repo：「如果有任何對話需要更改任何東西 要涉及我的隱私的時候在那個對話提醒『這樣做會涉及我的隱私』再三跟我確認 除非我同意 不然就是忽略不做」。
- `CLAUDE.md`、`AGENTS.md` 多「會涉及使用者隱私的改動」。原稿在 Yeep Hub 的 `CLAUDE.md`，要改先改那裡，再用 Yeep Hub 的 `tools/privacy_rule.py <資料夾> --write` 放過來。程式沒有改。
- 使用者 20:48 補一條（同一節最後）：修改、優化時自己建測試檔把功能測過，用完刪掉。

## v1.3.0（2026-12-15，Yeep Hub 對話）— Yeep Hub 卡片的即時數據、「用 Notebook Launcher 打開（…）」｜狀態：已推 pending

使用者 10:49 貼回 Yeep Hub 對話的改進清單第 2 項（「Magpie、Inspectr、Notebook Launcher 也寫即時數據…也能用「用 X 打開」互相帶資料」）。
同一批：yeep-core 1.7.0、Yeep Hub v0.18.0（apps.json `accepts`：Notebook Launcher `notebook, sample`）、LowTempAnalysis v2.55.0、Magic Tool v0.65.0。

- `notebook_launcher.py` 多一段「Yeep Hub：即時數據、軟體之間」：不用 yeep-core，照 Yeep Hub `docs/integration.md` 的檔案格式自己讀寫
  （`yeep_dir`、`write_hub_status`、`yeep_announce`、`take_messages`、`find_recent`、`file_from_messages`；兩個 launcher 這一段一樣，改的時候兩邊一起改）。
- 最近開過的檔記在這台電腦的資料夾（`recent_notebooks.json`，最多 15 個、只留還在的）；Yeep Hub 卡片只放檔名和 context（notebook、檔名開頭像樣品編號就放 sample），不放完整路徑。
- 收件匣只收 open，名字只在最近開過的檔裡比對（notebook 同名優先，不然名字裡有那個樣品編號、最近開的那本），找不到就說一聲、照平常打開；不會拿訊息開任意路徑。拿走時記一筆 `_log.jsonl`（Yeep Hub「軟體間」的「已收到」）。
- `main`：`ensure_packages` 之後 `file_from_messages`（這次沒指定檔案才用）；`open_notebook` 開檔時 `remember_file`＋`write_hub_status`；小視窗 root 的 `<FocusIn>`（2 秒最多一次）也收，開檔走 `run_busy`。
- 測試：`tests/test_yeep.py`（測試時 LAUNCHER_DATA_DIR 指到暫存，沒設 Yeep 的環境變數也不碰真的 Yeep Hub）。

## 2026-12-15 v1.2.3 追加（Yeep Hub 對話）：用完的 claim 分支由 GitHub Actions 自動刪｜狀態：已推 pending

使用者 00:10「除了 Tallomi 都加上去吧」：Claude 在雲端刪不了分支（代理擋，HTTP 403）。v1.2.3 還沒發佈，所以併進同一版（只加 CI，不改程式）。

- `.github/workflows/claim-cleanup.yml`、`.github/claim_cleanup.py`（各 Yeep repo 同一份）：每次推 pending／發佈到 main 時，從 commit 第一行找出最大的版本號，
  `claim/<版本>` ≤ 它的刪掉，比較大的留著；只碰 `claim/x.y.z`，`claude/*`、main、pending 都不動。`tests/test_claim_cleanup.py`。

## 2026-12-14 v1.2.3 追加（Yeep Hub 對話）：收更新留下最後幾行、從 Yeep Hub 收時不再問｜狀態：已推 pending

使用者 22:16 貼回 Yeep Hub 的改進清單第 1、2 項。v1.2.3 還沒發佈，併進同一版。

- `tools/receive_update.ps1`：`Say` 同時把印出來的字記在 `$script:Said`；`Mark-Finish` 多寫 `tail`（最後 30 行，`Said-Tail`）到 `.git/yeep-receive.json`，
  格式和 yeep-core 1.5.0 receivemark 一樣（Yeep Hub v0.11.0 起在卡片、通知、AI 說原因）。
- `Confirmed-In-Hub`：`YEEP_RECEIVE_BY=yeephub` 而且 `YEEP_RECEIVE_CONFIRMED=1`（Yeep Hub 按「收更新」前問過你，不是 AI 叫的）→ 不再 `Read-Host`「收下並發佈？」。
  直接在資料夾雙擊沒有這個變數，照舊問。Yeep Hub 看到這個檔案裡有 `YEEP_RECEIVE_CONFIRMED`（`apps.json` 的 `owner.confirm_marker`）才在背景收。
- 兩個 launcher 的 `receive_update.ps1`、`tests/test_receiver.py` 一模一樣（`test_last_lines_kept_and_hub_confirmed`）。

## 2026-12-14 v1.2.3 yeep.json（Yeep Hub 認得這個資料夾）｜狀態：已推 pending

- 16:44 追加：推 pending 之前的檢查 `tools/prepush.py`（從 yeep-core 1.3.0 整份複製成 `tools/prepush_core.py`；launcher 同版號可以（只更新 main），那版的 tag 已經在就要改版號）：版本號要比 main 新（收過的版號不再推）、接在最新的 pending 和 main 後面。CLAUDE.md／AGENTS.md 加一條。只給 Claude 推之前用，不影響軟體本身。

- 13:15 追加：收更新等雲端測試時，要等的測試都過了也再查 `actions/runs?head_sha=`：有 workflow 還在排隊（例如之後加了 AI 審查）就繼續等（`Get-QueuedWorkflows`、`Invoke-GhApi`）。測試 `queued_workflow`（Windows CI）。

- **收更新兩邊互相提醒**（使用者 12:29、12:35）：`tools/receive_update.ps1` 加 `Mark-*`（格式和 yeep-core receivemark、Yeep Hub 一樣，寫 `.git/yeep-receive.json`）：
  另一邊正在收（pid 還在、三小時內）→ `busy` 不開始；開始時印上次收更新；`Finish` 時記結果（沒東西可收不蓋掉）。`YEEP_RECEIVE_BY=yeephub` 是 Yeep Hub 跑的。
  兩個 launcher 的 ps1、tests/test_receiver.py 一樣。PowerShell 只能在雲端 Windows 測（本機沒有 pwsh）。CLAUDE.md／AGENTS.md 加規則。

- 使用者要每個 Yeep 軟體都放一份 `yeep.json`（YeepHub v0.7.0 起的格式，見 YeepHub 的 `docs/integration.md`）：
  Yeep Hub 的「加入既有資料夾」和打開時自動找（已知資料夾旁邊一層）都靠它認得這是 Notebook Launcher、怎麼打開、版本號在哪。
- `yeep.json`（新）：用 YeepHub 的 `tools/make_yeep_json.py notebook` 產生（id 跟 YeepHub 的 apps.json 一樣，所以只是「這個軟體裝在這裡」，不另外加卡片）。
- 包進 zip：`.github/workflows/test.yml` 兩個 Package 步驟的 Copy-Item 加 `yeep.json`（release.yml 用的就是這個 zip）；`apply_update` 會把 zip 裡的檔案都放進安裝資料夾，所以舊版自動更新後也會有。
- 第一次推上去 test-macos 失敗：Mac 的工作也設了 `PACKAGE_ZIP`（指到 .app 的 zip，本來就不放 yeep.json），測試卻檢查裡面要有；改成只檢查 Windows 的 zip（檔名含 windows）。不是重跑碰運氣。
- `tests/test_files.py::test_yeep_json_for_yeep_hub`：格式、路徑不能跑出去、版本號的 regex 讀得到、兩個 Copy-Item 都有、CI 上 zip 裡真的有。
- CLAUDE.md／AGENTS.md 的「打包進 zip 的只有」加 `yeep.json`。
- 這個 launcher 不寫即時數據（使用者只要 Tallomi、LowTempAnalysis、Magic Tool 寫）。Mac 的 .app 裡沒有放 yeep.json（Yeep Hub 在 Mac 找 `Notebook Launcher.app` 旁邊），之後要再加。
- 追加（同一版、還沒收；使用者 12:03 收 Yeep Hub 遇到「rate limit exceeded」、同意借用已登入的 GitHub 帳號）：`tools/receive_update.ps1` 加 `Get-GhToken`（`git credential fill`，不跳視窗、只放記憶體、只用在 api.github.com；`YEEP_NO_GH_TOKEN=1` 關）、`Get-RateReset`、`Reset-Text`；`Get-CheckRuns` 借用登入、401 不借用再試；`Wait-Checks` 遇到查詢次數用完就等到恢復（超過原本的時間再多 45 分鐘才停，結果 `ci_ratelimit`），讀不到再試 5 次。`-ChecksFile` 可以寫 `rate_limited` 模擬。`tests/test_receiver.py` 一項（Windows 才跑）、ENV 設 `YEEP_NO_GH_TOKEN=1`。兩個 launcher 的 receive_update.ps1 一模一樣。
- 追加（同一版、還沒收）：Mac 的 .app 也放 yeep.json：新檔 `macos/yeep.json`（launch = Contents/MacOS 的執行檔、version = Contents/Resources 的 .py，路徑相對於 .app），`macos/make_app.py` 的 RESOURCES 加它；Yeep Hub v0.9.0 的 `localapps` 會從 `X.app/Contents/Resources/yeep.json` 讀、把「裝在哪」換成 .app 所在的資料夾。測試 `test_mac_yeep_json_inside_app`（實際 build 一個 .app 檢查）、CI 的 Mac zip 也檢查。
- 沒推 `claim/v1.2.3`：Claude 的環境刪不了 GitHub 上的分支，推了會留下一個要使用者手動刪的分支；同一個對話一次只做一個軟體，不會撞號。

## 2026-12-12 v1.2.2 整合第 1 階段：「正在啟動」小視窗、控制視窗不卡、設定視窗可捲動、共用規則（主對話的整合任務）

- 佔號：`claim/v1.2.2`（2026-12-12 11:56 UTC 開工）。推上 pending 後要刪，但 Claude 的環境刪不了 GitHub 上的分支（`git push --delete` 和 API 都被擋），請使用者在 GitHub 的 Branches 頁刪掉 `claim/v1.2.2`；之後的對話看到它還在、而 pending／main 已經是 v1.2.2 以上，就當作沒人佔。
- 第一次推上去雲端 `test-windows-py39` 有 1 個 GUI 測試失敗：Windows 的 Python 3.9 在同一個行程連續開好幾個 `tk.Tk()` 時，第 6 個讀不到 Tk 自己的檔案（`couldn't read file .../tk8.6/scrlbar.tcl`）。launcher 本身每個行程只開一個 Tk，只有測試會這樣；`tests/test_gui.py` 改成整個檔案共用一個 Tk（每個測試開自己的 Toplevel，設定視窗用 `parent=`），不是重跑碰運氣。
- **「正在啟動」小視窗（Windows）**：以前點開後要等伺服器起來（最多 `SERVER_START_TIMEOUT` = 45 秒）控制視窗才出現，中間什麼都沒有。
  `notebook_launcher.py` 新增 `start_splash()` / `stop_splash()` / `run_splash()` / `splash_command()`：另開一個子行程
  `pythonw notebook_launcher.py --launcher-splash <秒數>` 顯示「正在啟動 Jupyter Notebook…」＋跑動的進度條。
  子行程讀 stdin：主行程 `stop_splash()`（關掉 stdin）或主行程結束（pipe 斷掉）就關；超過 0.5 秒（`SPLASH_DELAY`）才出現，
  伺服器已經在跑的快速開啟不會閃一下；最多 `SPLASH_LIFETIME`（75 秒）自己關。
  `main()`：`open_notebook()` 前 `start_splash()`；控制視窗出現時 `root.after_idle(stop_splash)`；已經有控制視窗、出錯、結束時都 `stop_splash()`。
  用子行程而不是同一行程的執行緒：主行程的啟動流程（`open_notebook`、訊息框）完全沒動，風險最小；inspectr-launcher 用同一套（plottr 的 import 不能搬到執行緒）。
  只在 Windows（macOS 本來就先開控制視窗再開 Notebook）；`LAUNCHER_NO_WINDOW` / `LAUNCHER_NO_SPLASH` 時不開。
- **控制視窗每 5 秒卡一下**：`refresh_status()` 在 Tk 主執行緒呼叫 `running_servers()`（每個伺服器最多等 2 秒）。
  新增 `run_in_background(root, work, done)`：work 在背景執行緒跑，`root.after` 輪詢，done 在 Tk 主執行緒更新畫面（Tk 只能在主執行緒碰）；
  同一時間只查一次（`status_check["running"]`）。`on_close()` 和設定視窗的「重新整理」還是同步查（使用者按了才查，沒列為這次的範圍）。
- **設定視窗在 1366×768、125% 時「關閉」跑到螢幕外**：各區塊放進 Canvas + Scrollbar 的可捲動框，「關閉」那一列固定在最下面；
  `fit_to_screen()`：高度不超過 `usable_screen_height()`（螢幕高 − 110，扣工作列和標題列），放得下就不顯示捲軸；
  滑鼠滾輪（Windows / macOS 的 `<MouseWheel>`、X11 的 Button-4/5）可捲；視窗置中。`run_settings_window(on_ready=)` 給測試用。
- **游標放最後（使用者 2026-12-11 規則）**：`put_cursor_at_end_on_click(root)` 用 `bind_class` 把 FocusIn 套到 Entry / TEntry / TCombobox /
  Spinbox / TSpinbox / Text：`after_idle`（等 Tk 自己的點擊處理完）把游標移到最後、取消全選。控制視窗和獨立開的設定視窗都呼叫。
  目前的視窗只有唯讀下拉選單，沒有可以打字的框；先裝好，以後加的輸入框自動適用。「展開／收起」：這個 launcher 沒有，略過。
- `CLAUDE.md` / `AGENTS.md`：固定規則加「游標放最後」「展開／收起點整列」「測試暫存資料用完就刪」三條；加「好幾個對話同時更新」整節；測試段落加 GUI 測試說明。
  這份 worklog 最上面加「## 進行中」。
- `tests/conftest.py`：測試資料夾（`launcher_test_data_…`）整輪跑完刪掉（以前每跑一次留一個在暫存資料夾）。
- 新增 `tests/test_gui.py`（11 個，真的 Tk 視窗，Linux 用 xvfb-run；沒有顯示器就略過）：游標放最後（Entry / ttk.Entry / Combobox / Spinbox / Text）、
  已經在框裡可以移動游標、背景工作不卡視窗且結果回主執行緒、背景工作失敗、設定視窗在小螢幕可捲動且「關閉」在畫面內、大螢幕沒有捲軸、
  小視窗出現與關閉、快速開啟不出現、超過時間自己關、`start_splash` / `stop_splash`。`tests/test_files.py`：共用規則寫在 CLAUDE.md、worklog 有「進行中」。
- 截圖檢查（xvfb 1366×768、tk scaling 125%、1920×1200）：設定視窗可捲、「關閉」在底部；小視窗置中。
- 版本號 1.2.2（`tools/versions.py`）、`CHANGELOG.md`、`docs/使用說明.txt`（多一行說明小視窗）、`docs/README.md`（架構、測試）。
- 還沒做：沒有在真的 Windows 125% 縮放實機看過（雲端 Windows 測試會開真的 Tk 視窗跑 test_gui.py）；
  `on_close()` 的伺服器查詢還是同步的；第 3 階段要把兩個 launcher 合併成 Yeep Hub，這次的 `run_in_background` / 小視窗做法兩邊一致，合併時直接共用。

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
