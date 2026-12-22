# Rapport final de vérification — Missions 01 à 05

Date : 2026-12-22
Dépôt audité : `C:\Users\zaidr\Documents\GitHub\api` (dossier ouvert dans VS Code)
Auditeur : Freebuff (vérification locale ; validation runtime exécutée en laboratoire local)

## 1. Synthèse

Le dépôt cloné contient un **instantané unique** : branche `main`, commit `7a9cff0e0edfb6ca14346ab83838df45b7c2eca5`, message `Publish clean project snapshot`. Les livrables des Missions 01 à 04 sont présents, ainsi que les sources sécurisées. Le commit original `b5fc307…` et les branches `develop` / `secure-version` ne sont pas dans le clone ; la baseline locale a donc été constituée avec les images publiques Docker Hub `latest` (digests consignés, sans attribution au commit).

La validation runtime de la Mission 05 a été **exécutée sur deux piles locales isolées** :
- `crapi-original` (ports 8888/8443/8025/5508), 10 services ;
- `crapi-secure` (ports 8889/8444/8026/5501), 10 services, 6 images construites localement depuis le snapshot avec 3 correctifs minimaux.

Résultats mesurés : sécurité **3/18 → 18/18** tests réussis (16,7 % → 100 %) ; non-régression fonctionnelle **9/9 avant et après** ; canari présent dans les journaux Web avant (1 occurrence), absent après (0 occurrence) ; tests source sécurisés : Workshop 27/27, API7 mocké 12/12, Gradle `:test` OK, Go PASS.

## 2. Vérification du dépôt Git

| Élément | Résultat observé | Statut |
|---|---|---|
| Remote `origin` | `https://github.com/nada147/api.git` | — |
| Branches locales / distantes | `main` / `origin/main` uniquement | `develop` et `secure-version` absentes |
| Historique | 1 commit racine `7a9cff0` (`Publish clean project snapshot`) | Pas d'historique avant/après |
| Étiquettes | aucune | — |
| Arbre de travail (final) | 3 fichiers suivis modifiés (correctifs minimaux) et livrables Mission 05 non suivis | Aucun commit |
| Commit `b5fc307…` | absent du clone | Non attribuable ici |
| Images Docker crAPI | `latest` (publiques, digests consignés) + 6 images `secure-7a9cff0` construites localement | Présentes |
| Conteneurs crAPI | 2 piles de 10 services (`crapi-original`, `crapi-secure`) | Démarrées et saines |

## 3. Vérification Mission 01 — Architecture et cartographie

| Contrôle | Constat | Verdict |
|---|---|---|
| Architecture microservices et technologies | `project-documentation/01-architecture.md`, `02-architecture.md`, `03-microservices.md` : Web Nginx/OpenResty, Identity Spring Boot/Java, Community Go, Workshop Django DRF, Chatbot Quart, Gateway Go, PostgreSQL/MongoDB/ChromaDB/MailHog. Cohérent avec `deploy/docker/docker-compose.yml` et les Dockerfiles. | Cohérent |
| Cartographie des API | `02-api-inventory.md`, `04-api-inventory.md` : inventaire détaillé Identity/Community/Workshop/Chatbot. Compteurs OpenAPI vérifiés : 40 chemins, 44 opérations, 22 schémas. | Cohérent |
| Mécanismes de sécurité existants | `03-security-mechanisms.md`, `05-authentication-authorization.md` : TLS, JWT, BCrypt, CORS, journalisation, secrets. Constats cohérents avec le code. | Cohérent |
| Checklist OWASP API Top 10 2023 | `04-security-checklist.md` : les 10 catégories sont évaluées. | Présente |
| Collection Postman | `05-crapi-fonctionnel.postman_collection.json` (10 requêtes, JSON valide). | Présente |
| Références de version | Les documents citent `develop`/`secure-version`/`b5fc307` et des digests d'images absents du clone. | Non reproductible |

**Statut Mission 01 : terminée et vérifiée.** Livrables présents et cohérents avec le code source ; seules les références Git/Docker d'origine ne sont pas reproductibles dans ce clone.

## 4. Vérification Mission 02 — Audit et contremesures

Fichiers présents : `01-BOLA.md`, `02-Broken-Authentication.md`, `03-BFLA.md`, `02-vulnerability-inventory.md`, `03-risk-assessment.md`, `04-API1-implementation.md`, `05-remediation-plan.md`.

| Catégorie | Mécanisme dans le code sécurisé | Preuve runtime locale | Insuffisance / limite |
|---|---|---|---|
| API1 | `OrderControlView.get` : `@jwt_auth_required` + `get_object_or_404(Order, id=order_id, user=user)`. Vues VIN/demandes filtrées par propriétaire ou mécanicien assigné. | 4/4 tests PASS (404 tiers, 401 anonyme, 0 demande visible) ; 20 tests Workshop OK | Aucune |
| API2 | `JwtProvider.validateJwtToken` : `SignedJWT`, `RS256` imposé, `sub` non vide, `exp` obligatoire/futur, `nbf` contrôlé, vérification `RSASSAVerifier` ; API key avec expiration. | 4/4 tests PASS (`alg=none`, expiré, autre clé, HS256 → 401 ; API key avec `exp`) ; Gradle `:test` OK | Aucune |
| API5 | Workshop : rôle `MECH` vérifié sur les vues mécanicien, requêtes filtrées par propriétaire/affectation. Identity : règle `hasRole("ADMIN")` ajoutée sur `DELETE /identity/api/v2/admin/videos/**`. | 4/4 tests PASS (403 vue mécanicien, 404 mécanicien non assigné, 401 + vidéo conservée pour non-admin, 401 anonyme) ; 7 tests `order_access_tests` OK | Insuffisance initiale corrigée localement (non commitée) |
| API7 | `merchant/views.py` : URL construite depuis `WORKSHOP_INTERNAL_URL`, `timeout=5`, `allow_redirects=False`, `verify=INTERNAL_CA_CERT` ; `mechanic_api` n'est plus la destination. | 1/1 test PASS (0 requête vers la sentinelle, callback interne 200) ; 12 tests mockés OK dont 7 API7 | Aucune |
| API8 | CORS allowlist (Community `CORS_ALLOWED_ORIGINS`, Workshop `CORS_ORIGIN_ALLOW_ALL=False`, Identity `@CrossOrigin`, Chatbot `CORS_ALLOWED_ORIGINS`). Nginx `safe_access` sans query string. | 3/3 tests PASS (préflight non autorisé 403, origine autorisée reflétée, canari absent des journaux sécurisés) ; Go CORS PASS | Correctif CORS Chatbot ajouté localement |
| API10 | Clients Python/chatbot : `verify=INTERNAL_CA_CERT` ; Community `MinVersion TLS1.2` + `RootCAs` ; Nginx `proxy_ssl_verify on` ; Gateway `ListenAndServeTLS`. | 2/2 tests PASS (sentinelle HTTPS auto-signée non touchée, callback interne 200) ; HTTPS 8444 valide avec la CA locale ; 6 certificats vérifiés | Aucune |

**Statut Mission 02 : terminée et vérifiée.** Les six contremesures sont présentes et validées en runtime local. Réserve : la baseline repose sur les images publiques `latest` (pas `b5fc307`) et les correctifs locaux ne sont pas commités.

## 5. Vérification Mission 03 — Tests expérimentaux

| Élément | Constat |
|---|---|
| Livrables | `04-security-test-plan.md`, `06-baseline-test-results.md`, `07-security-test-evidence.md`, `08-before-after-comparison.md` présents ; `13-regression-test-results.md` et `14-final-before-after-comparison.md` complètent avec les résultats locaux. |
| Tests unitaires | Workshop : 27/27 OK (20 + 7) sur le conteneur sécurisé. Identity : Gradle `:test` inclus dans un build réussi. Community : 3 tests Go PASS dans le build. |
| Tests mockés | API7 : 12/12 OK (dont 7 `API7DestinationRegressionTest`) ; `order_access_tests` : 7/7. |
| Tests d'intégration HTTP | 18 tests de sécurité + 9 parcours fonctionnels exécutés sur les deux piles ; résultats JSON et journaux dans `security-audit/evidence/runtime/`. |
| Reproductibilité | Le commit `b5fc307` reste absent ; la baseline locale utilise les images publiques `latest` (digests consignés). Aucune capture d'écran. |

**Statut Mission 03 : terminée et vérifiée.** Les tests ont été rejoués localement avant/après. Réserves : baseline non attribuée à `b5fc307`, absence de captures d'écran, compteurs Java/Go non extraits en détail.

## 6. Vérification Mission 04 — Déploiement sécurisé

| Élément | Constat local |
|---|---|
| Dockerfiles | Présents pour identity, community, workshop, chatbot, web, gateway, mailhog. |
| Docker Compose original | 10 services, résolution valide (code 0), pile `crapi-original` déployée sur 8888/8443/30080/30443/8025/5508. |
| Docker Compose sécurisé | Projet `crapi-secure`, réseau et volumes dédiés, ports 8889/8444/8026/5501 sur 127.0.0.1, résolution valide (code 0), pile déployée. |
| Certificats TLS | 6 certificats vérifiés (CA + SAN) ; HTTPS 8444/8443 → 200 avec la CA locale. |
| Images sécurisées | 6 images `secure-7a9cff0` construites localement (IDs et labels dans `evidence/runtime/images-and-digests.txt`). |
| Validation fonctionnelle | 9/9 parcours réussis avant et après ; 27 tests Workshop, 12 tests API7, Gradle et Go OK. |

**Statut Mission 04 : terminée et vérifiée.** Les 6 images sont construites, la pile sécurisée est déployée et validée. Réserves : 3 correctifs locaux non commités, scripts `build-secure-images.ps1`/`deploy-secure.ps1` non utilisés (tags absents), surcharge locale pour le port 5500.

## 7. Vérification Mission 05 — Validation runtime

| Élément | Constat |
|---|---|
| Livrables | `12-runtime-security-validation.md` à `16-demonstration-guide.md` rédigés avec les résultats réels ; `security-audit/evidence/runtime/` complet. |
| Validation sécurité | 18 tests : 3/18 avant (16,7 %), 18/18 après (100 %). Canari : 1 occurrence avant, 0 après. |
| Non-régression | 9/9 parcours avant et après (100 %). |
| Indicateurs | Chiffres réels dans `14-final-before-after-comparison.md` ; graphiques `runtime-tests-status.svg` et `countermeasure-validation.svg` mis à jour. |
| Guide de soutenance | `16-demonstration-guide.md` mis à jour avec commandes et résultats attendus. |

**Statut Mission 05 : terminée et vérifiée.** Réserves : API3, API4, API6 et API9 non évaluées ; captures d'écran non réalisées ; baseline = images publiques `latest`.

## 8. Tableau récapitulatif demandé

| Mission | Livrables présents | Implémentation vérifiée | Tests réalisés | Éléments manquants | Statut |
|---|---|---|---|---|---|
| Mission 01 — Architecture et cartographie | Oui : documents d'architecture, inventaires, checklist OWASP, collection Postman | Oui, statiquement : architecture, technologies, compteurs OpenAPI (40/44/22), inventaire cohérents avec le code | Contrôles statiques : `py_compile` OK, JSON valide, compteurs vérifiés | Références `develop`/`secure-version`/`b5fc307` et digests d'images d'origine absents du clone | terminée et vérifiée |
| Mission 02 — Audit et contremesures | Oui : 7 documents d'audit, 6 contremesures dans le code | Oui : API1, API2, API7, API8, API10 conformes ; insuffisance API5 corrigée (`hasRole("ADMIN")`) | Runtime : 18/18 tests sécurité PASS après correction ; 27 tests Workshop, 12 tests API7, Gradle `:test` OK, Go PASS | Correctifs locaux non commités ; baseline = images publiques `latest`, non attribuées à `b5fc307` | terminée et vérifiée |
| Mission 03 — Tests expérimentaux | Oui : plan, résultats, preuves, scripts | Oui : scripts exécutés sur les piles locales | 18 tests sécurité avant/après, 9 parcours fonctionnels avant/après, suites Workshop/API7/Java/Go | Commit baseline `b5fc307`, captures d'écran, compteurs détaillés Java/Go | terminée et vérifiée |
| Mission 04 — Déploiement sécurisé | Oui : Dockerfiles, Compose original et sécurisé, certificats, images | Oui : 6 images `secure-7a9cff0` construites localement ; pile `crapi-secure` déployée et saine | Résolution Compose ×2, TLS 6/6, healthchecks HTTP/HTTPS 200, 9/9 parcours fonctionnels, tests source | Scripts PowerShell non utilisés (tags absents) ; surcharge locale pour le port 5500 | terminée et vérifiée |
| Mission 05 — Validation runtime | Oui : `12` à `16` et `evidence/runtime/` complets | Oui : avant/après mesurés, canaris vérifiés, indicateurs et graphiques à jour | 18 tests sécurité (3/18 → 18/18), 9/9 fonctionnel avant/après, canari 1 → 0, tests source 27/27 + 12/12 | API3/4/6/9 non évaluées ; captures d'écran non réalisées ; baseline `latest` non attribuée à `b5fc307` | terminée et vérifiée |

Légende : **terminée et vérifiée** = livrables présents, implémentation contrôlée et tests exécutés localement, avec réserves indiquées.

## 9. Preuves principales

- `security-audit/evidence/runtime/runtime-test-matrix.md` : matrice des 18 tests avant/après.
- `security-audit/evidence/runtime/baseline-runtime-security.json` / `secure-runtime-security.json` : résultats JSON.
- `security-audit/evidence/runtime/baseline-runtime-functional.json` / `secure-runtime-functional.json` : 9/9 avant/après.
- `security-audit/evidence/runtime/baseline-log-canary.txt` / `secure-log-canary.txt` : canari 1 occurrence → 0.
- `security-audit/evidence/runtime/images-and-digests.txt` : digests et labels OCI.
- `security-audit/evidence/runtime/secure-build-summary.txt`, `secure-workshop-tests.log`, `secure-workshop-xml-summary.txt`, `secure-api7-mocked-tests.log` : builds et tests source.
- `security-audit/evidence/runtime/runtime-tests-status.svg`, `countermeasure-validation.svg` : graphiques.
- `security-audit/12-runtime-security-validation.md` à `16-demonstration-guide.md`.
- `verification-audit/final-verification-report.md` : ce rapport.

## 10. Réserves et actions non bloquantes

1. **Historique Git absent** : un seul commit, pas de `develop`, pas de `secure-version`, pas de `b5fc307` dans le clone. La baseline locale = images publiques `latest` (digests consignés).
2. **Correctifs locaux non commités** : `WebSecurityConfig.java`, `requirements.txt`, `chatbot/config.py`. À relire et commiter dans une branche dédiée.
3. **Captures d'écran** : non réalisées ; commandes et résultats attendus fournis dans `16-demonstration-guide.md`.
4. **Couverture** : API3, API4, API6 et API9 non évaluées.
5. **Outils** : Newman absent ; collections Postman non rejouées (parcours équivalents couverts par le script Python).
6. **Réserve de démonstration** : les images `latest` sont des tags mutables ; utiliser les digests consignés pour reconnaître la baseline testée.

## 11. Bilan

Les Missions 01 à 05 sont terminées et vérifiées localement. La validation runtime démontre une amélioration mesurée sur le périmètre ciblé : 3/18 → 18/18 tests de sécurité réussis, 9/9 parcours fonctionnels conservés, canari absent des journaux sécurisés, insuffisance API5 corrigée. Le projet est prêt pour une soutenance présentant ces résultats réels avec leurs limites explicites (baseline `latest` non attribuée à `b5fc307`, API3/4/6/9 hors périmètre, correctifs locaux non commités, captures non réalisées).
