#!/bin/sh
# Fetch preset .amr 8080212680903142 (英语写作) from the server-side rootfs_x unpack tree (READ-ONLY)
# and extract it to the private vault raw dir. Nothing on the server or the pen is modified.
# usage: SERVER=<server-host> SSH_PORT=<port> SSH_KEY=<key-file> sh fetch_amr.sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
SERVER=${SERVER:-<server-host>}
SSH_PORT=${SSH_PORT:-<port>}
SSH_KEY=${SSH_KEY:-<ssh-key>}
AMR_REL=/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212680903142.amr
RAW=${RAW:-$HERE/../../../vault_evidence_raw/L5-29/raw}
mkdir -p "$RAW/pkg"
ssh -i "$SSH_KEY" -p "$SSH_PORT" -o BatchMode=yes ydpen@"$SERVER" "base64 $AMR_REL" | base64 -d > "$RAW/8080212680903142.amr"
sha256sum "$RAW/8080212680903142.amr"
python3 - "$RAW" <<'PY'
import sys, zipfile, os
raw = sys.argv[1]
zipfile.ZipFile(os.path.join(raw, '8080212680903142.amr')).extractall(os.path.join(raw, 'pkg'))
print('extracted to raw/pkg')
PY
