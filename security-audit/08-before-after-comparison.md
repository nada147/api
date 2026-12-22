# Comparaison avant / après

## Référence des versions

| Dimension | Avant | Après source | Image actuellement exécutée |
|---|---|---|---|
| Référence | Commit original `b5fc307f3e5f875809b095b771108ef342a33724`, conservé comme baseline. | Branche `secure-version`, commits `a7c0266`, `17dc76f` et `125fdf3`. | Images sécurisées locales partielles; aucune n’est démarrée. |
| Reproductibilité | SHA fixe + tests ciblés avec fixtures. | Commits immuables; les correctifs de build Identity/Gateway sont versionnés. | Community/Web (a7), Identity (17dc) et Gateway (125f) construits; Workshop incomplet, Chatbot non construit. |

## Résultats comparatifs

| Catégorie | Baseline expérimentale | Sources sécurisées / résultat attendu | État runtime |
|---|---|---|---|
| API1 — autorisation objet | Lecture de la demande d'un autre propriétaire renvoyée en `200`; test échoué. | Test identique passe; objets filtrés par propriétaire ou relation autorisée. | Pas encore testé dans une image sécurisée. |
| API2 — JWT | Test de validateur accepte un token non signé; API key générée sans `exp`; 2 assertions échouées. | `JwtProviderTest` passe sur sources sécurisées; algorithme/clé/expiration sont vérifiés. | Pas encore testé contre Identity reconstruit. |
| API5 — rôle/fonction | Mécanicien non assigné et utilisateur normal obtiennent `200` sur vues ciblées; tests échoués. | Tests de rôle/affectation passent sur sources sécurisées. | Pas encore testé dans une image sécurisée. |
| API7 — destination sortante | Mock reçoit l'URL choisie par le client; test échoué. | Mock reçoit une destination interne configurée, sans contrôle du corps client; test passe. | Aucun appel réseau réel; pas de test dans image sécurisée. |
| API8 — CORS/logs | CORS `*` renvoyé pour origine inconnue; tests baseline échoués. Logs Nginx exposent query/corps et chemin `/debug/` selon le code. | Tests Go CORS passent avec origine allowlistée; suppression de champs sensibles confirmée par revue des sources. | Tests navigateur, canari et inspection des journaux runtime en attente. |
| API10 — TLS | Callback baseline passe `verify=False` au client; test mock échoué; aucun handshake baseline. | Test mock TLS passe; certificats locaux sécurisés valident chaînes/SAN et config proxy. | Handshake interservices des nouvelles images en attente. |

## Parcours fonctionnels

Le GET `/health` sur `localhost:8888` a répondu `200` et la suite Workshop baseline isolée a passé 12 tests. Le JSON de la collection Postman a été validé, mais Postman/Newman n'était pas disponible et les requêtes mutatrices n'ont pas été envoyées à l'instance existante. Les parcours authentifiés complets restent à exécuter dans un stack de test isolé.

Pour la version sécurisée, des images Community, Web, Identity et Gateway ont été construites; Workshop n'a pas terminé son build et Chatbot n'a pas été construit. Aucun conteneur sécurisé n'a été démarré. Les détails vérifiés sont dans [09-secure-build.md](09-secure-build.md), [10-secure-deployment.md](10-secure-deployment.md) et [11-functional-validation.md](11-functional-validation.md).

## Décision de reconstruction

**La reconstruction partielle est faite, mais le déploiement comparatif n'est pas prêt.** Les tests source de régression confirment les protections ciblées. Il manque les images Workshop et Chatbot, le stack isolé n'a pas été lancé, la suite fonctionnelle n'a pas été exécutée et aucun handshake interservices des nouvelles images n'a été vérifié. Les conteneurs originaux restent intacts.

Après les builds restants, tester les images isolément avec une base/volumes propres, exécuter les parcours fonctionnels dans cet environnement et vérifier CORS, logs expurgés et handshakes TLS. Le déploiement/remplacement des conteneurs actuels reste distinct et nécessite un feu vert explicite.

> **Mise à jour Mission 05 (2026-12-22)** : ce document décrit l'état historique de la mission 04. Les builds restants, le déploiement isolé et les tests avant/après ont été réalisés localement ; voir [14-final-before-after-comparison.md](14-final-before-after-comparison.md) et [13-regression-test-results.md](13-regression-test-results.md) pour les résultats réels mesurés.
