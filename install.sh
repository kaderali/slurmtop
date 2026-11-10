#!/bin/sh

set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo "Fehler: Dieses Installationsscript muss als root ausgeführt werden." >&2
    exit 1
fi

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

install -m 0755 "$script_dir/slurmtop" /usr/local/bin/slurmtop

echo "slurmtop wurde nach /usr/local/bin/slurmtop installiert."
