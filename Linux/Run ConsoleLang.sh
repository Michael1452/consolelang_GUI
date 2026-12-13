#!/bin/sh
# May live in packaging/ or Linux/; both have ../source beside them.
set -eu
CONSOLELANG_SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
CONSOLELANG_SOURCE="$CONSOLELANG_SCRIPT_DIR/../source/consolelang_gui.py"
CONSOLELANG_RUNTIME=${CONSOLELANG_PYTHON:-python3}
if [ ! -f "$CONSOLELANG_SOURCE" ]; then
    printf '%s\n' 'Missing ../source/consolelang_gui.py. Keep the release folders together.' >&2
    exit 1
fi
if ! "$CONSOLELANG_RUNTIME" -c 'import sys,tkinter; assert sys.version_info >= (3,10); assert tkinter.TkVersion >= 8.6' >/dev/null 2>&1; then
    printf '%s\n' 'Python 3.10+ with Tk 8.6+ is required. On Debian/Ubuntu, install python3-tk for your Python version.' 'Set CONSOLELANG_PYTHON to a compatible Python executable if needed.' >&2
    exit 1
fi
cd "${HOME:?}"
exec "$CONSOLELANG_RUNTIME" "$CONSOLELANG_SOURCE" "$@"
