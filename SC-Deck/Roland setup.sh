#!/usr/bin/env bash
# This also works directly from the extracted kit, without a desktop shortcut.
set -eu
cd -- "$(dirname -- "$0")"
exec python3 -I roland_helper.py
