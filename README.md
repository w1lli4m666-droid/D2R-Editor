# D2R Editor

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [한국어](README.ko.md) · [日本語](README.ja.md)

A Windows x64 desktop editor for offline Diablo II: Resurrected **v105** characters and shared stashes. Item art, skill icons and character templates are bundled for offline use.

**[Download D2R-Editor.exe](https://github.com/w1lli4m666-droid/D2R-Editor/releases/latest/download/D2R-Editor.exe)** · [Release notes and checksum](https://github.com/w1lli4m666-droid/D2R-Editor/releases/latest)

## Language

On first launch the editor follows the Windows display language. It supports English, Simplified Chinese, Traditional Chinese, Korean and Japanese. Other languages default to English. Use the flag menu at the top right to change languages. Your choice is remembered until you select **Follow Windows**.

## Quick start

1. Close the game and back up your entire offline save folder. The usual location is `%USERPROFILE%\Saved Games\Diablo II Resurrected`.
2. Run `D2R-Editor.exe`. Drop a `.d2s` file into the window or choose **Templates** to create a character. The editor starts with no save loaded.
3. Choose **Export copy** to export a character to a separate folder. Use **Export stash** separately for a shared stash. Keep the backup until you have verified the edited files in the game.

Save processing is local. **Export ZIP** creates a ZIP containing the character for you to share manually.

## Controls

| Tab | Actions |
| --- | --- |
| Templates | Start with any of eight classes or choose from 23 level-99 builds. Hover to preview the main skills |
| Equipment | Click an item to edit its appearance, identification or modifiers. Right-click an empty cell to add an item. Drag to move |
| Skills | Left-click to add a level and right-click to remove one. Hold Shift for steps of 20 within 0–99. Hover for effects and prerequisites |
| Stats | Edit attributes, resources and gold. Shift-click a spinner arrow for steps of five |
| Chronicle | Browse uniques, sets and runewords. Filter missing entries and switch between current holdings and shared-stash history |
| Waypoints and quests | Edit by difficulty and act or mark entries complete in bulk |
| Shared stash | Drop a v105 stash `.d2i` file to view items, edit gold on regular tabs or copy items between a character and the stash |

Individual items also use the `.d2i` extension. To import one, right-click an empty inventory cell and select **Import .d2i**.

## Limitations

- For offline single-player saves only. The game may reset or reject skill levels and point allocations beyond its normal limits.
- Stackable tabs are read-only. Stat totals are estimates. Quest flags do not create quest items. Example rolls in the Chronicle can differ from actual drops.
- Some items share base artwork. Local game assets can optionally be imported. Settings and cache live in `%LOCALAPPDATA%\D2RHeroEditor`.

## Run, test and build

Use Windows x64 Python 3.12 with Tk. Run these commands in PowerShell from the repository root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe desktop.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe build.py
```

The single-file build is written to `dist\D2R-Editor.exe`. Compare the release checksum with `Get-FileHash .\D2R-Editor.exe -Algorithm SHA256`.

## Credits

Based on [D2R Jamella Editor](https://github.com/scorchmuff1n/D2R_Jamella_Editor), with interface references and builds from [D2Emu](https://d2emu.com/hero). See the [credits](NOTICE.md) and [source license](LICENSE). Game artwork and trademarks belong to their respective owners. This project is unofficial.
