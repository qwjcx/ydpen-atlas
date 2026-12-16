#!/bin/sh
# 只读探针 3：miniapp 进程已加载的 app 级 JSAPI/业务库（只取路径名，不取内存内容）
for p in $(pidof miniapp 2>/dev/null); do
  echo "pid=$p"
  echo "== uptime/load"
  uptime 2>/dev/null
  echo "== maps unique libs under mini_app pkg (app-level .so)"
  awk '{print $6}' /proc/$p/maps 2>/dev/null | grep '/mini_app/pkg/' | sort -u
  echo "== maps record lines (paths only)"
  awk '{print $6}' /proc/$p/maps 2>/dev/null | grep -i 'record' | sort -u
  echo "== maps summary count"
  awk '{print $6}' /proc/$p/maps 2>/dev/null | grep -c '/' 
  echo "== process cmdline"
  tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null; echo
done
echo '== done'
