# API2:2023 — Vérification du JWT par Identity

**Service et opérations** — Identity, `POST /identity/api/auth/verify` et `GET /identity/api/v2/user/dashboard`. Le premier participe à la vérification des sessions Workshop.

**Attendu** — Une session de compte repose sur un jeton d’accès signé par Identity, prévu pour le service et encore valable. Un jeton absent ou rejeté sur une route protégée conduit à 401.

**Constat avant correction** — `JwtProvider.validateJwtToken` accepte plusieurs chemins de vérification pilotés par le contenu du jeton, sans imposer un profil de jeton d’accès ni vérifier systématiquement les claims temporels. Le tableau de bord relève de `permitAll()` et `getUserByRequestToken` lit l’identité à partir d’un sujet extrait sans validation. La branche `ApiKey` du filtre utilise également une extraction du sujet sans vérification de signature à cet endroit. Le risque déduit du code est l’acceptation d’une identité dont l’authenticité ou la validité n’a pas été établie. Aucune requête de vérification hostile n’a été exécutée.

**Emplacements** — Sous `services/identity/src/main/java/com/crapi/`, `config/JwtProvider.java` (`generateJwtToken`, `generateApiKey`, `validateJwtToken`), `config/JwtAuthTokenFilter.java` (`getUserFromToken`), `config/WebSecurityConfig.java` (`securityFilterChainWeb`) et `service/Impl/UserServiceImpl.java` (`verifyJwtToken`, `getUserByRequestToken`).

**Modification proposée** — Centraliser la validation de la signature et des claims avant l’emploi du sujet. Configurer RS256 à l’émission et à la vérification avec le matériel de confiance d’Identity. Pour Bearer, contrôler le sujet, l’émetteur, l’audience, l’expiration et `nbf` lorsqu’il est présent. Restreindre la sélection de clés au matériel configuré côté serveur. Réserver au mécanisme `ApiKey` un profil séparé, également signé et validé, avec réémission des anciennes clés lorsque leur format change. Pour le tableau de bord, retirer son exception `permitAll()` et charger le profil à partir du principal authentifié. Conserver le contrat de réponse de `/verify` afin que Workshop puisse interpréter le résultat. Demander une nouvelle connexion pour obtenir les claims requis. [OWASP API2:2023](https://api-security.owasp.org/editions/2023/en/0xa2-broken-authentication/) · [OWASP REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)

| Test prévu après correction | Attendu |
| --- | --- |
| Test unitaire du fournisseur avec clé et horloge de test | Jeton bien signé, de bon profil et valide dans le temps accepté |
| Table de cas unitaires de validation | Entrée malformée, algorithme ou signature incorrects, jeton expiré ou prématuré, émetteur ou audience incorrects rejetés |
| Non-régression des deux profils de jeton | Jeton d’accès et clé API valides uniquement dans leur contexte respectif. Cas négatifs traités avec fixtures unitaires |
| Test d’intégration Spring et parcours normal | Connexion puis tableau de bord du demandeur en 200. Absence d’authentification en 401. Workshop peut toujours vérifier une session légitime |

Réutiliser `services/identity/src/test/java/com/crapi/service/Impl/UserServiceImplTest.java` pour les tests du service. Ajouter un test du fournisseur avec des clés éphémères, distinctes des clés du laboratoire. Reconstruire **Identity** depuis `services/identity/Dockerfile` avec la procédure de [référence locale](../project-documentation/07-baseline.md#reconstruction-proposée-après-validation).
