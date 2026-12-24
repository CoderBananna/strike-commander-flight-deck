#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -I ./.flight-deck-manager.py --play
