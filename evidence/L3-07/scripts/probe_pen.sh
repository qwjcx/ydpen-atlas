#!/bin/sh
# probe_pen.sh -- READ-ONLY runtime probe of network libraries on the pen.
# Run from PC: ssh ... 'sh -s' < probe_pen.sh   (never inline commands with | or quotes)
echo "== uname =="
uname -a
echo "== sha256 (snapshot cross-check) =="
sha256sum /usr/lib/libcurl.so.4.7.0 /usr/lib/libcpr.so /usr/lib/libssl.so.1.1 /usr/lib/libcrypto.so.1.1 2>&1
sha256sum /usr/lib/libmbedtls.so.2.16.11 /usr/lib/libmbedcrypto.so.2.16.11 /usr/lib/libmbedx509.so.2.16.11 /usr/lib/libcares.so.2.5.1 2>&1
sha256sum /usr/lib/libevent-2.1.so.7.0.1 /usr/lib/libev.so.4.0.0 /usr/lib/libgnutls.so.30.30.0 /usr/lib/libuwsc.so.3.3.5 2>&1
sha256sum /usr/lib/libsoup-2.4.so.1.11.1 /usr/lib/librtmp.so.1 /usr/lib/libnanomsg.so.5.1.0 /oem/YoudaoDictPen/output/libs/libcpr.so 2>&1
echo "== resolved symlinks =="
for f in /usr/lib/libcurl.so /usr/lib/libcurl.so.4 /usr/lib/libssl.so /usr/lib/libcrypto.so /usr/lib/libmbedtls.so /usr/lib/libmbedtls.so.12 /usr/lib/libmbedcrypto.so /usr/lib/libmbedcrypto.so.3 /usr/lib/libmbedx509.so /usr/lib/libmbedx509.so.0 /usr/lib/libcares.so.2 /usr/lib/libevent.so /usr/lib/libevent-2.1.so.7 /usr/lib/libev.so.4 /usr/lib/libuwsc.so /usr/lib/libgnutls.so.30; do
  echo "$f -> $(readlink -f $f 2>/dev/null)"
done
echo "== processes mapping network libs =="
for f in /proc/[0-9]*/maps; do
  pid=${f#/proc/}
  pid=${pid%/maps}
  hits=$(grep -E 'lib(curl|cpr|ssl|crypto|mbedtls|mbedcrypto|mbedx509|gnutls|cares|event|uwsc|soup|rtmp|nanomsg|ev)\.so' "$f" 2>/dev/null | awk '{print $6}' | sort -u | tr '\n' ',' )
  if [ -n "$hits" ]; then
    echo "$pid|$(cat /proc/$pid/comm 2>/dev/null)|$hits"
  fi
done
echo "== socket table summary =="
for f in /proc/net/tcp /proc/net/tcp6 /proc/net/udp /proc/net/udp6; do
  n=$(tail -n +2 "$f" 2>/dev/null | wc -l)
  st=$(tail -n +2 "$f" 2>/dev/null | awk '{print $4}' | sort | uniq -c | tr '\n' ' ')
  echo "$f total=$n states=$st"
done
echo "== ssl store =="
echo "certs_entries=$(ls /etc/ssl/certs 2>/dev/null | wc -l)"
ls -l /etc/ssl/certs/ca-certificates.crt /etc/ssl/cert.pem /etc/ssl/openssl.cnf 2>&1
echo "== openssl.cnf head =="
head -n 40 /etc/ssl/openssl.cnf 2>&1
