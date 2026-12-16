# live_libs.sh - read-only: map engine libs to processes via /proc/*/maps
echo "== uname: $(uname -srm)"
echo "== uptime: $(cat /proc/uptime)"
LIBS='libyocr\.so|libytts\.so|libyasr2\.so|libmini-nmt\.so|libqwen2translate\.so|libmini-llm\.so|libvhumanoffline\.so|libfuzzy_search\.so'
n=0
for m in /proc/[0-9]*/maps; do
  if grep -qE "$LIBS" "$m" 2>/dev/null; then
    pid=${m#/proc/}; pid=${pid%/maps}
    comm=$(cat /proc/$pid/comm 2>/dev/null)
    exe=$(readlink /proc/$pid/exe 2>/dev/null)
    echo "== PROCESS pid=$pid comm=$comm exe=$exe"
    grep -E "$LIBS" "$m" | awk '{print $1, $2, $6}' | sort -u
    n=$((n+1))
  fi
done
echo "== processes_with_engine_maps=$n"