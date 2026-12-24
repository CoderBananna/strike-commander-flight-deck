#!/bin/bash
# Optional integration for the separate Flight Deck shortcut on SteamOS.
set -eu
cd -- "$(dirname -- "$0")"
# Setup may pass the chosen Steam directory before the player picks a mode.
# When the caller already specified a mode, keep the command-line behaviour.
if (( $# )) && [[ "$1" != --steam* ]]; then
    exec python3 -I steam_setup.py "$@"
fi
if ! command -v kdialog >/dev/null || [[ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    printf 'Run bash Integrate.sh analogue, bash Integrate.sh digital or bash Integrate.sh remove.\nUse --art to request SteamGridDB artwork.\n'
    exit 0
fi
mode=$(kdialog --title 'Flight Deck / Steam integration' --menu 'Choose a layout for Strike Commander - Flight Deck. Asset Studio gets a separate shortcut for browser tools.' \
    analogue 'Controller to Joystick - proportional steering' \
    digital 'Controller to Keyboard - arrow keys' \
    remove 'Remove both shortcuts and managed artwork') || exit 0
options=("$@")
if [[ "$mode" != remove ]] && kdialog --title 'Flight Deck / Library artwork' --yesno 'Use community art from SteamGridDB? This needs a personal API key. Choose No for the included Flight Deck artwork.'; then
    options+=(--art)
fi
if result=$(python3 -I steam_setup.py "$mode" "${options[@]}" 2>&1); then
    if [[ -n "$result" ]]; then kdialog --title 'Flight Deck' --msgbox "$result"; fi
else
    kdialog --title 'Flight Deck' --error "$result"
    exit 1
fi
