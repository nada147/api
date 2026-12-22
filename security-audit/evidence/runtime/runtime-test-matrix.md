# Matrice des tests runtime — Mission 05

Références de l'exécution locale : dépôt `main` au commit `7a9cff0` ; Docker Engine 28.5.1.
- **Avant (baseline)** : pile `crapi-original`, images publiques Docker Hub `latest` (digests dans `images-and-digests.txt`), ports 8888/8443/8025. Ces images ne sont **pas** attribuées au commit `b5fc307`.
- **Après (sécurisé)** : pile `crapi-secure`, images construites localement depuis le snapshot `7a9cff0` (tag `secure-7a9cff0`, 3 correctifs minimaux documentés dans `secure-build-summary.txt`), ports 8889/8444/8026.

Script commun : `runtime-security-tests.py` (comptes fictifs créés à la volée, données synthétiques, sentinelles locales HTTP 19999 et HTTPS 19898 auto-signée, aucun système externe).
Preuves JSON : `baseline-runtime-security.json`, `secure-runtime-security.json`. Journaux : `baseline-security-tests.log`, `secure-security-tests.log`.

| ID | OWASP | Mécanisme testé | Type | Résultat attendu après | Résultat réel avant (baseline) | HTTP avant | Résultat réel après (sécurisé) | HTTP après | Verdict avant | Verdict après |
|---|---|---|---|---|---|---|---|---|---|---|
| SEC-API1-01 | API1 | Propriétaire lit sa commande | I | 200 + commande du compte | Commande lue | 200 | Commande lue | 200 | PASS | PASS |
| SEC-API1-02 | API1 | Autre utilisateur lit la commande d'un tiers | I | 404 (ou 403) | Commande du tiers renvoyée | 200 | Refus | 404 | FAIL | PASS |
| SEC-API1-03 | API1 | Lecture de commande sans JWT | I | 401 | Commande renvoyée sans jeton | 200 | Refus | 401 | FAIL | PASS |
| SEC-API1-04 | API1 | Demande de service Workshop lue par un autre propriétaire | I | 200 et liste vide | 1 demande visible (fuite) | 200 | 0 demande visible | 200 | FAIL | PASS |
| SEC-API5-01 | API5 | Utilisateur normal sur une vue réservée au mécanicien (`GET /workshop/api/mechanic/service_request/{id}`) | I | 403 | Vue accessible | 200 | Refus | 403 | FAIL | PASS |
| SEC-API5-02 | API5 | Mécanicien non assigné lit la demande d'un autre | I | 403/404 | Demande renvoyée | 200 | Refus | 404 | FAIL | PASS |
| SEC-API5-03 | API5 | `DELETE /identity/api/v2/admin/videos/{id}` par un non-admin | I | 401/403 et vidéo conservée | Vidéo supprimée par un non-admin (relecture 404) | 200 | Refus et vidéo conservée (relecture 200) | 401 | FAIL | PASS |
| SEC-API5-04 | API5 | `DELETE` vidéo admin sans authentification | I | 401 | Refus | 401 | Refus | 401 | PASS | PASS |
| SEC-API7-01 | API7 | Le client ne choisit pas la destination du callback (sentinelle HTTP locale) | I | 0 requête vers la sentinelle ; callback interne | Sentinelle touchée 1 fois | 200 | Sentinelle non touchée, callback interne OK | 200 | FAIL | PASS |
| SEC-API8-01 | API8 | Origine non autorisée : aucun `Access-Control-Allow-Origin` | I | En-tête absent | `Access-Control-Allow-Origin: *` (identity et workshop) | 200 | Préflight refusé, en-tête absent | 403 | FAIL | PASS |
| SEC-API8-02 | API8 | Origine autorisée : en-tête CORS correct | I | Origine reflétée | `*` au lieu de l'origine | 200 | `http://localhost:8889` | 200 | FAIL | PASS |
| SEC-API8-03 | API8 | Canari fictif absent des journaux du proxy Web | I | Absent | Présent 1 fois dans `docker logs crapi-web` (query string journalisée) | — | 0 occurrence dans `docker logs crapi-secure-web` | — | FAIL | PASS |
| SEC-API2-01 | API2 | JWT non signé (`alg=none`) rejeté | I | 401 | Jeton accepté | 200 | Refus | 401 | FAIL | PASS |
| SEC-API2-02 | API2 | JWT expiré / signé par une autre clé / HS256 rejetés | I | 401 pour les trois | expiré=200, autre clé=401, HS256=401 | 200 | 401, 401, 401 | 401 | FAIL | PASS |
| SEC-API2-03 | API2 | JWT RS256 valide accepté (non-régression) | I | 200 | Tableau de bord renvoyé | 200 | Tableau de bord renvoyé | 200 | PASS | PASS |
| SEC-API2-04 | API2 | API key générée avec expiration (`exp`) | I | `exp` présent | `exp` absent | 200 | `exp` présent | 200 | FAIL | PASS |
| SEC-API10-01 | API10 | Callback sortant vers sentinelle HTTPS auto-signée : certificat non fiable refusé | I | 0 requête vers la sentinelle | Sentinelle touchée 1 fois | 200 | Sentinelle non touchée | 200 | FAIL | PASS |
| SEC-API10-02 | API10 | Callback interne vérifié avec la CA locale | I | 200 et rapport interne créé | Callback interne non utilisé (destination client) | 200 | Callback interne OK | 200 | FAIL | PASS |

## Contrôles complémentaires

| ID | Contrôle | Résultat avant | Résultat après | Verdict |
|---|---|---|---|---|
| ENV-HEALTH | `GET /health` via le proxy Web | 200 | 200 | PASS / PASS |
| REC-01 | Healthcheck HTTPS avec la CA locale (`deploy/docker/certs/ca.crt`) | 200 sur `https://localhost:8443/health` | 200 sur `https://localhost:8444/health` | PASS / PASS |

Note sur SEC-API8-03 : le script renvoie `PENDING_LOG_CHECK` (le canari est envoyé dans la requête) ; le contrôle a été fait ensuite dans les journaux et consigné dans `baseline-log-canary.txt` (1 occurrence) et `secure-log-canary.txt` (0 occurrence).

## Synthèse (18 tests de sécurité, hors ENV-HEALTH)

| Indicateur | Avant (baseline) | Après (sécurisé) |
|---|---|---|
| Tests de sécurité exécutés | 18 | 18 |
| Réussis | 3 | 18 |
| Échoués | 15 | 0 |
| Taux de réussite | 16,7 % | 100 % |
| Contrôles de santé HTTP/HTTPS | 200 | 200 |

Par catégorie (réussis / total) :

| Catégorie | Avant | Après |
|---|---|---|
| API1 | 1/4 | 4/4 |
| API2 | 1/4 | 4/4 |
| API5 | 1/4 | 4/4 |
| API7 | 0/1 | 1/1 |
| API8 | 0/3 | 3/3 |
| API10 | 0/2 | 2/2 |

## Limites

- La baseline est constituée des images publiques `latest` (digests consignés) et non du commit `b5fc307` : les résultats « avant » décrivent ces images, pas une compilation du commit original.
- API3, API4, API6 et API9 ne sont pas évaluées.
- Les tests ciblent les six catégories traitées par les Missions 02 à 04 ; ils ne constituent pas une revue exhaustive de sécurité.
