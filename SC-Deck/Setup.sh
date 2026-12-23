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
chmod +x 'Flight Deck.sh'
printf '%s\n' 'Flight Deck uses its own non-Steam shortcut. Leave compatibility overrides off on that shortcut.'
if command -v kdialog >/dev/null && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    if ! kdialog --title 'Flight Deck' --yesno 'Add Strike Commander - Flight Deck to your Non-Steam library? This also restores the original game if an earlier setup connected it. Choose No for manual setup.'; then
        printf '%s\n' 'For manual setup, add Flight Deck.sh as a non-Steam game. See START HERE.txt.'
        exit 0
    fi
    exec bash ./Integrate.sh
fi
printf '%s\n' 'Adding the Joystick shortcut. Run bash Integrate.sh digital for Keyboard.'
exec bash ./Integrate.sh analogue
