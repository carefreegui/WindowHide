<div align="center">

<img src="docs/icon.png" width="104" alt="WindowHide">

# WindowHide

**A "boss key" for Windows: tick a few windows, hit one hotkey, and they vanish
from the taskbar, Alt+Tab and the system tray.**

The programs keep running — downloads, playback, renders, nothing is interrupted.
Bring them back with the same hotkey, or a click on the tray icon.
No DLL injection, no global hooks, no synthetic input: only documented Win32 APIs.

[![platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011-0078d4)](#requirements)
[![python](https://img.shields.io/badge/python-3.10%2B-3776ab)](#quick-start)
[![license](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)

[Download](../../releases) · [中文说明](README.md)

</div>

![main window](docs/screenshot.png)

## Features

- **Hide properly, not minimize** — the window disappears from the taskbar button
  area *and* from Alt+Tab (`SW_HIDE` + `WS_EX_TOOLWINDOW`), and the program's tray
  icon is removed too (`Shell_NotifyIcon(NIM_DELETE)`).
- **Profiles** — bundle a set of rules into a named scene ("Work" / "Game") and
  switch with one click from the tray menu. Switching hides the windows of the new
  profile and releases the ones hidden by *other* profiles; windows you hid
  manually are never touched.
- **Never hides critical processes** — `dwm.exe`, the IME host
  (`TextInputHost.exe`), the UWP frame host and friends are protected by default
  (you can add your own). Hiding them would break your desktop or your keyboard.
- **Hides windows, not programs** — five browser windows open and you only want
  three of them gone? Tick exactly those three. Windows are hidden one `HWND` at a
  time, so the siblings of a multi-window Chromium/Electron process stay visible and
  usable. When only part of a program is hidden, its tray icon and its audio are
  left alone (both are per-process actions). Profiles stay per-program on purpose:
  switching a profile hides every window of the programs it matches.
- **Won't hang your desktop** — every cross-process window call runs on a worker
  thread, and windows owned by an unresponsive process are never touched
  (`IsHungAppWindow`). A stuck target can no longer freeze the UI.
- **Mute on hide** — mutes the target program through the system volume mixer,
  including its child processes (browsers play audio in a child process).
- **Any shortcut you like, including system-standard ones** — combos with
  Ctrl / Alt / Win are registered exclusively (they become yours system-wide).
  Combos without them (`Shift+Enter`, a bare `F8`) are *not* exclusive: they go
  through a low-level keyboard hook that only listens, so the original function
  still fires — `Shift+Enter` still inserts a newline *and* toggles hiding.
  The settings dialog says this the moment you press the keys instead of blocking
  you. Prefer rarely-used keys (`Shift+F8` over `Shift+Enter`) and it stays out of
  your way.
- **Mouse side buttons work as hotkeys** — bound through a low-level mouse hook and
  active **alongside** the keyboard combo. Whichever hand is free is the one that
  works; nothing to move first. The side button you bind is consumed by the tool, so
  it stops acting as browser back/forward; the other one keeps working normally.
- **Per-program audio policy** — the「声音」column decides, per program, whether it
  keeps playing audio while hidden (music player, background call) or follows the
  global "mute on hide" setting. Windows mixes audio **per process**, so two windows
  of one program cannot be muted independently; ticking this column keeps the sound
  for every window of that program.
- **Honest about failures** — if a window cannot be hidden (elevated process,
  exclusive-fullscreen game), you get a tray notification instead of silent
  "success". Nothing is left in a half-minimized, unreachable state.
- **Remembers state** — hidden windows survive a restart of the tool: they are
  never orphaned in "invisible with no way back".

## Requirements

- Windows 10 / 11 (64-bit)
- Python 3.10+ with `PySide6>=6.5` (see `requirements.txt`)
- If the target runs **as administrator**, WindowHide must run elevated too —
  otherwise UIPI silently blocks every window operation. There is a
  "Restart as administrator" item in the tray menu.

## Quick start

```bat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
run.bat
```

`run.bat` looks for an interpreter in this order: local `.venv` → `pythonw.exe` on
`PATH` → `pyw -3`, and **verifies that the candidate can actually
`import PySide6`** — `pythonw` fails silently otherwise.

Then:

1. Tick the windows you want to manage in the list (search / type filter available)
2. Press "隐藏勾选" (Hide selected) — they move to the background
3. Press the global hotkey (default `Ctrl+Alt+H`) or single-click the tray icon to
   bring them back

Ticking is per **window**: for a program with several open windows, only the ticked
ones are hidden (double-clicking a row toggles that single window). The hotkey and
the tray click act on the ticked windows; profile rules are only used when nothing
is ticked.

The「声音」(sound) column is per **program**: ticked means the program keeps playing
audio while hidden; unticked means it follows "mute on hide". Changes apply
immediately to programs that are already hidden.

A keyboard combo and a **mouse side button** can be bound at the same time and both
work: left cell takes the keyboard combo, the right cell takes the side button
(press `Delete` to clear).

## Configuration

`%APPDATA%\WindowHide\config.json`, format version **2**:

```jsonc
{
  "version": 2,
  "active_profile": "Work",
  "profiles": [
    {"name": "Work", "mute_mode": "always",
     "rules": [{"process": "Steam.exe", "window_class": "", "title_regex": "", "label": "Steam"}]},
    {"name": "Game", "mute_mode": "never", "rules": []}
  ],
  "protected_processes": ["SomeMonitoringAgent.exe"],
  "keep_audio_processes": ["lx-music-desktop.exe"]
}
```

`mute_mode` is one of `inherit` (follow the global "mute on hide"), `always` or
`never`. The old boolean `mute` is still read: `true` → `always`, `false` →
`inherit`.

A v1 config (flat `targets`) is upgraded automatically on start, and the original
file is kept as `config.v1.bak.json`.

## Known limits

- **Exclusive-fullscreen games** cannot be hidden by a non-injecting tool: the game
  keeps presenting frames via DXGI regardless of `WS_VISIBLE`. The default is to
  report "could not hide" instead of minimizing (minimizing can leave some engines
  in a state they never recover from). Setting the game to *borderless windowed*
  makes everything work.
- **A browser playing a video in fullscreen** is *not* affected by the above: it
  is hidden the normal way (`SW_HIDE`). The empty-region technique is deliberately
  not used there — Chromium's compositor ignores the window region and would paint
  the whole screen white.
- Tray icons registered by GUID (some Electron apps) cannot be removed from outside
  the process; the window itself is still hidden.
- Windows owned by an unresponsive process are skipped on purpose.

## Development

```bash
.venv\Scripts\python tests\logic_test.py     # pure logic, runs in CI
.venv\Scripts\python tests\profile_test.py   # profiles / protection / auto-apply
```

Most other tests need a real interactive desktop session and are therefore not part
of CI. Design notes (why the taskbar entry disappears, why fullscreen games are
special, how UIPI bit us, …) are in [docs/DESIGN.md](docs/DESIGN.md) (Chinese).

## License

[MIT](LICENSE)
