#!/bin/sh
# Read-only device probe (Tier 1 recorded evidence). No writes on device.
A=/userdisk/secondary/miniapp/data/mini_app/pkg/8080212335092787/a
D=/userdisk/secondary/miniapp/data/mini_app/pkg/8080212335092787/data
echo '# device=miniapp-installed-tree read-only'
echo '# a/ file count:'; find $A -type f | wc -l
echo '# a/ bytes:'; du -sb $A | awk '{print $1}'
echo '# libs:'; ls -l $A/libs | awk 'NR>1{print $5, $9}'
echo '# libs sha256:'; sha256sum $A/libs/*.so
echo '# manifest:'; md5sum $A/manifest.json; sha256sum $A/manifest.json
echo '# data tree:'; find $D -type f | while read f; do stat -c '%s %n' "$f"; done
echo '# miniapp pid:'; pidof miniapp
echo '# maps textbook lines:'; grep -c textbook /proc/$(pidof miniapp)/maps 2>/dev/null || echo 0
echo '# md5 begin'
find $A -type f -print0 | sort -z | xargs -0 md5sum | sed "s#$A/##"
echo '# md5 end'
