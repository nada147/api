#!/bin/sh
set -e

if [ ! -f /app/keys/jwks.json ]; then
  echo "Missing required JWKS key file /app/keys/jwks.json" >&2
  exit 1
fi

echo "Loading JWKS key file /app/keys/jwks.json"
JWKS=$(openssl base64 -in /app/keys/jwks.json -A)
java -jar /app/identity-service-1.0-SNAPSHOT.jar --app.jwksJson=$JWKS

exec "$@"
