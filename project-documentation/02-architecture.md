# 02 — Architecture technique

crAPI combine une interface React servie par Nginx/OpenResty et quatre services applicatifs principaux. Identity gère le compte et les véhicules, Community le forum et les coupons, Workshop les prestations et la boutique, et Chatbot la conversation. Un service HTTPS simule l’API d’un concessionnaire. MailHog capte les courriels de démonstration.

## Organisation du dépôt

| Emplacement | Contenu |
| --- | --- |
| `README.md`, `VERSION`, `LICENSE.md` | Installation, version déclarée et licence |
| `.github/` | Workflows de vérification et publication des images, conventions de contribution |
| `deploy/docker/` | Compose principal, surcharge de ressources, scripts de construction, publication et transfert des images |
| `deploy/k8s/base/`, `deploy/k8s/minikube/` | Manifestes Kubernetes et adaptation à Minikube |
| `deploy/helm/` | Chart et valeurs pour plusieurs profils de déploiement |
| `deploy/vagrant/` | Provisionnement alternatif avec Vagrant |
| `services/` | Sept composants avec Dockerfiles, scripts de construction, certificats, tests et manifestes de dépendances selon le composant. `services/docker-database.yml` fournit une configuration de bases séparée |
| `services/community/vendor/` | Dépendances Go présentes dans le dépôt |
| `docs/` | Documentation amont, challenges et illustrations |
| `openapi-spec/`, `postman_collections/` | Contrat HTTP et collection de démonstration |
| `.gitignore`, `.gitattributes` | Règles de suivi et d’attributs Git |

## Composition Docker

`deploy/docker/docker-compose.yml` déclare sept conteneurs applicatifs ou utilitaires et trois bases. Les services se joignent sur le réseau Compose par leurs noms DNS de service. Le fichier référence des images avec `image:`. Les Dockerfiles et scripts de construction se trouvent dans `services/` et `deploy/docker/`. La variable `VERSION` sélectionne le tag, avec `latest` par défaut. `docker-compose.minimal.yml` est une surcharge des ressources CPU et mémoire des mêmes services. Elle s’applique en complément du fichier principal.

Les conditions `service_healthy` orchestrent une partie du démarrage. Par exemple, Web attend Identity, Community et Workshop. Les bases conservent leurs données dans `postgresql-data`, `mongodb-data` et `chromadb-data`. Identity monte `deploy/docker/keys/` sur `/app/keys` pour ses clés. Les ports internes configurés par défaut sont 8080 pour Identity, 8087 pour Community, 8000 pour Workshop et 5002 pour l’API Quart du Chatbot. Le port 5500 correspond à son serveur MCP.

## Routage et communications

| Flux | Transport et rôle |
| --- | --- |
| Navigateur → Web | HTTP ou HTTPS. Nginx sert le build React et ses ressources. Le fallback vers `index.html` permet à React Router de gérer les routes de l’interface |
| Web → Identity, Community, Workshop, Chatbot | Reverse proxy par préfixe `/identity/`, `/community/`, `/workshop/`, `/chatbot/` sans retirer le préfixe. Nginx renseigne des en-têtes de transfert comme `X-Forwarded-Host` et `X-Forwarded-For` |
| Web → MailHog | `/mailhog/` est relayé en HTTP et le préfixe est retiré. Le client peut aussi atteindre MailHog via son port hôte dédié |
| Web → JWKS d’Identity | `/.well-known/jwks.json` est réécrit vers `/identity/api/auth/jwks.json` |
| Community et Workshop → Identity | Appels HTTP internes à `POST /identity/api/auth/verify` pour faire vérifier le jeton reçu. Avec `TLS_ENABLED`, les clients configurés utilisent HTTPS |
| Identity et Workshop → concessionnaire | HTTPS et authentification Basic. Identity interroge le propriétaire associé à un VIN, Workshop demande un détail de paiement |
| Partie Merchant → API mécanicien | La prise de contact déclenche un appel HTTP synchrone. Workshop reçoit puis interprète la réponse dans le même traitement |
| Identity → MailHog | SMTP local sur 1025 pour le domaine de démonstration configuré. Identity dispose aussi d’une configuration SMTP distincte |
| Chatbot → MCP → services crAPI | Quart et FastMCP sont deux processus du conteneur Chatbot. Le client MCP appelle le serveur local et celui-ci utilise Identity et le reverse proxy Web selon l’opération |
| Chatbot → fournisseur de modèle | Appels à un fournisseur selon la configuration, pour la génération et les embeddings |

Nginx est le point d’entrée et le routeur HTTP des API crAPI. Le conteneur nommé `api.mypremiumdealership.com`, construit depuis `gateway-service`, joue le rôle d’API partenaire. Les contrôles d’accès des opérations crAPI sont effectués dans les applications. Le script `nginx-wrapper.sh` choisit le modèle et le protocole vers les services internes. Les deux modèles contiennent des écouteurs HTTP et HTTPS côté navigateur.

## Données et responsabilités

| Stockage | Clients confirmés dans le code | Données |
| --- | --- | --- |
| PostgreSQL 14 | Identity via Spring Data JPA, Community via GORM, Workshop via Django, Chatbot via `SQLDatabase` et `SQLDatabaseToolkit` | Comptes, profils et véhicules côté Identity. Atelier et boutique côté Workshop. Community relit des tables d’Identity pour ses auteurs. Chatbot peut consulter la base via ses outils |
| MongoDB 4.4 | Community via le pilote Go, Workshop via Djongo, Chatbot via Motor | Community stocke publications et commentaires dans `post`, et coupons dans `coupons`. Workshop relit `coupons` pour appliquer une remise. Chatbot stocke les paramètres et l’historique de session dans `sessions` et `chat_sessions` |
| ChromaDB | Chatbot via client HTTP et LangChain Chroma | Embeddings et recherche de contexte conversationnel |
| Système de fichiers | Web, Identity et Workshop | Ressources Web compilées, clés chargées côté Identity et rapports générés par Workshop |

La dépendance de démarrage d’Identity à MongoDB figure dans Compose. Sa configuration de persistance applicative et ses repositories utilisent PostgreSQL dans le code examiné. La mutualisation des bases est visible, par exemple, dans les modèles Django qui pointent vers `user_login`, `user_details` et `vehicle_details`.

## Parcours complet d’une lecture de produits

1. Nginx sert le build React. La page boutique déclenche une action, puis `shopSaga.ts` envoie `GET /workshop/api/shop/products` avec le jeton de la session.
2. Nginx sélectionne `location /workshop/` et transmet la requête au service Workshop. Django résout le préfixe puis le motif `products$`, et DRF appelle `ProductView.get`.
3. Le décorateur `jwt_auth_required` envoie une requête interne de validation à Identity. Après réponse positive, Workshop lit le sujet et retrouve le compte dans PostgreSQL.
4. La vue récupère le profil client et les produits paginés avec l’ORM Django. Le sérialiseur prépare le JSON, qui repasse par Nginx avant d’être traité par le saga et affiché par React.

Sources — `deploy/docker/docker-compose.yml`, `deploy/docker/docker-compose.minimal.yml`, `services/web/nginx*.template`, `services/web/nginx-wrapper.sh`, `services/web/src/sagas/shopSaga.ts`, `services/identity/src/main/resources/application.properties`, `services/identity/src/main/java/com/crapi/service/Impl/VehicleOwnershipServiceImpl.java`, `services/community/api/config/`, `services/community/api/models/`, `services/workshop/crapi_site/settings.py`, `services/workshop/crapi/shop/views.py`, `services/workshop/crapi/merchant/views.py`, `services/workshop/crapi/user/models.py`, `services/workshop/utils/jwt.py`, `services/chatbot/src/chatbot/` et `services/chatbot/src/mcpserver/`.
