#!/bin/sh
cd "$(dirname "$0")" || exit 1
python3 scripts/zzai.py setup
code=$?
printf '\nPress Enter to close. '
read -r answer
exit "$code"
