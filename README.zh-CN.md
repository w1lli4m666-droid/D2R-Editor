# D2R Editor

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [한국어](README.ko.md) · [日本語](README.ja.md)

适用于 Windows x64 的《暗黑破坏神 II：狱火重生》离线存档编辑器。支持 **v105** 角色和共享储物箱。贴图与人物模板已内置。

**[下载最新版 D2R-Editor.exe](https://github.com/w1lli4m666-droid/D2R-Editor/releases/latest/download/D2R-Editor.exe)** · [版本说明与校验文件](https://github.com/w1lli4m666-droid/D2R-Editor/releases/latest)

## 切换语言

首次启动时跟随 Windows 显示语言。支持英文、简体中文、繁体中文、韩文和日文，其他语言默认使用英文。点击右上角的国旗菜单即可切换，软件会记住选择。选择 **跟随 Windows** 可恢复自动识别。

## 第一次使用

1. 退出游戏，备份整个离线存档目录。默认位置为 `%USERPROFILE%\Saved Games\Diablo II Resurrected`。
2. 双击 `D2R-Editor.exe`。将 `.d2s` 拖入窗口，或点击 **人物模板** 新建角色。启动时不会自动加载任何角色。
3. 修改后点击 **导出副本**，先保存到其他目录。共享箱需要单独点击 **导出共享箱副本**。保留原始备份，确认游戏能读取副本后再继续使用。

程序只在本机处理文件。**导出分享包** 会生成角色 ZIP，供你自行分享。

## 编辑操作

| 页面 | 操作 |
| --- | --- |
| 人物模板 | 8 个职业的空白角色和 23 套 99 级配装。悬停查看主要技能 |
| 装备与物品 | 左键打开物品编辑窗口，右键点击空格添加物品，拖动调整位置。可编辑外观、鉴定状态和词条 |
| 技能 | 左键加 1，右键减 1。按住 Shift 每次加减 20，编辑范围为 0–99。悬停查看技能说明与前置技能 |
| 角色属性 | 修改属性、资源和金币。按住 Shift 点击箭头可调整 5 点 |
| 编年史 | 查看暗金、套装和符文之语，筛选缺失物品。可切换当前持有物品和共享箱历史记录 |
| 传送点和任务 | 按难度、章节修改进度，支持批量完成 |
| 共享储物箱 | 拖入 v105 共享箱 `.d2i`，查看物品、修改普通页金币、在角色和共享箱之间复制物品 |

单件物品也使用 `.d2i` 扩展名。导入单件时，在物品栏右键空格，选择 **导入单件 .d2i**。

## 已知限制

- 仅面向离线单机存档。编辑器允许超过常规点数和技能等级，游戏可能重置或拒绝异常数值。
- 堆叠页只读。属性合计为估算值，任务标记不会生成任务物品。编年史中的示例属性不代表实际掉落值。
- 部分物品共用底材贴图。可选择导入本机游戏资源。程序设置与缓存保存在 `%LOCALAPPDATA%\D2RHeroEditor`。

## 从源码运行和打包

使用带 Tk 的 Windows x64 Python 3.12，在仓库根目录运行以下 PowerShell 命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe desktop.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe build.py
```

单文件输出至 `dist\D2R-Editor.exe`。发布页提供 SHA-256，可用 `Get-FileHash .\D2R-Editor.exe -Algorithm SHA256` 核对。

## 致谢

本项目基于 [D2R Jamella Editor](https://github.com/scorchmuff1n/D2R_Jamella_Editor)，界面与模板参考 [D2Emu](https://d2emu.com/hero)。详见 [来源说明](NOTICE.md) 和 [代码许可](LICENSE)。游戏素材与商标归各自权利人所有。本项目为非官方工具。
