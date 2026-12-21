#!/bin/bash
# Optional integration for the existing Strike Commander app on SteamOS.
set -eu
cd -- "$(dirname -- "$0")"
if (( $# )); then
    exec python3 -I steam_setup.py "$@"
fi
if ! command -v kdialog >/dev/null || [[ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    printf 'Run bash Integrate.sh analogue, bash Integrate.sh digital or bash Integrate.sh remove.\nUse --art to request SteamGridDB artwork.\n'
    exit 0
fi
mode=$(kdialog --title 'Flight Deck / Steam integration' --menu 'Exit Steam first. Choose what to do with your Strike Commander library entry.' \
    analogue 'Launch Flight Deck with analogue controls' \
    digital 'Launch Flight Deck with digital controls' \
    remove 'Restore previous launch settings and remove managed artwork') || exit 0
options=()
if [[ "$mode" != remove ]] && kdialog --title 'Flight Deck / Library artwork' --yesno 'Use community art from SteamGridDB? This needs a personal API key. Choose No to keep the artwork from Steam.'; then
    options+=(--art)
fi
if result=$(python3 -I steam_setup.py "$mode" "${options[@]}" 2>&1); then
    if [[ -n "$result" ]]; then kdialog --title 'Flight Deck' --msgbox "$result"; fi
else
    kdialog --title 'Flight Deck' --error "$result"
    exit 1
fi
