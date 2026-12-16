#!/bin/sh
# L5-23 语文写作：复取预设 amr（不落盘任何成员）。
# 用法: fetch_amr.sh <源 amr 路径> [目标目录]
set -eu
SRC="${1:?usage: fetch_amr.sh <path-to-8001733817189797.amr> [dest_dir]}"
DEST_DIR="${2:-$PWD}"
mkdir -p "$DEST_DIR"
cp "$SRC" "$DEST_DIR/8001733817189797.amr"
cd "$DEST_DIR"
sha256sum 8001733817189797.amr | awk '{print $1}'
echo "expected sha256 d4a27b1bce3bdae376cc8faaf3238fa21c3bf7b0934ae5a99e7869810809a7e2"
echo "expected bytes 7254866"
