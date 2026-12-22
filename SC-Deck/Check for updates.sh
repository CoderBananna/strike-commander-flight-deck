#!/bin/bash
# Manual check from Steam Deck Desktop Mode. Steam can stay running.
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -I flight.py updates
