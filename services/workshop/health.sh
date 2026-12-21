#!/bin/sh
SCHEME="http"
if [ "$TLS_ENABLED" = "true" ] || [ "$TLS_ENABLED" = "1" ]; then
  SCHEME="https"
fi
if [ "$SCHEME" = "https" ]; then
  curl --fail --cacert "$TLS_CA_CERT_FILE" "$SCHEME://localhost:${SERVER_PORT:-8000}/workshop/health_check/"
else
  curl --fail "$SCHEME://localhost:${SERVER_PORT:-8000}/workshop/health_check/"
fi
