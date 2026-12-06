#!/usr/bin/env bash
# Run inside a dedicated Linux VM with cgroup v2 and a reviewed local Python image.
set -euo pipefail

image=${1:-}
if [[ ${OSTYPE:-} != linux* || ! $image =~ ^sha256:[0-9a-f]{64}$ ]]; then
    printf '%s\n' 'Usage on the dedicated Linux VM: bash scripts/container-preflight.sh sha256:IMAGE_ID' >&2
    exit 2
fi

docker_local() {
    env -i PATH="$PATH" DOCKER_CONFIG=/nonexistent timeout 25s docker --host unix:///var/run/docker.sock "$@"
}

[[ $(docker_local version --format '{{.Server.Os}}') == linux ]]
[[ $(docker_local image inspect --format '{{.Id}}' "$image") == "$image" ]]
name="frontierbridge-preflight-$(cat /proc/sys/kernel/random/uuid)"
cleanup() {
    local status=$?
    local remaining
    docker_local rm -f "$name" >/dev/null 2>&1 || true
    if ! remaining=$(docker_local ps -aq --filter "name=^/${name}$") || [[ -n $remaining ]]; then
        printf '%s\n' 'Container cleanup could not be confirmed' >&2
        exit 1
    fi
    printf '%s\n' 'Container cleanup confirmed'
    exit "$status"
}
trap cleanup EXIT

read -r -d '' probe <<'PY' || true
import errno
import os
from pathlib import Path

assert os.getuid() == 65532 and os.getgid() == 65532
assert set(os.listdir("/sys/class/net")) == {"lo"}, "container has a non-loopback interface"
assert not Path("/var/run/docker.sock").exists()
assert Path("/sys/fs/cgroup/memory.max").read_text().strip() == "134217728"
quota, period = map(int, Path("/sys/fs/cgroup/cpu.max").read_text().split())
assert quota * 2 == period
assert os.statvfs("/").f_flag & os.ST_RDONLY
try:
    os.open("/.frontierbridge-preflight", os.O_CREAT | os.O_WRONLY)
except OSError as error:
    assert error.errno in (errno.EROFS, errno.EACCES), error
else:
    raise AssertionError("root filesystem is writable")
path = Path("/tmp/frontierbridge-probe")
path.write_text("public fixture")
assert path.read_text() == "public fixture"
print("Verified loopback-only networking, CPU and RAM limits, unprivileged user, read-only root and writable tmpfs")
PY

docker_local create --name "$name" --pull=never --network=none --read-only \
    --cap-drop=ALL --security-opt=no-new-privileges=true --user=65532:65532 \
    --memory=128m --memory-swap=128m --cpus=0.5 --pids-limit=32 --log-driver=none \
    --tmpfs /tmp:rw,nosuid,nodev,noexec,size=8m,mode=1777 --entrypoint /usr/local/bin/python \
    "$image" -I -S -c "$probe" >/dev/null
[[ $(docker_local inspect --format '{{range .Mounts}}{{if ne .Type "tmpfs"}}{{.Type}}{{end}}{{end}}:{{.HostConfig.NetworkMode}}' "$name") == ':none' ]]
docker_local start --attach "$name"
[[ $(docker_local inspect --format '{{.State.ExitCode}}' "$name") == 0 ]]
