#!/bin/sh
# Read-only probe: list + sha256 for /userdisk/uresource/localdict
# Replay on device: sh probe_ls_sha.sh  (pipe via ssh 'sh -s')
date '+%Y-%m-%dT%H:%M:%S%z'
cd /userdisk/uresource/localdict || exit 1
echo '==LS=='; ls -lan
echo '==SHA=='; sha256sum *
echo '==DONE=='
