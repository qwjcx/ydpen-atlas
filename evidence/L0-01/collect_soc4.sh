#!/bin/sh
# L0-01 DT compatible map read-only (depth 1-3)
echo '===== dt_compat ====='
for f in /proc/device-tree/*/compatible /proc/device-tree/*/*/compatible /proc/device-tree/*/*/*/compatible; do [ -f "$f" ] && printf '%s | ' "${f#/proc/device-tree/}" && tr '\0' ' ' < "$f" && echo; done | sort
echo '===== end ====='