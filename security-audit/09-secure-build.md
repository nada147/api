# Mission 04 — Construction des images (état réel)

## Révisions

- Baseline originale conservée : `b5fc307f3e5f875809b095b771108ef342a33724`.
- Code sécurisé et Compose isolé : `a7c0266`.
- Normalisation des fins de ligne pour le build Identity sous Windows : `17dc76f`.
- Bundle CA Gateway provenant du builder, sans désactiver TLS : `125fdf3`.

## Images validées

| Service | Tag local | ID image | Révision source | Résultat |
|---|---|---|---|---|
| Community | `crapi/crapi-community:secure-a7c0266` | `sha256:28f9e97a3a2796c771f5425d90718dc545ea72074b7bb0f0c719ea25efe10a61` | `a7c0266` | Build réussi; `go test -v ./...` réussi, dont les tests CORS. |
| Web | `crapi/crapi-web:secure-a7c0266` | `sha256:2820d7ee15aa1ff3fbde9652b9407738286484724e035d2fee1036d4726dc8ac` | `a7c0266` | Build npm réussi. |
| Identity | `crapi/crapi-identity:secure-17dc76f` | `sha256:fd393308e99a81c4f7b4fd5a4ba7c45abf91cd96009261ccb856881d8f622287` | `17dc76f` | `gradle build` et `gradle bootJar` réussis; les tâches Gradle incluaient les tests. |
| Gateway | `crapi/gateway-service:secure-125fdf3` | `sha256:90e4bde8d375f1bd0a7a424f643b23ef509c00dc02e0d4a3bf44869c4bab8d5e` | `125fdf3` | `go build -v` réussi; bundle CA copié depuis l’étape Go. |

Ces tags et révisions sont ceux des builds réellement terminés. Les images Community/Web n’ont pas été reconstruites après leur validation.

## Restant à construire

- **Workshop** : build commencé avec `SERVER_PORT=8000`, puis arrêté pendant `pip wheel . --wheel-dir /app/wheels`. Aucune image finale n’a été produite.
- **Chatbot** : build non commencé.
- MailHog n’a pas été modifié; la configuration isolée réutilise `crapi/mailhog:latest`.

Les scripts `build-secure-images.ps1` et `deploy-secure.ps1` préparent une reprise reproductible. Ils n’ont pas été exécutés. Le script de build réutilise par retag les images validées lorsque les sources du service n’ont pas changé; il ne relance pas ces builds.

## Erreurs rencontrées

1. Le premier build Identity s’est arrêté dans `apt update` : `noble-updates` annonçait une date de validité future de 11 min 15 s. Ce n’était pas une erreur Gradle. La phase Gradle de cette tentative a été annulée par BuildKit.
2. Après la résolution de cette fenêtre APT, Gradle a signalé `spotlessJavaCheck` sur 98 fichiers : le dépôt avait des fins LF, mais `core.autocrlf=true` produisait des fichiers CRLF dans le worktree Windows. Le Dockerfile Identity normalise désormais les fins de ligne dans l’étape de build uniquement. Le build Gradle suivant a réussi.
3. Le premier Gateway build a rencontré des métadonnées APT Debian datées du futur. Le Dockerfile ne fait plus cette installation : il copie le bundle de CA du builder Go. La vérification TLS reste activée.

## Commandes de build terminées

Les commandes ont été lancées avec `docker build`, des tags versionnés et des labels `org.opencontainers.image.revision` / `org.opencontainers.image.version`. Les commandes réussies ciblaient les contextes `services/community`, `services/web`, `services/identity` et `services/gateway-service`. Les builds non terminés/non lancés ne sont pas déclarés comme réussis.
