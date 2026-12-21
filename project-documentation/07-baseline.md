# 07 — Référence locale pour la revue de sécurité

Revue du **14 décembre 2026**. `develop` et `secure-version` pointent vers `b5fc307f3e5f875809b095b771108ef342a33724`. Le fichier `VERSION` indique `1.1.5`. Quatre fichiers suivis du wrapper Gradle d’Identity présentent les modifications déjà signalées en mission 02. Le Dockerfile Identity appelle Gradle depuis son image de build. Il ne copie pas le wrapper local. Les écarts ont été relevés sans intervenir sur ces fichiers.

| Service | Image du conteneur | Digest local | État observé |
| --- | --- | --- | --- |
| Identity | `crapi/crapi-identity:latest` | `sha256:5d1db5b3ba8e02bc68711ec6fc4e35ed7cd8b87e63785ece9e7ff5b5e36c5260` | `healthy` |
| Workshop | `crapi/crapi-workshop:latest` | `sha256:d4d2d94d35a31e211b04d5a771881f5ae13e358e8fa0804463ae3bace05dd815` | `healthy` |

`git rev-parse`, `docker compose ps`, `docker inspect` et `docker image inspect` ont permis de relever ces informations. Le label `org.opencontainers.image.revision` est absent pour les deux images exécutées. Les digests identifient les images locales. La correspondance avec le code local reste indéterminée.

## Corrections à valider

| Catégorie | Contrôle manquant dans le code | Proposition | État |
| --- | --- | --- | --- |
| API1:2023 | Workshop lit une commande sans vérifier son propriétaire | Authentifier la demande puis filtrer par identifiant et propriétaire avant tout traitement | Constat statique |
| API2:2023 | Identity ne garantit pas l’intégrité et la validité du JWT sur tous les chemins examinés | Valider signature et claims selon un profil configuré, puis utiliser l’identité validée | Constat statique |
| API5:2023 | La suppression administrative de vidéo ne vérifie pas le rôle | Exiger `ROLE_ADMIN` sur cette opération dans Spring Security | Constat statique |

Aucune vulnérabilité n’a été confirmée par exécution. Les preuves disponibles avant correction sont les références au code et aux tests existants. Les dossiers de revue indiquent les résultats attendus après correction. Aucun identifiant sensible ni jeton n’a été collecté.

Pour tenir deux jours, commencer par la validation des JWT et la lecture des commandes le premier jour. Le deuxième jour sert à protéger la suppression administrative, lancer les tests de non-régression sur la version corrigée et documenter les résultats. Si le temps manque, terminer les deux premiers scénarios et consigner l’état du troisième.

## Reconstruction proposée après validation

Depuis une copie de travail sur `secure-version` contenant les corrections à compiler, exécuter les commandes PowerShell depuis la racine. Le tag dédié évite de remplacer les tags `latest`. Le label `org.opencontainers.image.revision` identifie le commit de la copie de travail. Le label `crapi.local.worktree` indique si les répertoires sources des images diffèrent de ce commit. Pour une version corrigée sans commit, conserver aussi le relevé du diff utilisé pour le build avec les éléments du rapport.

```powershell
$crapiRevision = git rev-parse HEAD
$crapiBuildTag = "secure-local-$(Get-Date -Format yyyyMMdd-HHmmss)"
$crapiSourceChanges = git status --porcelain -- services/identity services/workshop
$crapiWorktree = if ($crapiSourceChanges) { 'modified' } else { 'clean' }

docker build --label "org.opencontainers.image.revision=$crapiRevision" --label "crapi.local.worktree=$crapiWorktree" -t "crapi/crapi-identity:${crapiBuildTag}" services/identity
if ($LASTEXITCODE -ne 0) { throw 'Échec du build Identity' }
docker build --label "org.opencontainers.image.revision=$crapiRevision" --label "crapi.local.worktree=$crapiWorktree" -t "crapi/crapi-workshop:${crapiBuildTag}" services/workshop
if ($LASTEXITCODE -ne 0) { throw 'Échec du build Workshop' }
```

`deploy/docker/docker-compose.yml` interpole `VERSION` pour les images et contient des dépendances de démarrage. Dans la session PowerShell, limiter la recréation aux deux services et attendre la disponibilité d’Identity avant de recréer Workshop. Exécuter cette procédure sur le même projet Compose que celui observé.

```powershell
$crapiPreviousVersion = [Environment]::GetEnvironmentVariable('VERSION', 'Process')
try {
    $env:VERSION = $crapiBuildTag
    docker compose -f deploy/docker/docker-compose.yml up -d --no-deps --pull never --wait crapi-identity
    if ($LASTEXITCODE -ne 0) { throw 'Identity indisponible après recréation' }
    docker compose -f deploy/docker/docker-compose.yml up -d --no-deps --pull never --wait crapi-workshop
    if ($LASTEXITCODE -ne 0) { throw 'Workshop indisponible après recréation' }
    docker compose -f deploy/docker/docker-compose.yml ps crapi-identity crapi-workshop
} finally {
    [Environment]::SetEnvironmentVariable('VERSION', $crapiPreviousVersion, 'Process')
}
```

Puis vérifier les deux identifiants d’image chargés avec `docker inspect`, la santé via Nginx et les parcours normaux avec la collection Postman. Les volumes sont conservés. Une fois l’émetteur modifié, les tests repartiront d’une connexion fraîche. Le pipeline de reconstruction et les tests sont des étapes prévues après validation.

Sources locales — `VERSION`, `deploy/docker/docker-compose.yml`, `services/identity/Dockerfile`, `services/identity/build-image.bat`, `services/workshop/Dockerfile`, `services/workshop/build-image.bat`.
