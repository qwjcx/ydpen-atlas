#!/bin/sh
R=/home/ydpen/ydpen/data/rootfs_x
echo "== arch =="
uname -m
which c++filt strings readelf objdump
echo "== version string probes =="
for f in usr/lib/libcares.so.2.5.1 usr/lib/libev.so.4.0.0 usr/lib/libuwsc.so.3.3.5 usr/lib/libnanomsg.so.5.1.0 usr/lib/librtmp.so.1 usr/lib/libpsl.so.5.3.2 usr/lib/libidn2.so.0.3.7 usr/lib/libtasn1.so.6.6.1 usr/lib/libmbedtls.so.2.16.11 usr/lib/libmbedx509.so.2.16.11 usr/lib/libgnutlsxx.so.28.1.0 usr/lib/libnettle.so.8.4; do
  echo "-- $f"
  strings -a "$R/$f" | grep -a -E '(^|[^0-9])(1\.[0-9]{1,2}\.[0-9]{1,2}|4\.[0-9]{2}|2\.[0-9]{1,2}\.[0-9]{1,2}|3\.[0-9]+\.[0-9]+|0\.[0-9]+\.[0-9]+)([^0-9]|$)' | grep -a -i -E 'version|lib|ares|nanomsg|rtmp|uwsc|psl|ev |mbed|gnutls|idn|tasn|nettle|^[0-9]+\.[0-9]' | sort -u | head -n 12
done
echo "== raw short version literals =="
for f in usr/lib/libcares.so.2.5.1 usr/lib/libev.so.4.0.0 usr/lib/libnanomsg.so.5.1.0 usr/lib/librtmp.so.1 usr/lib/libuwsc.so.3.3.5 usr/lib/libpsl.so.5.3.2; do
  echo "-- $f"
  strings -a "$R/$f" | grep -a -E '^[0-9]+\.[0-9]+(\.[0-9]+)?(-[a-z]+)?$' | sort -u | head -n 8
done
echo "== mention scan (raw substring, excluding self) =="
cd "$R" || exit 1
for pat in libmbedtls libmbedcrypto libmbedx509 libevent libuwsc libsoup libnanomsg libgnutlsxx libgnutls.so libcares libev.so; do
  echo "-- $pat"
  grep -r -l -a "$pat" usr/bin usr/sbin usr/lib usr/libexec oem etc 2>/dev/null | grep -v -E 'lib(curl|gnutls|avformat|uwsc|event|soup|nanomsg|mbed|rtmp|cares|ev)\.so' | grep -v -E 'lib(gnutlsxx|gstrtmp|psl|idn2|tasn1|nettle|hogweed|ssl|crypto)\.so' | head -n 25
done
