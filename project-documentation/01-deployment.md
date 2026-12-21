# 01 — Vérification du déploiement

Le 14 décembre 2026, Docker Desktop exécutait déjà le projet Compose nommé `docker` depuis `deploy/docker/docker-compose.yml`. Docker Engine répondait en version **29.6.2**, et Compose en **v5.3.1**. Dix conteneurs étaient démarrés. Neuf étaient signalés `healthy`. Chatbot était démarré et sa sonde HTTP répondait, avec aucun contrôle de santé Docker déclaré pour ce conteneur.

| Contrôle local | Résultat |
| --- | --- |
| `http://127.0.0.1:8888/` | 200, point d’entrée Web |
| `http://127.0.0.1:8888/identity/health_check` | 200, routage vers Identity |
| `http://127.0.0.1:8888/community/home` | 200, routage vers Community |
| `http://127.0.0.1:8888/workshop/health_check/` | 200, routage vers Workshop |
| `http://127.0.0.1:8888/chatbot/genai/health` | 200, réponse `{"message":"OK"}` |
| `https://127.0.0.1:8443/health` | 200 avec `curl.exe -k`, qui désactive la vérification du certificat pour cette sonde |
| `http://127.0.0.1:8025/` | 200, interface MailHog |

## Commandes utilisées depuis la racine

```powershell
git status --short --branch
git log -1 --oneline
docker info --format '{{.ServerVersion}}'
docker compose version
docker compose ls
docker ps
docker compose -f deploy/docker/docker-compose.yml ps
docker compose -f deploy/docker/docker-compose.yml config --images
docker inspect crapi-chatbot crapi-web --format '{{.Name}} {{if .Config.Healthcheck}}{{.State.Health.Status}}{{else}}no-healthcheck{{end}}'
curl.exe -sS --max-time 8 -o NUL -w '%{http_code}\n' http://127.0.0.1:8888/
curl.exe -sS --max-time 8 -o NUL -w '%{http_code}\n' http://127.0.0.1:8888/identity/health_check
curl.exe -sS --max-time 8 -o NUL -w '%{http_code}\n' http://127.0.0.1:8888/community/home
curl.exe -sS --max-time 8 -o NUL -w '%{http_code}\n' http://127.0.0.1:8888/workshop/health_check/
curl.exe -sS --max-time 8 -w '\n%{http_code}\n' http://127.0.0.1:8888/chatbot/genai/health
curl.exe -ksS --max-time 8 -o NUL -w '%{http_code}\n' https://127.0.0.1:8443/health
curl.exe -sS --max-time 8 -o NUL -w '%{http_code}\n' http://127.0.0.1:8025/
```

Les ports hôte sont liés à `127.0.0.1`. Web publie `8888` et `30080` vers `80`, ainsi que `8443` et `30443` vers `443`. MailHog publie `8025` et Chatbot publie `5500` pour MCP. Les ports d’Identity, de Community, de Workshop, du concessionnaire et des bases restent sur le réseau Docker dans ce déploiement. Une mention comme `6060/tcp` dans `docker ps` décrit un port déclaré dans l’image, distinct du port applicatif Community configuré dans Compose.

La lecture statique porte sur `develop` au commit `b5fc307`. Le fichier `VERSION` indique `1.1.5`, tandis que Compose a résolu les images crAPI en `latest`. La correspondance exacte entre les binaires en cours et le commit local reste à établir. Les sondes valident la disponibilité et le routage observés. Les parcours avec compte, le transport MCP, les appels aux fournisseurs de modèles et la chaîne de confiance TLS restent sans vérification fonctionnelle.

Sources dans le dépôt — `README.md`, `VERSION`, `deploy/docker/docker-compose.yml`, `services/web/nginx.conf.template`, `services/chatbot/src/chatbot/chat_api.py`.
