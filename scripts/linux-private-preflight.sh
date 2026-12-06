#!/usr/bin/env bash
# Synthetic cross-principal check for a disposable Linux evaluator.
set -euo pipefail

if [[ ${OSTYPE:-} != linux* || $(id -u) == 0 ]]; then
    printf '%s\n' 'Run as the non-root evaluator account on a disposable Linux worker.' >&2
    exit 2
fi

foreign_uid=$(id -u nobody)
[[ $foreign_uid != "$(id -u)" ]]
scope=$(mktemp -d /tmp/frontierbridge-private-probe.XXXXXXXX)
cleanup() {
    rm -f -- "$scope/private/marker"
    if [[ -d $scope/private ]]; then rmdir -- "$scope/private"; fi
    rmdir -- "$scope"
}
trap cleanup EXIT
chmod 0711 -- "$scope"
python - "$scope/private" <<'PY'
import stat
import sys
from pathlib import Path

from frontierbridge.private_storage import create_private_directory

target = Path(sys.argv[1])
create_private_directory(target)
assert stat.S_IMODE(target.stat().st_mode) == 0o700
marker = target / 'marker'
marker.write_text('synthetic permission probe', encoding='utf-8')
marker.chmod(0o644)
assert marker.read_text(encoding='utf-8') == 'synthetic permission probe'
PY

# First prove the foreign process starts and can traverse the public parent.
sudo -n -u nobody -- test -x "$scope"
sudo -n -u nobody -- sh -eu -c '
    test ! -x "$1"
    if cat "$1/marker" >/dev/null 2>&1; then
        exit 1
    fi
' sh "$scope/private"
printf '%s\n' 'Owner could read synthetic data and a different account was denied access.'
