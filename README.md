# ConsoleLang 1.1.0 — Windows, Linux and macOS

This folder contains the corrected shared Python program, source launchers for
all three systems, a rebuilt Apple Silicon Mac app, tests and native build scripts.

## Start here

- **macOS:** double-click `macOS/consolelang_gui.app`. Python and Tcl/Tk are bundled.
  Choose the folder where you want commands to operate when asked.
- **Windows:** install Python 3.10+ with Tcl/Tk, then double-click
  `Windows/Run ConsoleLang.cmd`.
- **Linux:** use Python 3.10+ with Tkinter/Tk 8.6+, then run
  `./Linux/Run\ ConsoleLang.sh` in a terminal. Some file managers also allow
  running the executable launcher directly.

The Windows and Linux versions use the same corrected source as the Mac app.
As requested, new standalone Windows/Linux executables are not included;
`packaging/` contains instructions and scripts to build them on those systems.
Keep the release's folders together so the source launchers can find `source/`.

## What is included

- `source/consolelang_gui.py`: updated user interface and program entry point.
- `source/consolelang_core.py`: parser, local operations, archive extraction and settings.
- `source/consolelang_platform.py`: Windows/macOS/Linux command adapters and downloads.
- `macOS/`: rebuilt version 1.1.0 app and optional Python-source launcher.
- `Windows/`, `Linux/`: source launchers.
- `packaging/`: build scripts, pinned build dependencies and icon.
- `tests/`: regression checks for the core, GUI, platform adapters and packaging.
- `Originals/`: your untouched original Python code, previous files and executables.
  Old binaries here are preserved for reference and still contain their original bugs.

The program is split into three source modules to keep the same fixes in all
platform versions. Run `python source/consolelang_gui.py` to start the updated
source directly. The untouched original is `Originals/consolelang_GUI-original.py`.

## Fixes in this version

The font picker now enumerates installed fonts, offers a live preview, and falls
back to an installed family if a saved font is missing. Sidebar, prompt, dialogs,
tooltips and previews also use available fonts. Appearance uses painted color
swatches and readable hex values; invalid font sizes do not overwrite settings.

Commands cannot overlap through repeated Enter presses. Worker failures return
an error and restore the controls. Long lines and console history are bounded
to avoid expensive Tk layout. Closing while a command runs waits for completion.
Deleted working folders produce a recovery hint instead of a callback crash.

Quoted Windows paths, spaces, Unicode, literal `-a` values and argument counts
are handled consistently. Use `--` before literal arguments beginning with `-`,
or quote those values. For example, `echo "-a"` prints `-a`.

Listing/search no longer constructs Windows shell commands from input. Native
process return codes, missing tools, timeouts and encodings are reported properly.
Windows sleep/lock use typed OS calls. Where modern macOS lacks the old lock
utility, the app gives the system keyboard shortcut instead of reporting success.

Archive paths and links are validated before extraction; archives cannot escape
the chosen directory or overwrite themselves. Safe TAR executable permissions
are retained. Symlink deletion removes the link, not its target. Download names,
incomplete transfers, existing destinations and filesystems without hard links
are handled explicitly. Large file output is bounded for display.

## Settings and existing passwords

Settings are written atomically in a writable per-user location:

- macOS: `~/Library/Application Support/consolelang_gui/consolelang.json`
- Windows: `%LOCALAPPDATA%\consolelang_gui\consolelang.json`
- Linux: `$XDG_CONFIG_HOME/consolelang_gui/consolelang.json`, or
  `~/.config/consolelang_gui/consolelang.json` if XDG_CONFIG_HOME is unset.

The existing Mac app's settings location is retained. Valid adjacent legacy
settings are migrated when the new per-user settings file does not yet exist.
Malformed settings or password records give an error and are not silently reset.
Settings-write failures are visible and do not falsely report a saved password.
The original command confirmation and session flags remain available.

## Build and verify

See `packaging/README.md` for the Windows, Linux and macOS build steps.
Builds must run on their target OS. The supplied Mac app is arm64 and locally
ad-hoc signed; it is not an Intel build or a notarized public distribution.

Run the regression suite from this folder:

```sh
python -m unittest discover -s tests -v
```

The suite passed on this Mac, including actual Tk 9 widgets, temporary files,
and mocked Windows/Linux OS calls. GUI checks skip if no display is available.
No destructive command, shutdown, sleep, screen lock or process kill was executed
in testing. Windows/Linux native GUI testing was not performed on this Mac.
Interactive visual inspection was unavailable; Mac GUI checks use actual Tk
widget state, font enumeration and isolated settings.

`verification.json` records test results and source hashes. The Mac build manifest
records runtime versions and the exact source used to build the app.
