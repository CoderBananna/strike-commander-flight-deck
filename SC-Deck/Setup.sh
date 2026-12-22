#!/bin/bash
# For Steam Deck Desktop Mode. Copy only the nine named templates.
set -eu
cd -- "$(dirname -- "$0")"
fail() {
    printf '%s\n' "$1" >&2
    if command -v kdialog >/dev/null && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
        kdialog --title 'Flight Deck setup' --error "$1" || true
    fi
    exit 1
}
command -v python3 >/dev/null || fail 'Python 3 is unavailable. See Read me.txt to prepare the folder on Windows instead.'
if command -v pgrep >/dev/null && pgrep -x steam >/dev/null 2>&1; then
    fail 'Exit Steam completely, then run Setup.sh again. This lets Steam find the new controller templates on restart.'
fi
if ! details=$(python3 -I flight.py setup "$@" 2>&1); then
    fail "$details"
fi
printf '%s\n' "$details"
if ! result=$(python3 -I flight.py templates install 2>&1); then
    fail "Game files prepared. Controller templates need attention.
$result
See Read me.txt for manual installation."
fi
printf '%s\n' "$result"
line=$(python3 -I -c 'import pathlib,shlex; print("python3 -I "+shlex.quote(str(pathlib.Path("flight.py").resolve()))+" play %command%")')
printf '%s\n' "$line" > 'Steam launch option.txt'
printf '\nRun bash Integrate.sh for automatic setup or use this manual Steam launch option.\n%s\n\nSelect Strike Commander - Controller to Joystick or Strike Commander - Controller to Keyboard in Controller Settings > Templates.\n' "$line"
if command -v kdialog >/dev/null && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    if kdialog --title 'Flight Deck' --yesno 'Connect Flight Deck to your existing Strike Commander entry now? Choose No for manual setup.'; then
        exec bash ./Integrate.sh
    fi
    kdialog --title 'Manual setup' --inputbox 'Copy this line into Strike Commander > Properties > General > Launch Options.
Choose a Strike Commander template in Controller Settings, then press Play.
The line is also saved in Steam launch option.txt.' "$line" >/dev/null || true
fi
