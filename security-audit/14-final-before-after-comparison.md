# 14 — Comparaison finale avant / après (Mission 05)

Date : 2026-12-22. Toutes les valeurs de cette comparaison viennent des observations locales réelles (piles `crapi-original` et `crapi-secure`).

## 1. Références des versions

| Élément | Avant (baseline locale) | Après (sécurisé local) |
|---|---|---|
| Code source | Images publiques Docker Hub `latest` (digests consignés) ; commit `b5fc307` absent du clone, **non attribué** | Snapshot `7a9cff0e0edfb6ca14346ab83838df45b7c2eca5` + 3 correctifs minimaux locaux non commités |
| Images | `crapi/*:latest` (tire le 2026-12-22) | `crapi/*:secure-7a9cff0` (6 images construites localement, labels OCI `revision=7a9cff0…`) |
| Conteneurs | Projet `crapi-original`, ports 8888/8443/8025/5508 | Projet `crapi-secure`, ports 8889/8444/8026/5501 |
| Correctifs | Aucun | `hasRole("ADMIN")` sur DELETE vidéos admin ; `SQLAlchemy==2.0.43` ; `CORS_ALLOWED_ORIGINS` dans `chatbot/config.py` |

## 2. Résultats avant / après par catégorie (mesurés)

| Catégorie | Avant — observé (images `latest`) | Après — observé (pile sécurisée `7a9cff0`) | Verdict |
|---|---|---|---|
| API1 — propriétaire | Commande d'un tiers lue (200), lecture anonyme (200), 1 demande de service d'autrui visible | 404, 401, 0 demande visible ; propriétaire 200 | 1/4 → 4/4 |
| API2 — JWT | `alg=none` accepté (200), jeton expiré accepté (200), API key sans `exp` | 401 pour `alg=none`, expiré, autre clé, HS256 ; API key avec `exp` ; jeton valide 200 | 1/4 → 4/4 |
| API5 — rôles | Vue mécanicien ouverte à un utilisateur normal (200), mécanicien non assigné lit la demande (200), vidéo admin supprimée par un non-admin (200) | 403, 404, 401 avec vidéo conservée ; suppression anonyme 401 | 1/4 → 4/4 |
| API7 — sortie | Sentinelle locale touchée 1 fois (`mechanic_api` choisi par le client) | 0 requête vers la sentinelle, callback interne 200 | 0/1 → 1/1 |
| API8 — CORS/logs | `Access-Control-Allow-Origin: *` (identity, workshop), origine autorisée non reflétée, canari journalisé (1 occurrence) | Préflight non autorisé refusé (403, sans ACAO), origine autorisée reflétée (`http://localhost:8889`), canari absent (0 occurrence) | 0/3 → 3/3 |
| API10 — TLS | Sentinelle HTTPS auto-signée touchée 1 fois, callback interne non utilisé | Sentinelle non touchée, callback interne vérifié avec la CA locale (200) ; HTTPS 8444 valide avec la CA | 0/2 → 2/2 |

## 3. Indicateurs quantitatifs (résultats réels locaux)

| Indicateur | Avant | Après |
|---|---|---|
| Tests de sécurité prévus | 18 | 18 |
| Tests de sécurité exécutés | 18 | 18 |
| Tests de sécurité réussis | 3 | 18 |
| Tests de sécurité échoués | 15 | 0 |
| Taux de réussite sécurité | 16,7 % | 100 % |
| Parcours de non-régression exécutés | 9 | 9 |
| Taux de non-régression fonctionnelle | 100 % | 100 % |
| Contremesures validées en runtime | 0 / 6 | 6 / 6 |
| Contremesures présentes dans le code sécurisé | 6 / 6 (API5 incomplète) | 6 / 6 (API5 corrigée) |
| Tests source Workshop (sécurisé) | non exécutés | 27 / 27 |
| Tests mockés API7 (sécurisé) | non exécutés | 12 / 12 |
| Canari dans les journaux Web | 1 occurrence | 0 occurrence |

### Graphiques

- [Tests runtime avant / après](evidence/runtime/runtime-tests-status.svg)
- [Contremesures : présence statique / validation runtime](evidence/runtime/countermeasure-validation.svg)

## 4. Niveaux de preuve

| Niveau | Avant | Après |
|---|---|---|
| Constat statique | Documentation Mission 01 non reproduite | Vérifié sur le snapshot : 6 contremesures, 1 insuffisance API5 corrigée |
| Test unitaire / mocké | Documenté par la collègue ; non exécuté sur la baseline locale | Workshop 27/27, API7 mocké 12/12, Gradle `:test` OK, Go PASS |
| Test d'intégration HTTP | 18 tests sécurité + 9 parcours fonctionnels exécutés | 18 tests sécurité + 9 parcours fonctionnels exécutés |
| Canari journaux | Présent dans les logs Nginx | Absent |
| Capture d'écran | Non disponible | Non réalisée (limite) |

## 5. Limites de la comparaison

- La baseline est constituée des images publiques `latest` (digests consignés) et non du commit `b5fc307` : les chiffres « avant » décrivent ces images.
- Les images `latest` sont des tags mutables ; les digests exacts sont dans `evidence/runtime/images-and-digests.txt`.
- API3, API4, API6 et API9 ne sont pas évaluées.
- Les correctifs locaux ne sont pas commités.

## 6. Conclusion

La comparaison avant/après est **démontrée expérimentalement en laboratoire local** : le taux de réussite des 18 tests de sécurité passe de 16,7 % à 100 %, avec 9/9 parcours fonctionnels conservés avant et après. Ces résultats portent sur les images publiques `latest` en baseline et sur le snapshot `7a9cff0` corrigé localement, pas sur le commit `b5fc307`.
