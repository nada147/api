# Vérification de la baseline

## État Git observé

Vérification en lecture seule le 21/12/2026.

| Élément | Résultat |
|---|---|
| Checkout de travail | Branche `secure-version`, HEAD `b5fc307f3e5f875809b095b771108ef342a33724` |
| `origin/secure-version` | Même commit que HEAD |
| `develop` / `origin/develop` | Même commit `b5fc307f3e5f875809b095b771108ef342a33724` |
| Divergence `secure-version...origin/develop` | 0 / 0 commits |
| Diff unstaged dans le checkout courant | Aucun |
| Changements staged préexistants dans le checkout courant | Ajout `services/workshop/crapi/shop/order_access_tests.py`; modifications `services/workshop/crapi/shop/tests.py` et `services/workshop/crapi/shop/views.py` |
| Livrables Mission 01 | Non suivis par Git sous `project-documentation/`; laissés intacts |

`git worktree list` indique aussi un worktree existant `develop` sous `C:\Users\THINKPAD\API-Security-Project`. Il n'a pas été créé ni modifié pendant cette mission. Il n'est **pas une copie propre** : il a ses propres changements unstaged dans les fichiers Gradle Identity et des répertoires non suivis `project-documentation/` et `security-audit/`. Il ne doit donc pas servir de référence de code sans vérification/autorisation. Seul le commit immuable ci-dessus constitue la baseline proprement identifiable.

Les changements Workshop staged sont des corrections candidates à vérifier, pas une version sécurisée publiée. La revue statique a établi qu'ils ajoutent une garde JWT et un filtre par propriétaire sur la lecture de commande; le filtre reste dépendant du validateur JWT partagé, traité dans [02-vulnerability-inventory.md](02-vulnerability-inventory.md). Les tests n'ont pas été exécutés. Aucun fichier existant n'a été restauré, supprimé ou modifié par cette mission.

## Images et conteneurs en cours

Tous les services Compose étaient toujours démarrés lors de l'inspection; les services qui ont un healthcheck étaient `healthy`. Les images applicatives sont des tags mutables `latest`, créées le 22/09/2025. Les identifiants locaux ci-dessous permettent de reconnaître exactement la baseline observée :

| Image | ID immuable observé (préfixe) |
|---|---|
| `crapi/crapi-identity:latest` | `5d1db5b3ba8e` |
| `crapi/crapi-community:latest` | `8ba0c7eda86a` |
| `crapi/crapi-workshop:latest` | `d4d2d94d35a3` |
| `crapi/crapi-chatbot:latest` | `36d274d54182` |
| `crapi/crapi-web:latest` | `b27d246c646b` |
| `crapi/gateway-service:latest` | `97dade9daf0e` |

Les images ne portent pas de référence de commit du dépôt. Elles ne peuvent donc pas être considérées comme une compilation des sources de cette branche. Aucune image n'a été tirée, construite ou remplacée; aucun conteneur ni volume n'a été recréé ou supprimé.

## Méthode reproductible original / sécurisé

1. **Référence originale** : conserver le commit `b5fc307f3e5f875809b095b771108ef342a33724` comme baseline immutable; enregistrer ce SHA avec chaque résultat de test.
2. **Version sécurisée** : après autorisation de la phase d'implémentation, enregistrer les corrections sur `secure-version`, puis noter son SHA de commit. Ne pas déplacer `develop` ni écraser les changements staged existants.
3. **Comparer le code** : avant commit, `git diff --cached b5fc307f3e5f875809b095b771108ef342a33724`; après commit, `git diff b5fc307f3e5f875809b095b771108ef342a33724..secure-version`. Inclure le statut Git dans les preuves.
4. **Comparer les binaires** : ne pas se fier à `latest`; utiliser des tags propres à chaque commit et enregistrer les digests d'image, le SHA source et la version de Compose. Pour une future intégration, employer un nom de projet Compose et des volumes de test distincts afin de ne pas toucher à l'instance actuelle.
5. **Comparer les tests** : exécuter exactement le même plan de [04-security-test-plan.md](04-security-test-plan.md) sur baseline et version corrigée, avec comptes/fixtures fictifs. Consigner commit, digest, commande, résultat attendu et observé. Aucune de ces opérations de build/test n'a été effectuée dans cette mission.
