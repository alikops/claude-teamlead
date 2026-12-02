#!/usr/bin/env bash
# Thin wrapper: run the leak guard against this repository.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 "$root/plugins/teamlead/scripts/check_leaks.py" --root "$root" "$@"
