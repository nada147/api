# 16 — Guide de démonstration pour la soutenance (Mission 05)

Date : 2026-12-22. Ce guide indique ce qui peut être montré aujourd'hui et les précautions à prendre.

## 1. État actuel à dire clairement

- Les deux piles locales sont démarrées et saines : `crapi-original` (8888/8443/8025/5508) et `crapi-secure` (8889/8444/8026/5501).
- La pile sécurisée est construite localement depuis le snapshot `7a9cff0` avec 3 correctifs minimaux non commités (API5, SQLAlchemy, CORS chatbot).
- La baseline utilise les images publiques Docker Hub `latest` (digests consignés) ; elle n'est pas attribuée au commit `b5fc307`.
- Résultats mesurés : sécurité 3/18 → 18/18 (16,7 % → 100 %) ; non-régression 9/9 avant et après ; canari absent des journaux sécurisés.
- Limites à annoncer : API3/4/6/9 non évaluées, captures d'écran non réalisées, tests Java/Go constatés via les journaux de build.

## 2. Démonstration statique (5 à 7 minutes)

| Étape | Action | Ce qu'il faut montrer | Observation attendue |
|---|---|---|---|
| 1 | Ouvrir le dépôt dans VS Code | `project-documentation/`, `security-audit/`, `verification-audit/` | Livrables présents |
| 2 | `git status --short` et `git log --oneline -3` | Un seul commit `7a9cff0`, 3 fichiers modifiés, livrables Mission 05 non suivis | Expliquer les correctifs locaux non commités |
| 3 | Ouvrir `WebSecurityConfig.java` | Règle `hasRole("ADMIN")` sur DELETE vidéos admin | Correctif API5 |
| 4 | Ouvrir `JwtProvider.java` | RS256 imposé, `exp`, `nbf`, vérification de signature | API2 |
| 5 | Ouvrir `merchant/views.py` | URL interne fixe, `verify=INTERNAL_CA_CERT`, `timeout=5` | API7 / API10 |
| 6 | Ouvrir `middlewares.go`, `nginx.conf.template`, `chatbot/config.py` | Allowlist CORS, `safe_access`, CORS depuis l'environnement | API8 + correctif Chatbot |
| 7 | Montrer `security-audit/evidence/runtime/runtime-test-matrix.md` et les deux SVG | 3/18 → 18/18, 9/9 fonctionnel, canari 1 → 0 | Résultats réels mesurés |

## 3. Démonstration avant/après en direct

### 3.1 Prérequis

1. Docker Desktop démarré (Engine 28.5.1).
2. Certificats locaux présents dans `deploy/docker/certs/` (ignorés par Git).
3. Ports 8888/8443/8025/8889/8444/8026 disponibles ; le port 5500 est occupé sur ce poste, le MCP original utilise 5508 via `/tmp/crapi-run/original-override.yml`.

### 3.2 Commandes utiles (Git Bash, depuis la racine du dépôt)

```bash
# État des piles
docker ps --filter "label=com.docker.compose.project=crapi-original" --format '{{.Names}}:{{.Status}}'
docker ps --filter "label=com.docker.compose.project=crapi-secure" --format '{{.Names}}:{{.Status}}'
curl -s -o /dev/null -w "original=%{http_code}\n" http://127.0.0.1:8888/health
curl -s -o /dev/null -w "secure=%{http_code}\n" http://127.0.0.1:8889/health
python -c "import requests; print('secure https', requests.get('https://localhost:8444/health', verify='deploy/docker/certs/ca.crt', timeout=10).status_code)"

# Rejouer les tests de sécurité (avant puis après)
python security-audit/evidence/runtime/runtime-security-tests.py --label baseline --mode before \
  --base-url http://127.0.0.1:8888 --mailhog-url http://127.0.0.1:8025 \
  --allowed-origin http://localhost:8888 \
  --output security-audit/evidence/runtime/baseline-runtime-security.json
python security-audit/evidence/runtime/runtime-security-tests.py --label secure --mode after \
  --base-url http://127.0.0.1:8889 --mailhog-url http://127.0.0.1:8026 \
  --allowed-origin http://localhost:8889 \
  --output security-audit/evidence/runtime/secure-runtime-security.json

# Rejouer les parcours fonctionnels (avant puis après)
python security-audit/evidence/runtime/runtime-functional-tests.py --label baseline --mode before \
  --base-url http://127.0.0.1:8888 --https-url https://localhost:8443 --mailhog-url http://127.0.0.1:8025 \
  --output security-audit/evidence/runtime/baseline-runtime-functional.json
python security-audit/evidence/runtime/runtime-functional-tests.py --label secure --mode after \
  --base-url http://127.0.0.1:8889 --https-url https://localhost:8444 --mailhog-url http://127.0.0.1:8026 \
  --output security-audit/evidence/runtime/secure-runtime-functional.json

# Tests source dans le conteneur sécurisé
docker exec -e IS_TESTING=true crapi-secure-workshop sh -c "cd /app && python manage.py test crapi.mechanic.tests crapi.merchant.tests --verbosity=1 --noinput"
docker exec -e IS_TESTING=true crapi-secure-workshop sh -c "cd /app && python manage.py test crapi.shop.order_access_tests --verbosity=1 --noinput"

# Canari dans les journaux Web (remplacer <CANARY> par la valeur du JSON de run)
docker logs crapi-secure-web 2>&1 | grep -c "rt_canary"
```

### 3.3 Interfaces à ouvrir

| Interface | URL | Pourquoi |
|---|---|---|
| Frontend sécurisé | `http://localhost:8889` | Inscription, connexion, navigation |
| Frontend sécurisé HTTPS | `https://localhost:8444` | Certificat local (CA locale) |
| Healthcheck direct | `http://localhost:8889/health` | Réponse 200 |
| MailHog sécurisé | `http://localhost:8026` | Courriels de test |
| Version originale | `http://localhost:8888` | Comparaison côte à côte |
| MailHog original | `http://localhost:8025` | Comparaison |

### 3.4 Scénarios et résultats attendus

| Scénario | Manipulation | Avant (8888) | Après (8889) |
|---|---|---|---|
| API1 | Deux comptes fictifs ; B lit la commande de A | 200 | 404 |
| API2 | Jeton `alg=none` ou expiré sur `/identity/api/v2/vehicle/vehicles` | 200 | 401 |
| API5 | Utilisateur normal sur `GET /workshop/api/mechanic/service_request/{id}` | 200 | 403 |
| API5 | Non-admin sur `DELETE /identity/api/v2/admin/videos/{id}` | 200 (vidéo supprimée) | 401 (vidéo conservée) |
| API7 | `contact_mechanic` avec `mechanic_api` vers sentinelle locale | sentinelle touchée | sentinelle non touchée, callback interne |
| API8 | Préflight avec `Origin: https://untrusted.invalid` | 200 + `*` | 403 sans `Access-Control-Allow-Origin` |
| API8 | Canari dans la query string | présent dans les logs Web | absent des logs Web |
| API10 | Callback vers sentinelle HTTPS auto-signée | sentinelle touchée | sentinelle non touchée |
| Non-régression | 9 parcours fonctionnels | 9/9 | 9/9 |

## 4. Captures d'écran à préparer (non encore réalisées)

1. `docker ps` des deux piles (noms et ports distincts).
2. Healthcheck HTTP/HTTPS des deux versions.
3. Réponses 404/401 API1/API2 sur la version sécurisée et 200 sur la version originale.
4. En-têtes CORS pour origine autorisée et refusée.
5. Sortie des tests de sécurité (3/18 puis 18/18).
6. Sortie `openssl verify` des certificats.

## 5. Message de conclusion à donner

« Les contremesures sont implémentées et validées en laboratoire local : 18 tests de sécurité sur 18 passent après correction, contre 3 sur 18 sur la baseline, et les 9 parcours fonctionnels restent opérationnels. L'insuffisance API5 a été corrigée. La baseline repose sur les images publiques `latest`, pas sur le commit `b5fc307`, et les catégories API3, API4, API6 et API9 n'ont pas été évaluées : ces résultats sont ciblés et ne permettent pas de conclure que l'application est sécurisée sur toute sa surface. »
