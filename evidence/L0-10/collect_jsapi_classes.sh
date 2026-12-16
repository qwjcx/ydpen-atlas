#!/bin/sh
# Usage: sh collect_jsapi_classes.sh <rootfs_x_dir>
# Read-only: lists Proxy class names appearing in demangled dynamic symbols of the two JSAPI libs.
# Counts are symbol mentions, NOT method counts.
ROOT="${1:?usage: collect_jsapi_classes.sh <rootfs_x_dir>}"
for lib in etc/miniapp/jsapis/libjsapi_export_core.so oem/secondary/etc/miniapp/jsapis/libjsapi_export.so; do
  echo "## $lib"
  nm -D --defined-only "$ROOT/$lib" 2>/dev/null | awk '{print $3}' | c++filt | grep -oE '[A-Za-z_][A-Za-z0-9_]*Proxy' | sort | uniq -c | sort -k2
done
