#!/bin/sh
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
CERT_DIR="$SCRIPT_DIR/certs"
KEYSTORE_ENV_FILE="$CERT_DIR/keystore.env"

mkdir -p "$CERT_DIR"
umask 077
CA_CONFIG="$CERT_DIR/ca.cnf"
printf '[req]\ndistinguished_name=dn\nprompt=no\n[dn]\nCN=crAPI Local Development CA\n' > "$CA_CONFIG"

if [ -z "${TLS_KEYSTORE_PASSWORD:-}" ]; then
  if [ -f "$KEYSTORE_ENV_FILE" ]; then
    . "$KEYSTORE_ENV_FILE"
  else
    TLS_KEYSTORE_PASSWORD="$(openssl rand -hex 32)"
  fi
fi
export TLS_KEYSTORE_PASSWORD

openssl req -x509 -newkey rsa:4096 -sha256 -days 3650 -nodes \
  -keyout "$CERT_DIR/ca.key" \
  -out "$CERT_DIR/ca.crt" \
  -subj "/CN=crAPI Local Development CA" \
  -config "$CA_CONFIG" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign"
rm "$CA_CONFIG"

create_certificate() {
  name="$1"
  subject_alt_names="$2"
  output_dir="$CERT_DIR/$name"
  mkdir -p "$output_dir"

  openssl req -newkey rsa:2048 -nodes \
    -keyout "$output_dir/server.key" \
    -out "$output_dir/server.csr" \
    -subj "/CN=$name"
  printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=%s\n' \
    "$subject_alt_names" > "$output_dir/server.ext"
  openssl x509 -req -sha256 -days 825 \
    -in "$output_dir/server.csr" \
    -CA "$CERT_DIR/ca.crt" \
    -CAkey "$CERT_DIR/ca.key" \
    -CAcreateserial \
    -out "$output_dir/server.crt" \
    -extfile "$output_dir/server.ext"
  rm "$output_dir/server.csr" "$output_dir/server.ext"
}

create_certificate identity "DNS:crapi-identity,DNS:localhost"
create_certificate community "DNS:crapi-community,DNS:localhost"
create_certificate workshop "DNS:crapi-workshop,DNS:localhost,IP:127.0.0.1"
create_certificate chatbot "DNS:crapi-chatbot,DNS:localhost"
create_certificate web "DNS:crapi-web,DNS:localhost,IP:127.0.0.1"
create_certificate gateway "DNS:api.mypremiumdealership.com,DNS:gateway-service,IP:127.0.0.1"

openssl pkcs12 -export \
  -in "$CERT_DIR/identity/server.crt" \
  -inkey "$CERT_DIR/identity/server.key" \
  -certfile "$CERT_DIR/ca.crt" \
  -out "$CERT_DIR/identity/server.p12" \
  -name identity \
  -passout env:TLS_KEYSTORE_PASSWORD

printf 'TLS_KEYSTORE_PASSWORD=%s\n' "$TLS_KEYSTORE_PASSWORD" > "$KEYSTORE_ENV_FILE"

GENERATOR_DIR="$CERT_DIR/.jwks-generator"
mkdir -p "$GENERATOR_DIR"
javac -d "$GENERATOR_DIR" "$SCRIPT_DIR/GenerateDevJwks.java"
java -cp "$GENERATOR_DIR" GenerateDevJwks "$CERT_DIR/keys/jwks.json"
rm -rf "$GENERATOR_DIR"

for service in identity community workshop chatbot web gateway; do
  chmod 600 "$CERT_DIR/$service/server.key"
done
chmod 600 "$CERT_DIR/ca.key" "$CERT_DIR/identity/server.p12" "$CERT_DIR/keys/jwks.json"
chmod 600 "$KEYSTORE_ENV_FILE"
