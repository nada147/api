# Mission 04 — Déploiement isolé (état réel)

## Configuration prête

La surcharge [docker-compose.secure.yml](../deploy/docker/docker-compose.secure.yml) définit des noms de conteneurs et un réseau `crapi-secure-network` distincts, ainsi que des volumes PostgreSQL, MongoDB et ChromaDB dédiés. Les ports prévus sont Web HTTP `8889`, HTTPS `8444`, MailHog `8026` et MCP `5501`, tous liés à `127.0.0.1`.

La configuration Compose a été validée avec `docker compose ... config --quiet`. Les certificats de développement et le JWKS ont été générés localement dans `deploy/docker/certs/`, ignoré par Git. Les chaînes CA, les SAN des services, le SAN loopback et le keystore PKCS12 ont été vérifiés avec OpenSSL. Aucun secret généré n’est consigné ici.

## Déploiement non exécuté

**Aucun `docker compose up` n’a été lancé.** Aucun conteneur, réseau ou volume `crapi-secure-*` n’existait lors de la dernière vérification. La configuration isolée n’est donc pas encore une application démarrée.

Les conteneurs originaux demeuraient actifs sur leurs ports existants (`8888`, `8443`, `8025`, `5500`); les healthchecks configurés pour Web, Workshop, Identity, bases et MailHog étaient sains. Aucune commande ne les a arrêtés, remplacés ou supprimés. Aucun volume original n’a été modifié.

Le build Workshop incomplet et l’absence d’image Chatbot empêchent actuellement `deploy-secure.ps1` de passer sa vérification préalable. Le script de déploiement a une vérification par défaut sans démarrage; `-Deploy` est requis explicitement pour lancer le stack. Il n’a pas été exécuté.

Les communications HTTPS interservices n’ont pas encore été vérifiées en runtime. La validation des certificats seuls ne prouve pas le fonctionnement TLS de l’application déployée.
