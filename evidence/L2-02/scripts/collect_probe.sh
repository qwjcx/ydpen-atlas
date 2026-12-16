#!/bin/sh
# collect_probe.sh - read-only live corroboration for L2-02 (guardian_run model).
# Run on the pen: ssh <pen> 'sh -s' < evidence/L2-02/scripts/collect_probe.sh
# Prints only guardian_run rows and safe /proc fields; no SN, hostname, MAC or IP.
echo "### META"
echo "date: $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "uptime: $(cat /proc/uptime)"
echo "kernel: $(uname -r) $(uname -m)"
echo "### BINARY"
ls -l /usr/bin/guardian_run
sha256sum /usr/bin/guardian_run
echo "### GUARDIAN_PS"
ps -eo pid,ppid,user,stat,args 2>/dev/null | grep 'guardian_run' | grep -v grep
echo "### GUARDIAN_COUNT"
ps -eo args 2>/dev/null | grep '/usr/bin/guardian_run' | grep -v grep | wc -l
echo "### GUARDIAN_PROC_STATUS"
for p in $(pidof guardian_run 2>/dev/null); do
  echo "--- pid $p"
  grep -E '^(Name|State|PPid|Uid|Gid|Threads|CapEff|NoNewPrivs):' /proc/$p/status 2>/dev/null
  echo "fd0=$(readlink /proc/$p/fd/0) fd1=$(readlink /proc/$p/fd/1) fd2=$(readlink /proc/$p/fd/2)"
done
echo "### GUARDIANS_WITH_CHILDREN"
ps -eo pid,ppid,args 2>/dev/null | awk '$2>0 {print}' | grep -E 'guardian_run' | grep -v grep | wc -l
echo "### END"
