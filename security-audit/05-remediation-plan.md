# Plan et résultats de remédiation

## Périmètre retenu

Quatre contrôles prioritaires ont été retenus selon criticité, réduction de risque et faisabilité sur deux jours. Après le choix « Fix all issues », les indices F4 et F5 ont également été traités dans le même lot.

| Priorité | Contrôle / surface | Action recommandée | Critère d'acceptation | Dépendance / estimation |
|---|---|---|---|---|
| 1 — API2 | Validation du JWT dans `JwtProvider` et consommateurs Workshop/Community | Fixer l'algorithme de signature accepté; rejeter les JWT non signés; valider la signature et les claims temporels; limiter les clés aux sources de confiance et ne pas suivre un `jku` arbitraire. Ne jamais journaliser clé ou jeton. | Tests unitaires négatifs pour non-signé, expiré, altéré, mauvaise clé et algorithme interdit; JWT valide émis localement reste accepté; test d'intégration renvoie `401` sans effet pour jeton invalide. | Préalable aux assertions API1; effort moyen. |
| 2 — API1 | Commandes, vidéos, véhicules, demandes/rapports Workshop | Garder le filtrage par propriétaire dans la requête base de données; l'appliquer à chaque GET/PUT/DELETE concerné; ne jamais choisir le propriétaire depuis un objet trouvé par ID seul. | Suite `user-A`/`user-B`: propriétaire peut accéder aux siens; autre utilisateur reçoit `403`/`404`; donnée et état restent inchangés. | Après API2; effort moyen. |
| 3 — API5 | Routes Workshop de rapport/service et opérations réservées aux rôles | Définir une matrice explicite endpoint × rôle; appliquer une garde sur chaque méthode sensible, y compris les GET et téléchargements; documenter les exceptions publiques intentionnelles. Examiner aussi les règles Identity `permitAll` et les routes admin. | Matrice USER/MECHANIC/ADMIN : opérations autorisées passent, autres refusées avant lecture ou mutation; routes publiques voulues documentées. | Peut avancer en parallèle après contrat des rôles; effort moyen. |
| 4 — API8 | CORS, hôtes et journalisation Nginx/applications | Remplacer les origines/hôtes génériques par configuration locale explicite; ne journaliser ni corps sensible, ni en-têtes d'auth, ni dump des variables d'environnement; conserver des logs opérationnels expurgés. | Origine locale autorisée fonctionne; origine inconnue ne reçoit pas d'autorisation CORS; canaris fictifs absents des logs; les healthchecks et flux locaux restent fonctionnels. | Faible à moyen; tests du proxy nécessaires. |

## Mesures appliquées

| Contrôle | Remédiation appliquée dans les sources | Validation et limites |
|---|---|---|
| API2 | Identity n'accepte plus que RS256 signé par la clé configurée; les JWT non signés, autres algorithmes, expirés, sans `exp` ou pas encore valides sont rejetés. La récupération de clé via `jku` est supprimée. Les API keys générées expirent et passent par le même validateur. Le dashboard utilise le chemin d'authentification validé. | Tests unitaires Identity passés pour RS256 valide, non signé, HS256, expiré, mauvaise clé et expiration des API keys. Tests contre l'Identity runtime non exécutés. |
| API1 | Les lectures de demandes/commentaires/rapports mécanicien sont limitées au mécanicien assigné; les vues VIN et callback exigent un JWT et le propriétaire du véhicule; les téléchargements sont limités à `report_<id>` et à un propriétaire ou mécanicien lié. Le filtrage propriétaire des commandes staged est préservé. | Tests Workshop de propriétaires/rôles et la suite staged des commandes passés. Pas de test sur les conteneurs actuels. |
| API5 | Les méthodes GET/PUT et commentaires mécanicien vérifient explicitement le rôle et l'affectation de la demande; les vues de rapport vérifient l'authentification et la relation à l'objet. | Tests négatifs USER/mécanicien non assigné passés. Matrice exhaustive Identity/Admin non réalisée. |
| API8 | CORS est limité à des origines configurables; les hôtes Workshop sont allowlistés; les logs Nginx n'incluent ni query string ni corps; le dump d'environnement et l'accès `/debug/` sont supprimés; les logs d'accès Gunicorn/Uvicorn et les messages Workshop/Gateway sont expurgés. | Test middleware CORS Go passé; vérifications statiques et syntaxe Nginx passées. Pas de test navigateur ni de canari dans des logs runtime. |
| API7 | `mechanic_api` ne détermine plus la destination; le callback utilise l'URL Workshop interne configurée, un timeout et aucune redirection. Les données requises sont validées par serializer. | Test mocké confirme la destination fixe; aucune requête vers une cible externe ou hors laboratoire. |
| API10 | Les clients Python, Go, chatbot et Nginx vérifient les certificats; Compose configure des chemins CA explicites. Un script local génère une CA et des certificats distincts avec SAN, dont un keystore Identity. | Chaînes/SAN et keystore vérifiés; `openresty -t` réussi. Les conteneurs existants n'ont pas été recréés et n'utilisent donc pas ces changements. |

## Validation réalisée

- `python manage.py test crapi.mechanic.tests crapi.merchant.tests --verbosity=1` — **20 tests passés** dans un conteneur temporaire avec une base Django de test créée puis supprimée.
- `python manage.py test crapi.shop.order_access_tests --verbosity=1` — **7 tests passés**; les changements staged d'origine sont restés intacts.
- `gradlew.bat test --tests com.crapi.config.JwtProviderTest --tests com.crapi.service.Impl.UserServiceImplTest` — **réussi**.
- `go test -mod=vendor ./api/middlewares ./api/utils ./api/auth` — **réussi**, tests du middleware CORS inclus.
- `go test -mod=vendor -run '^$' ./...` dans Community et Gateway — **compilation réussie**.
- `docker compose -f deploy/docker/docker-compose.yml config --quiet`, `python -m py_compile …` et `git diff --check` — **réussis**.
- Vérification OpenSSL de la chaîne et du SAN des six certificats — **réussie**; `openresty -t` — **réussi**, avec des avertissements préexistants de MIME type dupliqué.

Les contrôles sont validés au niveau du code et des tests ciblés, pas dans les images déjà exécutées. Les images `latest` actuelles n'ont pas été reconstruites et aucun conteneur/volume applicatif n'a été remplacé, supprimé ou recréé. Le matériel TLS généré est dans `deploy/docker/certs/`, ignoré par Git; la clé privée de la CA ne doit pas être partagée ni commitée. La génération peut être refaite avec `sh deploy/docker/generate-dev-certs.sh` dans un environnement disposant d'OpenSSL.

## Hors périmètre immédiat

API3, API4, API6 et API9 restent à analyser ou tester selon [02-vulnerability-inventory.md](02-vulnerability-inventory.md). Les vérifications navigateur CORS, les réponses TLS runtime et les certificats des services effectivement démarrés nécessitent une validation après reconstruction planifiée des images. Ne pas remplacer les conteneurs existants avant autorisation.
