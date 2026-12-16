echo '== ld.so.cache =='
wc -c /etc/ld.so.cache 2>&1
strings /etc/ld.so.cache | grep -E 'Yeah|libcpr|libuwsc|libmbedtls|libevent-2.1|libnanomsg|libsoup-2.4' | head -n 20
strings /etc/ld.so.cache | grep -c 'YoudaoDictPen' 
strings /etc/ld.so.cache | grep 'YoudaoDictPen' | head -n 5
echo '== miniapp env =='
tr '\000' '\n' < /proc/222/environ | grep -E 'LD_LIBRARY_PATH|LD_PRELOAD|SSL_CERT|CURL_CA|HOME|PATH=' | head -n 10
echo '== mount ns / etc =='
readlink /proc/222/exe
echo '== who maps libcpr =='
for f in /proc/[0-9]*/maps; do grep -q 'libcpr' $f 2>/dev/null && echo $f; done
echo '== kernel tls/crypto modules =='
grep -E '^(tls|cfg80211|mbedtls)' /proc/modules | head -n 5
