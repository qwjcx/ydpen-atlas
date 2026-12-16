#!/bin/sh
echo "=== P5_START ==="
for id in 8001670042434355 8001670668055425 8080222437664451 8080252464522508; do
  echo "-- id=$id"
  for base in /userdisk/secondary/miniapp/data/mini_app/pkg /userdata/miniapp/data/mini_app/pkg /userdisk/miniapp/recovery/data/mini_app/pkg; do
    d="$base/$id"
    if [ -d "$d" ]; then
      echo "found $d"
      sub=$(ls "$d" | head -1)
      echo "sub=$sub"
      head -c 90 "$d/$sub/manifest.json" 2>/dev/null; echo
    fi
  done
done
echo "=== P5_END ==="
