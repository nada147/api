# Environnement de vérification

## Poste et dépôt

| Élément | Valeur observée |
|---|---|
| Date | 2026-12-22 |
| Système | Windows, terminal Git Bash |
| Dépôt | `C:\Users\zaidr\Documents\GitHub\api` (dossier ouvert dans VS Code) |
| Remote `origin` | `https://github.com/nada147/api.git` |
| Branche locale | `main` uniquement |
| Branches distantes | `origin/main` uniquement |
| HEAD | `7a9cff0e0edfb6ca14346ab83838df45b7c2eca5` |
| Message HEAD | `Publish clean project snapshot` |
| Nombre de commits | 1 (commit racine) |
| Étiquettes Git | aucune |
| État de l'arbre de travail (état final) | 3 fichiers suivis modifiés (correctifs minimaux) et livrables Mission 05 non suivis ; aucun commit |
| Commit `b5fc307…` dans le clone | absent (`git cat-file -t` en échec) |
| Branches `develop`, `secure-version` | absentes |

## Outils

| Outil | Version / état |
|---|---|
| Docker Engine | 28.5.1 |
| Docker Compose | v2.40.2-desktop.1 |
| Python | 3.12.10 |
| Java | 25 (javac 25) |
| Go | absent de l'hôte (tests Go exécutés dans le build Docker Community) |
| Node / npm / npx | présents |
| Newman | absent |
| OpenSSL | 3.5.9 |
| Git Bash | présent |

## Références Git et Docker (état final)

| Référence | État observé |
|---|---|
| Commit original `b5fc307f3e5f875809b095b771108ef342a33724` | Non présent dans le clone ; non utilisé pour la baseline |
| Images `crapi/*:latest` | Tirées depuis Docker Hub (digests dans `images-and-digests.txt`), non attribuées à `b5fc307` |
| Images `crapi/*:secure-7a9cff0` | 6 images construites localement depuis le snapshot (labels OCI `revision=7a9cff0…`) |
| Pile originale (`crapi-original`) | 10 services démarrés sur 8888/8443/30080/30443/8025/5508 (MCP original sur 5508 car le port 5500 est occupé par un autre processus non touché) |
| Pile sécurisée (`crapi-secure`) | 10 services démarrés sur 8889/8444/8026/5501 |
| Correctifs locaux appliqués | `WebSecurityConfig.java` (règle ADMIN sur DELETE vidéos admin), `requirements.txt` (SQLAlchemy==2.0.43), `chatbot/config.py` (CORS_ALLOWED_ORIGINS) |

## Limite d'interprétation

Les résultats documentés par la collègue décrivent son poste (`C:\Users\THINKPAD\API-Security-Project`). Ils ne sont pas reproductibles tels quels avec ce clone, qui ne contient qu'un instantané unique sans historique. La baseline locale utilise les images publiques `latest` ; elle ne prouve pas le comportement du commit `b5fc307`.
