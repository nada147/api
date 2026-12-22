# Mission 04 — Déploiement isolé (état final local)

Date : 2026-12-22. Ce document remplace l'état antérieur « déploiement non exécuté » par l'état final observé.

## Configuration

La surcharge [docker-compose.secure.yml](../deploy/docker/docker-compose.secure.yml) définit des noms de conteneurs et un réseau `crapi-secure-network` distincts, ainsi que des volumes PostgreSQL, MongoDB et ChromaDB dédiés. Les ports sont liés à `127.0.0.1` : Web HTTP `8889`, HTTPS `8444`, MailHog `8026`, MCP `5501`.

Certificats de développement et JWKS générés localement dans `deploy/docker/certs/` (ignoré par Git). Six certificats vérifiés avec OpenSSL (CA + SAN). Aucun secret n'est consigné dans les preuves.

## Piles déployées

| Pile | Projet Compose | Services | Ports | État observé |
|---|---|---|---|---|
| Sécurisée | `crapi-secure` | 10 : identity, community, workshop, gateway, postgres, mongo, chromadb, mailhog, web, chatbot | 8889/8444/8026/5501 | 8 healthy, web et chatbot en cours ; HTTP 8889/health → 200 ; HTTPS 8444/health → 200 avec la CA locale |
| Originale | `crapi-original` | 10 : les mêmes avec `crapi-*:latest` | 8888/8443/30080/30443/8025/5508 | 8 healthy, web et chatbot en cours ; HTTP 8888/health → 200 ; HTTPS 8443/health → 200 avec la CA locale |

Commande utilisée pour la pile sécurisée :

```bash
cd deploy/docker
VERSION=secure-7a9cff0 docker compose --env-file certs/keystore.env -p crapi-secure \
  -f docker-compose.yml -f docker-compose.secure.yml up -d
```

Pour la pile originale, le port 5500 étant déjà utilisé par un autre processus du poste (PID 7372, non touché), le MCP a été exposé sur 5508 via la surcharge temporaire `/tmp/crapi-run/original-override.yml` (`ports: !override`). Cette surcharge est hors dépôt.

## Healthchecks et TLS

- HTTP/HTTPS des deux piles : 200 (voir `11-functional-validation.md`).
- Communications internes : le callback Workshop → API mécanicien interne utilise la CA locale (`SEC-API10-02` : 200, rapport créé).
- Nginx sécurisé : `proxy_ssl_verify on` actif ; certificats serveur chargés pour 8444.

## Limites

- Aucun volume ou conteneur d'origine n'a été supprimé.
- Les piles restent démarrées à la fin de la validation ; aucun arrêt n'a été effectué.
- Le déploiement utilise des volumes dédiés `crapi-secure-*` ; les données de test sont fictives.
