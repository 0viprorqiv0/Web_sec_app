set -eu
install -d -o postgres -m 700 /run/tls
for file in ca cert key; do
    install -o postgres -m 600 /cert/$file.pem /run/tls/$file.pem
done
exec docker-entrypoint.sh postgres -c ssl=on -c ssl_cert_file=/run/tls/cert.pem \
    -c ssl_key_file=/run/tls/key.pem -c ssl_ca_file=/run/tls/ca.pem \
    -c hba_file=/config/pg_hba.conf
