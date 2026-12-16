P=/userdisk/secondary/miniapp/data/mini_app/pkg
echo '=== app totals (KB)'; for d in $P/*; do n=$(basename $d); echo "$n|$(du -sk $d | cut -f1)"; done
echo '=== active dir entries (KB)'; for d in $P/*; do n=$(basename $d); for v in a b; do if [ -d $d/$v ]; then echo "## $n/$v"; du -sk $d/$v/* 2>/dev/null | sed "s|$d/$v/||"; fi; done; done
echo '=== libs'; for d in $P/*; do n=$(basename $d); for v in a b; do if [ -d $d/$v/libs ]; then ls -l $d/$v/libs | awk -v n=$n -v v=$v 'NR>1{print n"|"v"|"$5"|"$9}'; fi; done; done
echo '=== ext counts per app'; for d in $P/*; do n=$(basename $d); for v in a b; do if [ -d $d/$v ]; then find $d/$v -type f | sed 's/.*\.//' | sort | uniq -c | awk -v n=$n '{printf "%s|%s|%s\n", n, $2, $1}'; fi; done; done