# Plan de validation sécurité

## Règles d'exécution

Plan défini avant correction; des tests ciblés ont depuis été exécutés contre les sources corrigées. Le plan complet n'a pas encore été rejoué avant/après à l'identique. Pour cette comparaison, utiliser des tests unitaires et une instance d'intégration isolée. Préconditions communes : commit et digest consignés; base/volumes de test séparés; fournisseurs LLM externes désactivés; comptes `user-A`, `user-B`, `mechanic-A` et `admin-A` créés par fixtures; données synthétiques uniquement. Ne pas utiliser les comptes/données de l'instance partagée ni imprimer de mot de passe, clé ou jeton.

Chaque test doit inclure son assertion négative et positive dans la même suite de non-régression. Les statuts ci-dessous sont les résultats attendus après correction; les statuts réellement renvoyés par le code courant doivent être relevés sans modifier les données.

## Résultats ciblés après correction

| Vérification | Commande/test | Résultat |
|---|---|---|
| Workshop, rôles/propriétaires/rapports/callback | `python manage.py test crapi.mechanic.tests crapi.merchant.tests --verbosity=1` dans un conteneur temporaire, avec base de test isolée | 20 tests passés |
| Workshop, accès commandes (changements staged préexistants) | `python manage.py test crapi.shop.order_access_tests --verbosity=1` dans le même type de conteneur temporaire | 7 tests passés |
| Identity JWT et dashboard | `gradlew.bat test --tests com.crapi.config.JwtProviderTest --tests com.crapi.service.Impl.UserServiceImplTest` | Réussi |
| Community CORS | `go test -mod=vendor ./api/middlewares ./api/utils ./api/auth` | Réussi |
| Compilation Community/Gateway | `go test -mod=vendor -run '^$' ./...` dans chaque module | Réussi |
| Configuration et syntaxe | `docker compose -f deploy/docker/docker-compose.yml config --quiet`; `python -m py_compile` sur les fichiers modifiés; `git diff --check` | Réussi |
| CA/TLS | `openssl verify` sur les six certificats avec le SAN de service; contrôle PKCS#12 Identity | Réussi |
| Proxy | `openresty -t` sur la configuration TLS rendue avec CA/SAN locaux | Réussi; avertissements MIME dupliqué préexistants |

Les tests Django ont utilisé une base PostgreSQL temporaire `test_crapi`, détruite à la fin; aucun compte réel ni secret n'a été inscrit dans ces livrables. Ces résultats ne valident pas les images actuellement lancées : aucun conteneur applicatif n'a été remplacé, et l'intégration navigateur/CORS ainsi que le handshake TLS des nouveaux certificats restent à exécuter après reconstruction autorisée.

## Contrôles prioritaires (4)

| ID / catégorie | Préconditions et surface | Politique attendue | Assertions positives / négatives et résultat attendu | Critère de réussite et non-régression |
|---|---|---|---|---|
| P1 — API1 BOLA | Deux utilisateurs fictifs; créer une commande et une ressource de profil pour A. Routes Workshop `/api/shop/orders/{id}` et Identity `/api/v2/user/videos/{id}`, `/api/v2/vehicle/{id}/location`. | Toute lecture/modification/suppression d'un objet doit être limitée à son propriétaire ou à un rôle explicitement autorisé. | A lit/modifie ses ressources avec succès. B demande les mêmes identifiants : refus `403` ou `404`, aucune donnée de A renvoyée et aucun état modifié. Sans jeton : `401`. | Tests service/repository vérifiant le filtre propriétaire; tests HTTP couvrant GET/PUT/DELETE et la localisation. Rejouer les opérations légitimes du propriétaire et vérifier que les autres comptes restent inchangés. |
| P2 — API2 authentification JWT | Tests unitaires du validateur avec une clé de test isolée; tests d'intégration utilisant uniquement des jetons temporaires émis dans l'environnement de test. | N'accepter que les jetons signés par les clés de confiance, avec algorithme explicitement autorisé, signature et claims temporels valides; les métadonnées de clé externes ne doivent pas être suivies sans confiance. | Jeton valide : accès attendu. Jeton expiré, malformé, altéré, non signé, signé par une autre clé ou utilisant un algorithme non autorisé : `401`, sans accès ni modification. Ne pas produire ni tester de jeton contre un tiers. | Tests unitaires pour chaque classe de jeton et intégration sur routes protégées. Test de non-régression : jetons valides émis par l'application restent acceptés jusqu'à expiration; les erreurs ne journalisent aucun token. |
| P3 — API5 contrôle fonctionnel/RBAC | Fixtures `USER`, `MECHANIC`, `ADMIN`; cibler routes de gestion, demandes mécanicien, commandes et vidéos admin. | Refuser par défaut; appliquer à chaque fonction la permission explicitement définie. Les rôles ne sont pas interchangeables et la route ne doit pas être publique par omission. | Chaque rôle autorisé réussit l'action permise. Les autres rôles et l'anonyme obtiennent `403`/`401`; vérifier qu'aucune donnée ou mutation ne fuit. Inclure les GET et méthodes d'écriture. | Tests unitaires de permissions et tests d'intégration de matrice rôle × endpoint. Non-régression sur parcours normaux de chaque rôle et vérification de l'état après refus. |
| P4 — API8 CORS et journaux | Instance test sur loopback; origine navigateur locale déclarée; fichiers/logs de test isolés. | Allowlist d'origines, méthodes et en-têtes minimales; CORS ne constitue pas un contrôle d'authentification. Logs structurés sans credentials, JWT, clés API ni corps sensibles; pas de dump d'environnement. | Origine autorisée : en-têtes CORS attendus. Origine non autorisée : aucun `Access-Control-Allow-Origin` permissif. Préflight autorisé seulement pour les méthodes prévues. Soumettre des valeurs canari fictives dans les champs sensibles puis vérifier qu'elles ne sont pas dans les logs. | Tests unitaires de configuration/middleware et test d'intégration proxy. Non-régression du frontend local, des OPTIONS nécessaires et de l'observabilité non sensible. Aucun secret réel n'est utilisé comme canari. |

Les refus peuvent être `403` ou `404` selon la politique anti-énumération définie; le contrat doit être uniforme et ne révéler aucune existence/valeur d'objet interdit.

## Couverture complémentaire des autres catégories

À garder dans la même suite de test, sans étendre les quatre contrôles retenus pour implémentation :

| Catégorie | Préconditions et assertion négative / positive | Critère et non-régression |
|---|---|---|
| API3 — BOPLA | Fixtures avec champs modifiables et immuables; tentative d'envoyer un champ non autorisé versus mise à jour d'un champ autorisé. | Champ protégé rejeté/ignoré et inchangé; propriétés légitimes restent éditables. |
| API4 — consommation de ressources | Limites de taille/pagination configurées; petits tests bornés sans charge élevée. | Requête dans les limites réussit; payload ou pagination au-delà des limites est rejeté de manière contrôlée; réponse et temps restent bornés. |
| API6 — flux métier sensibles | Compte fictif et état initial connu pour inscription, OTP, coupons et demandes de service. | Un usage légitime réussit; répétition bornée respecte quotas/états métier; aucun doublon ou transition non autorisée. |
| API7 — SSRF | Faux service downstream local contrôlé et allowlist de destination de test. | Destination autorisée reçoit seulement la requête prévue; destination non autorisée bloquée avant connexion; aucun accès à une ressource hors fixture. |
| API9 — inventaire | Snapshot de routes des déclarations et contrat OpenAPI versionné. | Toutes les routes publiques ont propriétaire, version, auth et schéma documentés; route obsolète/oubliée détectée. |
| API10 — consommation d'API | Réponse valide du faux downstream, réponse malformée et certificat de test non fiable. | Réponse valide acceptée; réponse/certificat invalide échoue de façon bornée et sans divulgation; TLS vérifié. |

## Format de preuve identique avant/après

Pour chaque ID : noter SHA Git, digest d'image, version Compose, commande/test ID, fixture, résultat attendu, statut/observation, état des données après le refus, et verdict `pass/fail/not run`. Masquer les identifiants générés et ne pas joindre captures ou logs contenant des secrets. Le test échoue si le refus modifie l'état, révèle les données d'un autre compte ou si le parcours autorisé cesse de fonctionner.
