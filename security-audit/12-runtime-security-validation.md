# 12 — Validation de sécurité runtime (Mission 05)

Date : 2026-12-22. Périmètre : laboratoire local uniquement (dépôt `C:\Users\zaidr\Documents\GitHub\api`).

## 1. Prérequis et état observé

| Prérequis | Résultat observé | Statut |
|---|---|---|
| Version originale disponible | Commit `b5fc307…` absent du clone. Baseline locale constituée avec les images publiques Docker Hub `latest` (digests consignés, sans attribution au commit). | Remplacé par les images `latest` (limite documentée) |
| Version sécurisée disponible | Sources sécurisées dans le snapshot `7a9cff0` (`main`). 3 correctifs minimaux appliqués localement (voir §3). | OK |
| Deux environnements Docker indépendants | Docker Engine 28.5.1. Projet `crapi-original` (8888/8443/8025/5508) et projet `crapi-secure` (8889/8444/8026/5501), réseaux et volumes distincts. | OK |
| Contremesures dans les images exécutées | 6 images `secure-7a9cff0` construites localement depuis le snapshot, labels OCI `revision=7a9cff0…`. | OK |
| Versions Git et identifiants d'images | Git : `7a9cff0e0edfb6ca14346ab83838df45b7c2eca5`. Digests/IDs dans `evidence/runtime/images-and-digests.txt`. | OK |
| Certificats TLS locaux | Générés avec le script du dépôt, 6 certificats vérifiés (CA/SAN). | OK |
| Configuration Compose | Originale et sécurisée résolues sans erreur (`config --quiet` code 0). | OK |

## 2. Déploiement et santé

| Pile | Services | HTTP | HTTPS (CA locale) |
|---|---|---|---|
| `crapi-secure` | 10 conteneurs : identity, community, workshop, gateway, postgres, mongo, chromadb, mailhog, web et chatbot. 8 healthy, chatbot et web en cours d'exécution. | `http://127.0.0.1:8889/health` → 200 | `https://localhost:8444/health` → 200 |
| `crapi-original` | 10 conteneurs (MCP sur 5508 par surcharge locale, le port 5500 étant occupé par un autre processus non touché). | `http://127.0.0.1:8888/health` → 200 | `https://localhost:8443/health` → 200 (validé en Python avec la CA locale) |

## 3. Correctifs minimaux appliqués

| Fichier | Correctif | Justification |
|---|---|---|
| `services/identity/.../config/WebSecurityConfig.java` | `.requestMatchers(HttpMethod.DELETE, "/identity/api/v2/admin/videos/**").hasRole("ADMIN")` | Ferme l'insuffisance API5 : un non-admin pouvait supprimer la vidéo d'un autre utilisateur. |
| `services/chatbot/requirements.txt` | `SQLAlchemy==2.0.43` | SQLAlchemy 2.1.10 non épinglé exigeait `psycopg` absent → crash au démarrage. |
| `services/chatbot/src/chatbot/config.py` | Ajout de `CORS_ALLOWED_ORIGINS` (liste lue depuis l'environnement) | `app.py` lisait `Config.CORS_ALLOWED_ORIGINS`, absent du fichier → crash au démarrage. |

Ces modifications sont locales, non commitées, et tracées par les labels d'image (`com.crapi.patch`). Aucun autre code applicatif n'a été modifié.

## 4. Tests de sécurité exécutés

Script : `evidence/runtime/runtime-security-tests.py` (18 tests + 1 contrôle de santé). Comptes fictifs créés à la volée, données synthétiques, deux sentinelles locales (HTTP 19999, HTTPS 19898 auto-signée), aucun système externe.

| Catégorie | Mécanisme attendu | Résultat avant (images `latest`) | Résultat après (pile sécurisée) |
|---|---|---|---|
| API1 | Contrôle du propriétaire | 1/4 (commandes d'un tiers, lecture anonyme et demandes Workshop d'un tiers accessibles) | 4/4 |
| API2 | Validation stricte JWT | 1/4 (`alg=none` accepté, expiré accepté, API key sans `exp`) | 4/4 |
| API5 | Rôles et permissions | 1/4 (vue mécanicien ouverte, demande d'autrui lue, vidéo admin supprimée par un non-admin) | 4/4 |
| API7 | Destination sortante | 0/1 (sentinelle touchée 1 fois) | 1/1 (0 requête vers la sentinelle, callback interne) |
| API8 | CORS et journaux | 0/3 (`Access-Control-Allow-Origin: *`, canari présent dans les journaux) | 3/3 (préflight non autorisé refusé, origine autorisée reflétée, canari absent) |
| API10 | Vérification TLS | 0/2 (sentinelle HTTPS touchée, callback interne non utilisé) | 2/2 (sentinelle non touchée, callback interne OK) |
| **Total** | | **3/18 (16,7 %)** | **18/18 (100 %)** |

Détail complet (attendu, HTTP avant/après, verdicts) : `evidence/runtime/runtime-test-matrix.md`.
Preuves : `baseline-runtime-security.json`, `secure-runtime-security.json`, `baseline-log-canary.txt` (1 occurrence), `secure-log-canary.txt` (0 occurrence).

## 5. Tests source exécutés sur les images sécurisées

| Suite | Résultat observé |
|---|---|
| Workshop : `crapi.mechanic.tests` + `crapi.merchant.tests` (conteneur sécurisé, `IS_TESTING=true`, `--noinput`) | 20 tests, OK |
| Workshop : `crapi.shop.order_access_tests` (invocation séparée) | 7 tests, OK |
| Test mocké API7 (`test_api7_destination_regression.py`, copié temporairement dans le conteneur) | 12 tests, OK (dont 7 tests `API7DestinationRegressionTest`) |
| Build Identity (`gradle build`, tâche `:test` incluse) | BUILD SUCCESSFUL |
| Build Community (tests Go dans l'image) | PASS : `TestServer_Home`, `TestAccessControlMiddlewareAllowsConfiguredOrigin`, `TestAccessControlMiddlewareRejectsUnconfiguredPreflight` |

Note : les deux invocations Workshop séparées évitent une pollution d'état entre `mechanic.tests` et `order_access_tests` dans un même processus (5 échecs transitoires `401 != 404` observés lors d'une exécution groupée, sans rapport avec le code applicatif).

## 6. Limites

- La baseline est constituée des images publiques `latest` (digests consignés) et non du commit `b5fc307` : les résultats « avant » décrivent ces images.
- API3, API4, API6 et API9 ne sont pas évaluées.
- Les tests Java et Go sont constatés via les journaux de build, sans compteur détaillé extrait.
- Aucune capture d'écran n'a été réalisée.

## 7. Conclusion

La validation de sécurité runtime de la Mission 05 est **exécutée**. Les six catégories ciblées passent de 3/18 à 18/18 tests réussis sur les piles locales. L'insuffisance API5 est corrigée et vérifiée (401 sur suppression vidéo par un non-admin, vidéo conservée). Ces résultats restent ciblés et ne permettent pas de conclure que l'application est sécurisée sur toute sa surface.
