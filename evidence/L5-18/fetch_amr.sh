#!/bin/sh
# Fetch the preset .amr 8001699004677776 (AI拍照) from the server-side rootfs_x unpack tree (READ-ONLY)
# and extract it to raw/pkg. Nothing on the server or the pen is modified.
# usage: SERVER=<server-host> SSH_PORT=<port> SSH_KEY=<key-file> sh fetch_amr.sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
SERVER=${SERVER:-<server-host>}
SSH_PORT=${SSH_PORT:-<port>}
SSH_KEY=${SSH_KEY:-<ssh-key>}
AMR_REL=/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001699004677776.amr
mkdir -p "$HERE/raw/pkg"
ssh -i "$SSH_KEY" -p "$SSH_PORT" -o BatchMode=yes ydpen@"$SERVER" "base64 $AMR_REL" | base64 -d > "$HERE/raw/8001699004677776.amr"
sha256sum "$HERE/raw/8001699004677776.amr"
python3 - "$HERE" <<'PY'
import sys, zipfile, os
here = sys.argv[1]
z = zipfile.ZipFile(os.path.join(here, 'raw', '8001699004677776.amr'))
z.extractall(os.path.join(here, 'raw', 'pkg'))
print('extracted', len(z.namelist()), 'members -> raw/pkg')
PY
