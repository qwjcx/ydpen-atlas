#!/bin/sh
# Restore the Tier 0 raw material (preset .amr + extracted pkg) OUTSIDE the evidence directory.
# Required env: SERVER SSH_PORT SSH_KEY  (optional: SSH_USER default ydpen, PKG_RAW target dir)
# Example: SERVER=<server-host> SSH_PORT=<port> SSH_KEY=<ssh-key> sh fetch_amr.sh
set -e
: "${SERVER:?}"; : "${SSH_PORT:?}"; : "${SSH_KEY:?}"
USER_=${SSH_USER:-ydpen}
REMOTE=${REMOTE_AMR:-ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212335092787.amr}
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${PKG_RAW:-$HERE/../../../vault_evidence_raw/L5-28/raw}
mkdir -p "$OUT"
scp -i "$SSH_KEY" -o StrictHostKeyChecking=no -P "$SSH_PORT" "$USER_@$SERVER:$REMOTE" "$OUT/8080212335092787.amr"
python3 -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$OUT/8080212335092787.amr" "$OUT/pkg"
echo "raw restored to $OUT (Tier 0, do not commit)"
