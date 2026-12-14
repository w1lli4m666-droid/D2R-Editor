# D2R Editor

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [한국어](README.ko.md) · [日本語](README.ja.md)

適用於 Windows x64 的《暗黑破壞神 II：獄火重生》離線存檔編輯器。支援 **v105** 角色和共用儲物箱。貼圖與人物範本已內建。

**[下載最新版 D2R-Editor.exe](https://github.com/w1lli4m666-droid/D2R-Editor/releases/latest/download/D2R-Editor.exe)** · [版本說明與驗證檔](https://github.com/w1lli4m666-droid/D2R-Editor/releases/latest)

## 切換語言

首次啟動時跟隨 Windows 顯示語言。支援英文、簡體中文、繁體中文、韓文和日文，其他語言預設使用英文。點選右上角的國旗選單即可切換，軟體會記住選擇。選擇 **跟隨 Windows** 可恢復自動辨識。

## 第一次使用

1. 退出遊戲，備份整個離線存檔資料夾。預設位置為 `%USERPROFILE%\Saved Games\Diablo II Resurrected`。
2. 雙擊 `D2R-Editor.exe`。將 `.d2s` 拖入窗口，或點選 **人物範本** 新建角色。啟動時不會自動載入任何角色。
3. 修改後點選 **匯出副本**，先保存到其他資料夾。共用箱需要單獨點選 **匯出共用箱副本**。保留原始備份，確認遊戲能讀取副本後再繼續使用。

程序只在本機處理檔案。**匯出分享包** 會生成角色 ZIP，供你自行分享。

## 編輯操作

| 頁面 | 操作 |
| --- | --- |
| 人物範本 | 8 個職業的空白角色和 23 套 99 級配裝。懸停查看主要技能 |
| 裝備與物品 | 左鍵打開物品編輯窗口，右鍵點選空格添加物品，拖動調整位置。可編輯外觀、鑑定狀態和詞綴 |
| 技能 | 左鍵加 1，右鍵減 1。按住 Shift 每次加減 20，編輯範圍為 0–99。懸停查看技能說明與前置技能 |
| 角色屬性 | 修改屬性、資源和金幣。按住 Shift 點選箭頭可調整 5 點 |
| 編年史 | 查看暗金、套裝和符文之語，篩選缺失物品。可切換當前持有物品和共用箱歷史記錄 |
| 傳送點和任務 | 按難度、章節修改進度，支援批量完成 |
| 共用儲物箱 | 拖入 v105 共用箱 `.d2i`，查看物品、修改普通頁金幣、在角色和共用箱之間複製物品 |

單件物品也使用 `.d2i` 擴展名。匯入單件時，在物品欄右鍵空格，選擇 **匯入單件 .d2i**。

## 已知限制

- 僅面向離線單機存檔。編輯器允許超過常規點數和技能等級，遊戲可能重置或拒絕異常數值。
- 堆疊頁只讀。屬性合計為估算值，任務標記不會生成任務物品。編年史中的示例屬性不代表實際掉落值。
- 部分物品共用底材貼圖。可選擇匯入本機遊戲資源。程序設定與快取保存在 `%LOCALAPPDATA%\D2RHeroEditor`。

## 從原始碼執行和打包

使用帶 Tk 的 Windows x64 Python 3.12，在倉庫根資料夾執行以下 PowerShell 命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe desktop.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe build.py
```

單一檔案輸出至 `dist\D2R-Editor.exe`。發行頁提供 SHA-256，可用 `Get-FileHash .\D2R-Editor.exe -Algorithm SHA256` 核對。

## 致謝

本專案基於 [D2R Jamella Editor](https://github.com/scorchmuff1n/D2R_Jamella_Editor)，介面與範本參考 [D2Emu](https://d2emu.com/hero)。詳見 [來源說明](NOTICE.md) 和 [程式碼授權](LICENSE)。遊戲素材與商標歸各自權利人所有。本專案為非官方工具。
