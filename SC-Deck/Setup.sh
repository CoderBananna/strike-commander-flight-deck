#!/bin/bash
# Steam Deck Desktop Mode and other Linux desktops. Keep controller templates
# and the game on the same Steam client when --steam is supplied.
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
client=()
for ((i=1; i<=$#; i++)); do
    case "${!i}" in
        --steam) j=$((i+1)); client=(--steam "${!j}") ;;
        --steam=*) client=("${!i}") ;;
    esac
done
if ! result=$(python3 -I flight.py templates install "${client[@]}" 2>&1); then
    fail "Game files prepared. Controller templates need attention.
$result
See Read me.txt for manual installation."
fi
printf '%s\n' "$result"
chmod +x 'Flight Deck.sh' 'Manage Flight Deck.sh' 'Asset Studio.sh' 'Roland setup.sh'
# Use the same desktop link for a ZIP install as the Konsole installer.
python3 -I .flight-deck-manager.py --roland-desktop || echo 'For Roland files, run Roland setup.sh in this folder.'
# Optional and separate from game setup. Skip if both encoders work or
# the user declines. The same offer is available in Asset Studio later.
python3 -I exports.py --offer || printf '%s\n' 'You can retry media setup in Asset Studio.'
printf '%s\n' 'To uninstall later, run Manage Flight Deck.sh and choose Uninstall Flight Deck. You can keep a backup or delete the kit.'
printf '%s\n' 'Flight Deck uses its own non-Steam shortcut. Leave compatibility overrides off on that shortcut.'
if command -v kdialog >/dev/null && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    if ! kdialog --title 'Flight Deck' --yesno 'Add Flight Deck and Asset Studio to your Non-Steam library? This also restores the original game if an earlier setup connected it. Choose No for manual setup.'; then
        guide='In Steam, add Flight Deck.sh and Asset Studio.sh as non-Steam games.
Name the game Strike Commander - Flight Deck and launch it.
Leave forced compatibility off for this shortcut.

The regular Strike Commander entry runs the original
game without the Flight Deck fixes.'
        printf '%s\n' "$guide"
        kdialog --title 'Flight Deck / Manual setup' --msgbox "$guide" || true
        exit 0
    fi
    exec bash ./Integrate.sh "${client[@]}"
fi
printf '%s\n' 'Adding the Joystick shortcut. Run bash Integrate.sh digital for Keyboard.'
exec bash ./Integrate.sh analogue "${client[@]}"
