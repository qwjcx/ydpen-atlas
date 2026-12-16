echo "== ssl inventory on device =="
sha256sum /etc/ssl/certs/ca-certificates.crt /etc/ssl/openssl.cnf
wc -c /etc/ssl/certs/ca-certificates.crt /etc/ssl/openssl.cnf
echo "certs_dir_entries=$(ls /etc/ssl/certs | wc -l)"
echo "certs_dir_files=$(find /etc/ssl/certs -maxdepth 1 -type f | wc -l)"
echo "certs_dir_links=$(find /etc/ssl/certs -maxdepth 1 -type l | wc -l)"
echo "ca_bundle_certs=$(grep -c 'BEGIN CERTIFICATE' /etc/ssl/certs/ca-certificates.crt)"
echo "openssl_cnf_custom_hits:"
grep -n -E 'openssl_conf|ssl_conf|oid_section|providers|engines|CAfile|CApath|default_ca' /etc/ssl/openssl.cnf | head -n 20
