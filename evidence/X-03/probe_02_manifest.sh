#!/bin/sh
# X-03 read-only live manifest: /userdisk/uresource all regular files
echo '# path	size	mtime_epoch	mode	owner	sha256'
find /userdisk/uresource -type f | LC_ALL=C sort | while IFS= read -r f; do
  set -- $(stat -c '%s %Y %a %U' "$f")
  h=$(sha256sum "$f" | cut -d' ' -f1)
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$f" "$1" "$2" "$3" "$4" "$h"
done