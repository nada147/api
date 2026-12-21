# Preuves de validation expérimentale

## Identifiants des tests et résultats

| ID | Catégorie | Test et précondition | Résultat baseline | Résultat des sources sécurisées | Portée de la preuve |
|---|---|---|---|---|---|
| E1 | API1 | Deux propriétaires fictifs; GET d'une demande Workshop associée à l'autre utilisateur. | Échec de la politique : `200` et ressource de l'autre compte présente. | Le même test d'accès propriétaire est passé dans le lot sécurisé. | Test Django sur base PostgreSQL isolée; aucune donnée de l'application active. |
| E2 | API2 | Tests `JwtProviderTest` pour RS256, JWT non signé et expiration d'API key. | 2 tests échoués : JWT non signé accepté; API key sans expiration. | Même classe `JwtProviderTest` : BUILD SUCCESSFUL. | Test unitaire Java; ne mesure pas l'Identity runtime. |
| E3 | API5 | Appel des méthodes mécanicien avec utilisateur normal ou mécanicien non assigné. | 2 tests échoués : ces deux rôles ont reçu `200` au lieu du refus attendu. | Les mêmes tests d'accès ont passé sur le checkout sécurisé. | Test Django avec identités et relations créées par fixtures. |
| E4 | API7 | Callback avec URL fictive fournie par le client; `requests.get` remplacé par un mock. | 2 tests échoués : destination client transmise au mock et `verify=False`. | Les deux tests ont passé sur les sources sécurisées : destination fixée serveur et vérification TLS activée. | Aucun accès réseau vers `callback.invalid`; n'affirme pas qu'une destination arbitraire a été contactée. |
| E5 | API8 | Requête GET simulée avec origine inconnue, puis origine déclarée. | CORS baseline a renvoyé `*`; tests Go d'origine non autorisée et origine déclarée échoués. Django Client : `status=404 allow_origin=*`. | Les deux tests Go CORS ont passé sur le code sécurisé. | Validation middleware et réponse Django; journalisation évaluée statiquement. |
| E6 | API10 | Inspection du paramètre TLS du callback via mock; certificats locaux sécurisés vérifiés séparément. | Le mock a capturé `verify=False`; pas de handshake baseline. | Le mock a capturé une vérification activée; chaînes/SAN des certificats sécurisés vérifiés dans la mission précédente. | Configuration effective au point d'appel, pas preuve d'un échange TLS réel. |
| E7 | Fonctionnel | Requêtes de lecture/health fictives. | GET `/health` actif : `200`; suite Workshop isolée : 12 tests passés. | Tests ciblés de non-régression déjà passés sur source sécurisée. | Le GET actif ne modifie pas les données; aucun parcours Postman mutateur n'a été envoyé à l'instance partagée. |

## Environnement de preuve

- Baseline : worktree detached temporaire de `b5fc307f3e5f875809b095b771108ef342a33724`.
- Workshop : image de runtime de test existante avec les sources baseline montées en lecture seule puis copiées dans le système de fichiers éphémère du conteneur. Base PostgreSQL éphémère sur réseau Docker privé; tous les conteneurs/réseaux de test ont été supprimés après exécution.
- Callback : mock Python en mémoire; aucun appel externe ou vers un service sensible.
- Go : image `golang:1.21-alpine`, réseau désactivé et modules vendor.
- Identity : Java 17 et Gradle Wrapper; test de régression temporaire isolé dans le worktree détaché.
- Sources sécurisées : mêmes tests ciblés sur le working tree courant, non commité. Ils ne représentent pas une image Docker sécurisée.

## Scripts et sorties conservés

- [community_cors_regression_test.go](evidence/community_cors_regression_test.go) : deux tests CORS utilisés sur les sources baseline et sécurisées.
- [test_api7_destination_regression.py](evidence/test_api7_destination_regression.py) : test du callback avec mock, utilisé avant/après.
- [probe_cors_baseline.py](evidence/probe_cors_baseline.py) : sonde Django Client locale pour reproduire la réponse CORS baseline.
- [baseline-output.md](evidence/baseline-output.md) : extraits des sorties réelles baseline.
- [secure-source-output.md](evidence/secure-source-output.md) : extraits des sorties réelles sur sources sécurisées.

Les résultats n'incluent ni mot de passe, ni jeton, ni certificat privé. Les credentials de conteneur étaient des valeurs de fixture éphémères et ne sont pas consignés.
