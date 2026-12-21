# Résultats expérimentaux — baseline avant correction

## Version testée et isolement

- **Sources baseline** : commit Git `b5fc307f3e5f875809b095b771108ef342a33724`, HEAD original documenté. Un worktree detached temporaire a été créé depuis ce SHA; la branche `secure-version` et son index n'ont pas été changés.
- **Sources applicatives** : tests Workshop exécutés sur une copie temporaire de ce worktree, montée en lecture seule depuis l'hôte. La base PostgreSQL était un conteneur temporaire sur un réseau Docker privé, sans volume; elle a été détruite après les tests.
- **Identity** : tests exécutés avec Java 17 et Gradle Wrapper sur le même SHA; une classe de régression temporaire issue des tests sécurisés a été ajoutée au worktree détaché, pas au code applicatif.
- **Community** : tests Go exécutés dans `golang:1.21-alpine`, réseau désactivé et dépendances vendored.
- Aucun test n'a envoyé de requête à une cible externe. Les callbacks HTTP ont été simulés par des mocks.

## Images historiques et conteneurs

Le SHA source ne permet pas d'identifier les anciennes images par lui-même. Les conteneurs existants utilisaient les images `latest` suivantes, créées le 22/09/2025; aucun lien prouvant qu'elles ont été construites depuis le commit baseline n'a été trouvé.

| Service actif | Image active | ID immuable observé |
|---|---|---|
| Identity | `crapi/crapi-identity:latest` | `5d1db5b3ba8e02bc68711ec6fc4e35ed7cd8b87e63785ece9e7ff5b5e36c5260` |
| Community | `crapi/crapi-community:latest` | `8ba0c7eda86ae065a673f1fa554d0109a24f25c5a8d65097ae024e5ee715c54e` |
| Workshop | `crapi/crapi-workshop:latest` | `d4d2d94d35a31e211b04d5a771881f5ae13e358e8fa0804463ae3bace05dd815` |
| Chatbot | `crapi/crapi-chatbot:latest` | `36d274d54182a8baddba7ede17282035bb43ab9cb9cf87927e1fe7109901e0aa` |
| Web | `crapi/crapi-web:latest` | `b27d246c646bd33898e7d1d2095b6e7576c0993a7b81a73aa7386929493d7151` |
| Gateway | `crapi/gateway-service:latest` | `97dade9daf0e758547b1686e2d3303c8c9b79838167f728a9211f0ee1f4620b0` |

Une image supplémentaire `crapi/crapi-workshop:api1-local-b5fc307` (ID `b63f2ffecaad8a071fc392ba7161d5ab835986daafb3852e7d6d115832f4b977`) existe localement, créée le 14/12/2026 avec le label de révision `b5fc307...` et `crapi.local.worktree=modified`. Elle n'est pas l'image du conteneur Workshop actif; son label indique un worktree modifié. Elle n'a pas servi de référence baseline.

## Verdicts par catégorie

| Catégorie | Mécanisme / politique attendue | Observation réelle sur baseline | Verdict et preuve |
|---|---|---|---|
| API1 | Une ressource Workshop n'est visible que par son propriétaire ou un rôle explicitement autorisé. | Avec deux utilisateurs fictifs, le second a reçu en `200` la demande de service de l'autre compte sur son VIN. | **Confirmé expérimentalement** par échec du test de régression; voir [preuves](evidence/baseline-output.md). |
| API2 | Rejeter les JWT non signés/invalides; toute clé/API key doit expirer. | Les tests de régression Identity ont échoué sur l'acceptation d'un JWT non signé et l'absence d'expiration d'une API key générée. | **Confirmé expérimentalement** au niveau du validateur Java. Les autres variantes d'algorithme n'ont pas toutes été prouvées par ce run. |
| API5 | Les opérations mécanicien sont protégées par authentification et rôle/affectation. | Les requêtes d'un mécanicien non assigné et d'un utilisateur normal ont reçu `200` sur l'accès ciblé; un utilisateur sans propriété a aussi lu une demande via la route par VIN. | **Confirmé expérimentalement** pour ces routes Workshop, pas une matrice exhaustive de toutes les routes. |
| API7 | Le client ne choisit pas la destination sortante; les appels restent bornés à un service simulé. | Le mock `requests.get` a reçu la destination fournie par le client. Aucun appel réseau n'a été effectué. | **Confirmé expérimentalement** pour le choix de destination dans la vue Workshop. |
| API8 | CORS n'accorde pas l'accès à une origine inconnue; les journaux excluent les credentials et corps sensibles. | Django a répondu avec `Access-Control-Allow-Origin: *` pour `https://untrusted.invalid`. Le test Go a également observé `*` pour l'origine inconnue et pour l'origine allowlistée. Nginx baseline journalise `$request` et `$request_body`, expose `/debug/`; des logs applicatifs incluent des champs token. | CORS **confirmé expérimentalement**; exposition des logs **établie statiquement**, sans canari runtime. |
| API10 | Les clients vérifient la chaîne du certificat TLS. | Le mock de la vue Workshop a observé l'argument `verify=False`. Aucun handshake réseau avec certificat non fiable n'a été tenté. D'autres clients baseline contiennent également `verify=False`/`InsecureSkipVerify=true`. | **Configuration non sûre confirmée par test mocké et lecture statique**; acceptation d'un certificat non fiable au cours d'un handshake réel non testée. |

## Tests fonctionnels et Postman

- Suite Workshop baseline, sous-ensemble sans appels externes : **12 tests passés** (inscription mécanicien, parcours service/commentaire/rapport, limites et consultations fictives).
- Suite Identity historique : `gradlew.bat test --no-daemon` — **BUILD SUCCESSFUL** avant ajout temporaire des tests de régression.
- `go test -mod=vendor ./api/middlewares` sur baseline — compilation réussie; le package ne contenait pas de tests.
- La collection [05-crapi-fonctionnel.postman_collection.json](../project-documentation/05-crapi-fonctionnel.postman_collection.json) est un JSON valide avec 10 requêtes. Le binaire Postman/Newman n'était pas disponible. Le seul parcours HTTP exécuté était le GET en lecture seule `http://localhost:8888/health`, qui a répondu **200**. La suite Postman complète n'a pas été lancée : plusieurs requêtes créent des comptes, commandes ou publications et l'instance partagée ne doit pas être modifiée.

Les résultats bruts sans données de compte sont dans [evidence/baseline-output.md](evidence/baseline-output.md). Les assertions rejouables sont dans les scripts de preuve du dossier `evidence/`.

## Conclusion baseline

API1, API2, API5 et API7 ont produit des résultats expérimentaux sur les sources du commit indiqué; API8 CORS est aussi confirmé par réponse HTTP de test. L'exposition des journaux reste un constat statique; API10 confirme le paramètre client TLS par mock, pas un handshake. Les images historiques restent une référence distincte et non attribuée à ce SHA.
