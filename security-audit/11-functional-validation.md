# Mission 04 — Validation fonctionnelle (état final local)

Date : 2026-12-22. Ce document remplace l'état antérieur « non exécuté » par l'état final observé.

## Outil utilisé

Le script existant `evidence/secure-functional-validation.py` échoue sur `/health` car la réponse est du texte brut (« OK ») et non du JSON (`JSONDecodeError`). Le script local `evidence/runtime/runtime-functional-tests.py` le remplace : il utilise des comptes fictifs créés à la volée, récupère le véhicule via MailHog local et ne consigne aucun secret.

## Contrôles exécutés

| Contrôle demandé | Résultat observé (pile sécurisée 8889/8444) |
|---|---|
| État des conteneurs sécurisés et healthchecks | 10 services démarrés ; 8 healthy, web et chatbot en cours d'exécution ; ports 8889/8444/8026/5501 actifs |
| Interface Web HTTP/HTTPS | `http://127.0.0.1:8889/health` → 200 ; `https://localhost:8444/health` → 200 avec la CA locale |
| Inscription, connexion et JWT | 200 ; jeton présent (REG-01, REG-02) |
| Tableau de bord et produits | 200 avec données du compte et catalogue (REG-03, REG-05) |
| Création/consultation de commande et réponse Gateway | 200 sur création, détail, liste, mise à jour et demande de retour (REG-06) |
| Publications Community | 200 en création et lecture (REG-07) |
| Communications TLS Identity/Workshop/Community/Gateway en runtime | HTTP et HTTPS 200 sur les services via le proxy ; callback interne Workshop → API mécanicien 200 avec la CA locale (REG-09, SEC-API10-02) |
| Gestion des véhicules | resend_email 200, add_vehicle 200, liste 200 (REG-04) |
| Parcours mécanicien | 200, demande de service visible par son propriétaire (REG-08) |
| Parcours fonctionnels Postman/Newman | Non exécutés (Newman absent) ; les 9 parcours équivalents sont couverts par le script Python |

## Résultats

- Pile sécurisée : **9/9** parcours réussis (`evidence/runtime/secure-runtime-functional.json`).
- Pile originale : **9/9** parcours réussis (`evidence/runtime/baseline-runtime-functional.json`), taux de non-régression 100 %.
- Tests source sur l'image sécurisée : Workshop 27/27, API7 mocké 12/12, Gradle `:test` OK, Go PASS.

## Conclusion

La validation fonctionnelle de la Mission 04 est **exécutée et réussie** sur la pile sécurisée locale. Seule la collection Postman/Newman n'a pas été lancée (outil absent).
