# 03 — Composants et responsabilités

Les versions ci-dessous proviennent des manifestes de la branche `develop`. Une version de dépendance déclarée ou une image de base décrit le build local. La version réellement résolue dans une image préconstruite peut différer.

## Web — interface et reverse proxy

L’interface est écrite en JavaScript et TypeScript avec React 18, React Router, Redux Toolkit, Redux Saga, Redux Persist, Ant Design et SuperAgent. Les écrans déclenchent des actions Redux. Les sagas appellent les API et remettent le résultat dans l’état du frontend. Le Dockerfile compile les ressources avec Node.js 20, puis les copie dans une image OpenResty Alpine. Le wrapper instancie la configuration Nginx au démarrage. Nginx sert les fichiers compilés et route les préfixes des API. Web accède aux données via les services HTTP.

Sources — `services/web/package.json`, `services/web/src/index.tsx`, `services/web/src/sagas/`, `services/web/Dockerfile`, `services/web/nginx-wrapper.sh`, `services/web/nginx.conf.template`, `services/web/nginx.ssl.conf.template`.

## Identity — comptes, identités et véhicules

Identity traite l’inscription, la connexion, les clés d’API, la validation des jetons, les codes de récupération, les changements de coordonnées, les profils et les véhicules. Il expose aussi les opérations de gestion de comptes. Les classes `controller/` reçoivent les appels, `service/Impl/` contient la logique, et `repository/` relie les entités à PostgreSQL. Les paramètres JPA activent la mise à jour du schéma Hibernate. Le service envoie des courriels et consulte le concessionnaire simulé pour la propriété d’un véhicule.

Le Dockerfile construit le JAR avec Gradle 8.1 et Java 17, puis l’exécute dans Eclipse Temurin 17. L’entrypoint charge le matériel JWK du montage ou celui fourni dans l’image. Le build déclare Spring Boot 3.2.2, Spring Web, Spring Security, Spring Data JPA, Jakarta Validation, Spring Mail, le pilote PostgreSQL, JJWT 0.12.5 et Nimbus JOSE + JWT. Log4j figure dans le manifeste et un paramètre Compose pilote son activation dans le scénario prévu.

Sources — `services/identity/Dockerfile`, `services/identity/entrypoint.sh`, `services/identity/build.gradle.kts`, `services/identity/src/main/resources/application.properties`, `services/identity/src/main/java/com/crapi/`.

## Community — publications, commentaires et coupons

Community expose les lectures et écritures du forum et les opérations sur les coupons. Gorilla Mux définit les routes, les middlewares délèguent la vérification de jeton à Identity, et les contrôleurs font appel aux modèles. GORM 1.9.14 lit PostgreSQL pour la résolution du compte et des auteurs. Le pilote MongoDB Go 1.3.5 manipule les documents des publications et coupons. Le code déclare aussi `jwt-go` pour la lecture des claims. Le Dockerfile compile le binaire Go 1.21 dans Alpine et le copie dans une image d’exécution Alpine 3.

Sources — `services/community/Dockerfile`, `services/community/go.mod`, `services/community/main.go`, `services/community/api/router/routes.go`, `services/community/api/auth/token.go`, `services/community/api/models/`.

## Workshop — prestations, atelier et boutique

Workshop relie clients, véhicules et mécaniciens. Le sous-module `mechanic` gère les demandes, rapports et commentaires, `merchant` les échanges avec l’atelier et la consultation de prestations, `shop` le catalogue, les commandes et remises, et `user` une vue de gestion. Django réutilise des tables de comptes et de véhicules gérées par Identity. Ses propres migrations concernent les modèles de l’atelier et de la boutique. Le service lit les coupons dans MongoDB et délègue le détail du paiement au concessionnaire simulé.

Le Dockerfile Python 3.11 Alpine prépare les wheels puis installe les dépendances dans l’étape d’exécution. `runner.sh` applique les migrations, initialise les données et démarre Gunicorn. Le manifeste déclare Django 4.1, Django REST Framework 3.14, psycopg2 2.9.9, Djongo 1.3.6, PyMongo 3.13, Requests 2.30, PyJWT 2.7 et xhtml2pdf pour les rapports PDF.

Sources — `services/workshop/Dockerfile`, `services/workshop/runner.sh`, `services/workshop/requirements.txt`, `services/workshop/crapi_site/settings.py`, `services/workshop/crapi/migrations/`, `services/workshop/crapi/{mechanic,merchant,shop,user}/`, `services/workshop/utils/jwt.py`.

## Chatbot — conversation et MCP

Quart 0.20 expose l’API asynchrone et Uvicorn héberge l’application. LangChain et LangGraph orchestrent le modèle, les outils et les données conversationnelles. Motor accède aux sessions MongoDB, Chroma sert à la recherche vectorielle et le connecteur SQL accède à PostgreSQL. Le manifeste déclare plusieurs adaptateurs de modèles, dont OpenAI et des adaptateurs pour Anthropic, AWS et Google. Le fournisseur et les identifiants dépendent de la configuration. La disponibilité du fournisseur n’a pas été testée.

Le Dockerfile installe l’application dans Python 3.11 Slim. Son entrypoint lance FastMCP 2.13 et Quart dans le même conteneur. FastMCP construit des outils à partir de sa copie locale du contrat OpenAPI et de fonctions Python. Le point d’accès MCP est distinct des routes Quart `/chatbot/genai/`.

Sources — `services/chatbot/Dockerfile`, `services/chatbot/entrypoint.sh`, `services/chatbot/requirements.txt`, `services/chatbot/src/chatbot/`, `services/chatbot/src/mcpserver/server.py`, `services/chatbot/src/resources/crapi-openapi-spec.json`.

## Gateway Service — API du concessionnaire simulé

Le serveur Go implémente les fonctions de consultation de propriétaire et de paiement avec `net/http` et utilise Faker pour produire des données simulées. Il répond en HTTPS sur 443 et applique Basic aux deux opérations métier. Il fonctionne sans base de données. Le manifeste Go indique 1.19 et le Dockerfile construit avec Go 1.21 sur Bookworm, génère un certificat, puis copie le binaire dans Debian Bookworm Slim.

Sources — `services/gateway-service/Dockerfile`, `services/gateway-service/go.mod`, `services/gateway-service/main.go`, `deploy/docker/docker-compose.yml`.

## MailHog — réception des courriels du laboratoire

MailHog reçoit les courriels sur SMTP 1025 et expose l’interface et l’API Web sur 8025. Le Dockerfile compile MailHog depuis son module Go avec le tag `latest`, puis le copie dans Alpine 3. Dans Compose, le port hôte publié sert à consulter les courriels. SMTP reste accessible aux conteneurs.

Sources — `services/mailhog/Dockerfile`, `deploy/docker/docker-compose.yml`, `services/identity/src/main/resources/application.properties`.

## Services de données

PostgreSQL, MongoDB et ChromaDB sont des images référencées directement dans Compose, avec une sonde de santé et un volume dédié pour chacune. Les usages, clients et flux sont détaillés dans [l’architecture technique](02-architecture.md#données-et-responsabilités).

Source — `deploy/docker/docker-compose.yml`.
