#!/usr/bin/env bash
# Execute to install, then source with --env in each development shell.
spicelabs_environment() {
    local repo_dir
    repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd) || return
    export SPICELABS_CLOUD_DIR="${SPICELABS_CLOUD_DIR:-$(dirname "$repo_dir")/.spicelabs-cloud}"
    export XDG_CACHE_HOME="$SPICELABS_CLOUD_DIR/cache"
    export XDG_DATA_HOME="$SPICELABS_CLOUD_DIR/data"
    export MPLBACKEND=Agg
    local prefix="$SPICELABS_CLOUD_DIR/ngspice"
    export PATH="$prefix/usr/bin:$PATH"
    export NGSPICE_LIBRARY_PATH="$prefix/usr/lib/x86_64-linux-gnu/libngspice.so.0"
    export SPICE_SCRIPTS="$prefix/scripts"
}

spicelabs_environment || exit 1
if [[ ${1:-} == --env ]]; then
    return 0 2>/dev/null || exit 0
fi

set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
. /etc/os-release
if [[ ${ID:-} != debian || ${VERSION_CODENAME:-} != trixie || $(dpkg --print-architecture) != amd64 ]]; then
    echo "Cloud setup targets Debian 13 amd64. See README.md for other systems." >&2
    exit 1
fi
command -v uv >/dev/null || { echo "Install uv or select a Cloud image with uv." >&2; exit 1; }

prefix="$SPICELABS_CLOUD_DIR/ngspice"
if [[ ! -x "$prefix/usr/bin/ngspice" || ! -r "$NGSPICE_LIBRARY_PATH" ||
      ! -r "$prefix/usr/share/ngspice/scripts/spinit" ]]; then
    apt_dir=$(mktemp -d)
    trap 'rm -rf -- "$apt_dir"' EXIT
    mkdir -p "$apt_dir/lists/partial" "$apt_dir/archives/partial"
    printf '%s\n' 'deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie main' > "$apt_dir/sources.list"
    apt_options=(
        -o "Dir::Etc::sourcelist=$apt_dir/sources.list"
        -o Dir::Etc::sourceparts=-
        -o "Dir::State::lists=$apt_dir/lists"
        -o "Dir::Cache::archives=$apt_dir/archives"
    )
    (
        cd "$apt_dir"
        apt-get "${apt_options[@]}" update
        apt-get "${apt_options[@]}" download ngspice libngspice0
        mkdir -p "$prefix"
        for package in ./*.deb; do
            dpkg-deb -x "$package" "$prefix"
        done
    )
fi

# Debian's init script points at the system copy of the bundled code models.
mkdir -p "$SPICE_SCRIPTS"
sed "s|/usr/lib/x86_64-linux-gnu/ngspice/|$prefix/usr/lib/x86_64-linux-gnu/ngspice/|g" \
    "$prefix/usr/share/ngspice/scripts/spinit" > "$SPICE_SCRIPTS/spinit"

uv sync --locked --all-packages
uv run --locked spicelab doctor
