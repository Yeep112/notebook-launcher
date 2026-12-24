# 更新紀錄

每一版改了什麼，最新的放最上面。發佈時（收更新.bat → GitHub Actions）最新一段會變成 GitHub Release 的說明，
同事收到更新時看到的就是這段。格式：「## vX.Y.Z」標題，下面條列。

## v1.3.2

- 功能沒有改變：只更新開發用的規則（隱私要從技術上擋住，不需要的資料從源頭就不給）

## v1.3.1

- 功能沒有改變：只更新開發用的規則（要改的東西會涉及使用者隱私時，一定先問、沒同意就不做）

## v1.3.0

- Yeep Hub 的 Notebook Launcher 卡片多「最近打開」的 notebook 名稱（只有檔名）
- Yeep Hub 可以「用 Notebook Launcher 打開（P038）」：例如在 LowTempAnalysis、Magic Tool 的卡片「⋯」選它，會打開你最近開過、名字裡有那個樣品編號的 notebook（或同名的）；找不到會說一聲。小視窗開著時切回來也會收

## v1.2.3

- 收更新（開發者用）：多個 Claude 對話同時改時用來佔版本號的 claim 分支，推上 pending 之後由 GitHub 自動刪掉，不用再手動刪
- 收更新（開發者用）：收完把最後幾行記下來，在資料夾雙擊收的那次沒發佈，Yeep Hub 也說得出原因；從 Yeep Hub 收時（Yeep Hub 已經問過你）不再問「收下並發佈？」，Yeep Hub 可以在背景收
- 安裝資料夾多一個 `yeep.json`：Yeep Hub 可以用「加入既有資料夾」或自動找到 Notebook Launcher 裝在哪裡
- Mac：`Notebook Launcher.app` 裡也放了 `yeep.json`（Contents/Resources），Mac 上的 Yeep Hub 選 .app 或它所在的資料夾都認得
- 收更新（開發者用）查 GitHub 時借用這台電腦 GitHub Desktop／Git 已經登入的帳號；GitHub 查詢次數用完時會說幾點恢復、等到那時候，不會直接停
- 收更新（開發者用）：在資料夾雙擊收更新.bat 和從 Yeep Hub 收互相提醒——一邊正在收另一邊不會同時開始；開始時會說上次是誰、幾點收了哪一版

## v1.2.2

- 開啟時先出現「正在啟動 Jupyter Notebook…」小視窗，開好後換成控制視窗（以前啟動那十幾秒什麼都看不到，容易以為沒反應又多按幾次）
- 控制視窗不會每 5 秒卡一下了（查詢 Notebook 伺服器狀態改在背景進行）
- 設定視窗在小螢幕（例如 1366×768、125% 縮放）放不下時可以捲動，「關閉」按鈕固定在最下面，不會跑到螢幕外
- 文字輸入框點進去時，游標會在文字最後面

## v1.2.1

- 目前的版本（更早的版本請看 GitHub 的 Releases 頁）
