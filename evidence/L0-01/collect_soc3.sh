#!/bin/sh
# L0-01 DT top-level status read-only
echo '===== dt_top_status ====='
for d in /proc/device-tree/*; do if [ -f "$d/status" ]; then printf '%s | ' "$(basename $d)"; tr '\0' ' ' < "$d/status"; echo; fi; done | sort
echo '===== end ====='