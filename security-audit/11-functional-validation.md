# Mission 04 — Validation fonctionnelle (état réel)

## État

Newman/Postman CLI n’était pas disponible. Un script local-only, [secure-functional-validation.py](evidence/secure-functional-validation.py), est préparé pour utiliser des données fictives, garder le mot de passe et le JWT en mémoire et ne journaliser que les statuts HTTP. Seule son aide (`--help`) a été exécutée; aucun appel HTTP n’a été envoyé au stack sécurisé.

| Contrôle demandé | Résultat |
|---|---|
| État des conteneurs sécurisés et healthchecks | Non exécuté : aucun stack sécurisé démarré. |
| Interface Web HTTP/HTTPS | Non exécuté. |
| Inscription, connexion et JWT | Non exécuté. |
| Tableau de bord et produits | Non exécuté. |
| Création/consultation de commande et réponse Gateway | Non exécuté. |
| Publications Community | Non exécuté. |
| Communications TLS Identity/Workshop/Community/Gateway en runtime | Non exécuté. |
| Parcours fonctionnels Postman/Newman | Non exécuté; Newman indisponible. |

Les validations de certificats OpenSSL et les builds/tests au niveau source décrits dans [09-secure-build.md](09-secure-build.md) ne remplacent pas ces contrôles fonctionnels runtime.

## Conclusion

La Mission 04 n’est **pas terminée** : deux images manquent, le stack isolé n’a pas démarré et les parcours fonctionnels n’ont pas été vérifiés. La Mission 05 de comparaison avant/après ne doit pas commencer avant la réussite des builds restants, du déploiement isolé, des healthchecks, des parcours fictifs et des vérifications TLS interservices.
