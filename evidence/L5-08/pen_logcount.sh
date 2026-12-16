#!/bin/sh
echo "=== LOGCOUNT_START ==="
for f in /userdata/applog/YD_PEN_APP.log.*; do
  [ -f "$f" ] || continue
  a=$(grep -c 'youdao-im===pageShowing' "$f" 2>/dev/null)
  b=$(grep -c 'youdao-im===pageHidden' "$f" 2>/dev/null)
  c=$(grep -c 'youdao-im===apolloIndex===pageShowing' "$f" 2>/dev/null)
  d=$(grep -c 'im===editClosed===called' "$f" 2>/dev/null)
  e=$(grep -c '8001666679481944' "$f" 2>/dev/null)
  echo "$f size=$(wc -c < "$f") pageShowing=$a pageHidden=$b apolloShow=$c editClosed=$d appid=$e"
done
echo "=== LOGCOUNT_END ==="
