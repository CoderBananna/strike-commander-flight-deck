#!/bin/sh
# Request the optional controller setup even with just one visible device.
set -eu
cd -- "$(dirname -- "$0")"
python3 -I -c 'from pathlib import Path; p=Path("Choose next launch"); p.open("xb").write(b"pick") if not p.exists() else None'
text='Launch Flight Deck through Steam. Use left or right to change the button layout, C to centre, then Enter to save.'
if command -v kdialog >/dev/null; then kdialog --msgbox "$text"; else echo "$text"; fi
