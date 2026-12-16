#!/bin/sh
# L0-01 upper-layer JS API surface (read-only strings from libjsapi_export_core.so)
SO=/etc/miniapp/jsapis/libjsapi_export_core.so
echo '===== sha256 ====='
sha256sum $SO 2>/dev/null | cut -d' ' -f1
echo '===== classes (vtable symbols) ====='
grep -aoE '_ZTV[0-9]+JS[A-Za-z]+Proxy' $SO | sed 's/^_ZTV[0-9]*//' | sort -u
echo '===== classes (plain strings, superset) ====='
grep -aoE 'JS[A-Za-z0-9_]+Proxy' $SO | grep -vE '^JS[0-9_]+' | sort -u
echo '===== methods per class (JQFunctionCallbackInfo symbols) ====='
for c in $(grep -aoE '_ZTV[0-9]+JS[A-Za-z]+Proxy' $SO | sed 's/^_ZTV[0-9]*//' | sort -u); do echo "-- $c"; grep -aoE "_ZN[0-9]+${c}[0-9]+[A-Za-z0-9_]+ER22JQFunctionCallbackInfo" $SO | sed -E "s/^_ZN[0-9]+${c}[0-9]+//; s/ER22JQFunctionCallbackInfo$//" | sort -u | tr '\n' ' '; echo; done
echo '===== end ====='