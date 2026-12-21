# Architecture crAPI — Mission 01

## Périmètre et méthode

Analyse locale du checkout `API-Security-Project` (commit `b5fc307f3e5f875809b095b771108ef342a33724`, `VERSION` 1.1.5), de `deploy/docker/docker-compose.yml`, des sources, d'OpenAPI et de Postman. Les conteneurs étaient déjà démarrés lors des vérifications du 21/12/2026. Les observations d'exécution sont signalées séparément.

## Vue d'ensemble

```mermaid
flowchart LR
  Browser[Browser / Postman]
  Proxy[crapi-web\nNginx/OpenResty\nHTTP 8888 / HTTPS 8443]
  Identity[crapi-identity\nSpring Boot / Java]
  Community[crapi-community\nGo / Gorilla mux]
  Workshop[crapi-workshop\nDjango REST Framework]
  Chatbot[crapi-chatbot\nQuart / Python]
  Gateway[api.mypremiumdealership.com\nGo / TLS]
  PG[(PostgreSQL 14)]
  Mongo[(MongoDB 4.4)]
  Chroma[(ChromaDB)]
  Mailhog[MailHog\nSMTP interne / UI 8025]

  Browser --> Proxy
  Proxy --> Identity
  Proxy --> Community
  Proxy --> Workshop
  Proxy --> Chatbot
  Identity --> PG
  Identity --> Mailhog
  Community --> PG
  Community --> Mongo
  Community -. vérification JWT .-> Identity
  Workshop --> PG
  Workshop --> Mongo
  Workshop -. vérification JWT .-> Identity
  Workshop --> Gateway
  Chatbot --> PG
  Chatbot --> Mongo
  Chatbot --> Chroma
  Chatbot -. identité/session .-> Identity
```

Le reverse proxy web reçoit les requêtes navigateur et route les préfixes `/identity/`, `/community/`, `/workshop/` et `/chatbot/` vers les services internes. Il sert également le frontend, expose `/.well-known/jwks.json`, `/health` et `/mailhog/`. Le service Go `gateway-service` est une API interne distincte, pas le reverse proxy; Compose ne publie pas son port sur l'hôte.

## Services, rôle et technologies

| Service | Responsabilité | Technologie | Données / dépendances |
|---|---|---|---|
| `crapi-web` | Frontend et routage des API | Nginx/OpenResty | Proxy vers les quatre API web |
| `crapi-identity` | Comptes, connexion, JWT, profil, véhicules | Java, Spring Boot/Security | PostgreSQL, MailHog |
| `crapi-community` | Publications, commentaires, coupons | Go, `net/http`, Gorilla mux | PostgreSQL et MongoDB; vérifie les JWT auprès d'Identity |
| `crapi-workshop` | Mécaniciens, demandes de service, boutique et commandes | Python, Django REST Framework, Gunicorn | PostgreSQL et MongoDB; vérifie les JWT auprès d'Identity |
| `crapi-chatbot` | API de conversation / intégration LLM | Python, Quart | MongoDB, PostgreSQL, ChromaDB; port MCP hôte 5500 |
| `api.mypremiumdealership.com` | API fictive de propriétaires VIN et paiement | Go, serveur HTTPS | Appelée par Workshop; non publiée directement |
| `postgresdb` | Données relationnelles | PostgreSQL 14 | Volume `postgresql-data` |
| `mongodb` | Données documentaires et stockage MailHog | MongoDB 4.4 | Volume `mongodb-data` |
| `chromadb` | Stockage vectoriel du chatbot | ChromaDB | Volume `chromadb-data` |
| `mailhog` | Capture des courriels et interface de test | MailHog | SMTP interne; interface hôte 8025 |

## Entrées réseau constatées

| URL locale | Cible Compose | Usage |
|---|---|---|
| `http://localhost:8888` | `crapi-web:80` | Frontend et API via reverse proxy |
| `https://localhost:8443` | `crapi-web:443` | Frontend et API via TLS |
| `http://localhost:30080` | `crapi-web:80` | Port alternatif |
| `https://localhost:30443` | `crapi-web:443` | Port TLS alternatif |
| `http://localhost:8025` | MailHog | Interface de courrier de test |
| `localhost:5500` | Chatbot | Port MCP publié |

Les services de données et les API Identity, Community, Workshop et Gateway n'ont pas de publication de port hôte dans ce Compose; ils communiquent sur le réseau Docker. Le fichier `deploy/docker/.env` configure `LISTEN_IP=127.0.0.1` et `TLS_ENABLED=true` dans cette installation.

## Correspondance des images et du code

Compose utilise des images taguées `latest` (et des images de base versionnées). Inspectées localement, les images applicatives ne fournissent pas de label de révision du dépôt permettant d'identifier le commit source. Identifiants abrégés observés :

| Service | Tag exécuté | ID d'image (préfixe) |
|---|---|---|
| Identity | `crapi/crapi-identity:latest` | `5d1db5b3ba8e` |
| Community | `crapi/crapi-community:latest` | `8ba0c7eda86a` |
| Workshop | `crapi/crapi-workshop:latest` | `d4d2d94d35a3` |
| Chatbot | `crapi/crapi-chatbot:latest` | `36d274d54182` |
| Web | `crapi/crapi-web:latest` | `b27d246c646b` |
| Gateway | `crapi/gateway-service:latest` | `97dade9daf0e` |

**Conclusion de correspondance : non vérifiable.** Les images sont préconstruites et leurs métadonnées n'indiquent pas la révision du code. De plus, le checkout comporte des changements Workshop staged (`shop/views.py`, `shop/tests.py` et `shop/order_access_tests.py`); rien ne prouve qu'ils sont intégrés dans l'image `latest` en cours d'exécution. Aucun build ou remplacement de conteneur n'a été effectué.

## Vérification d'exécution

- Tous les services Compose inspectés étaient démarrés; les services munis d'un healthcheck étaient `healthy`.
- `/health` répond `200` sur HTTP 8888 et HTTPS 8443.
- Les contrôles d'API et parcours fonctionnels sont consignés dans [02-api-inventory.md](02-api-inventory.md).
- Cela confirme l'instance observée, pas l'identité entre les binaires de conteneur et le code du checkout.
