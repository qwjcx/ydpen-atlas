cd /home/ydpen/ydpen/data/rootfs_x || exit 1
echo '== jsapi export resource strings =='
for f in etc/miniapp/jsapis/libjsapi_export_core.so etc/miniapp/jsapis/libjsapi_export.so oem/secondary/etc/miniapp/jsapis/libjsapi_export.so; do echo "-- $f $(wc -c < $f 2>/dev/null)"; strings -n 4 "$f" 2>/dev/null | grep -iE 'resource|sound(player|record)|localdict' | sort -u | head -25; done
echo '== end =='