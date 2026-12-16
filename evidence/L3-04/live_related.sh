echo '== related maps: libYoudaoStitch/librknnrt/libopencc in engine-using processes'
LIBS='libYoudaoStitch\.so|librknnrt\.so|libopencc\.so'
for m in /proc/[0-9]*/maps; do
  if grep -qE "$LIBS" "$m" 2>/dev/null; then
    pid=${m#/proc/}; pid=${pid%/maps}
    comm=$(cat /proc/$pid/comm 2>/dev/null)
    exe=$(readlink /proc/$pid/exe 2>/dev/null)
    echo "== PROCESS pid=$pid comm=$comm exe=$exe"
    grep -E "$LIBS" "$m" | awk '{print $2, $6}' | sort -u
  fi
done
