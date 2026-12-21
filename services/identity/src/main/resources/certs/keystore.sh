rm -f server.p12
rm -f server.keystore
: "${TLS_KEYSTORE_PASSWORD:?TLS_KEYSTORE_PASSWORD is required}"
openssl pkcs12 -export -in server.crt -inkey server.key -out server.p12 -name identity -passout env:TLS_KEYSTORE_PASSWORD
keytool -importkeystore -deststorepass:env TLS_KEYSTORE_PASSWORD -destkeypass:env TLS_KEYSTORE_PASSWORD -destkeystore server.keystore -srckeystore server.p12 -srcstoretype PKCS12 -srcstorepass:env TLS_KEYSTORE_PASSWORD -alias identity
