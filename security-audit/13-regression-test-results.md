# 13 — Tests de non-régression fonctionnelle (Mission 05)

Date : 2026-12-22. Référence : snapshot `7a9cff0`, Docker 28.5.1.

## 1. État des environnements

| Environnement | Ports | État observé |
|---|---|---|
| Version originale (`crapi-original`) | 8888 (HTTP), 8443 (HTTPS), 8025 (MailHog) | 10 services démarrés, healthchecks sains ; HTTP 200, HTTPS 200 avec la CA locale |
| Version sécurisée (`crapi-secure`) | 8889 (HTTP), 8444 (HTTPS), 8026 (MailHog), 5501 (MCP) | 10 services démarrés, healthchecks sains ; HTTP 200, HTTPS 200 avec la CA locale |

## 2. Parcours fonctionnels exécutés

Script : `evidence/runtime/runtime-functional-tests.py` (compte fictif créé à la volée, véhicule obtenu via MailHog local, aucun système externe). Preuves : `baseline-runtime-functional.json` (avant), `secure-runtime-functional.json` (après).

| ID | Parcours | Endpoint(s) | Attendu | Avant (baseline) | Après (sécurisé) |
|---|---|---|---|---|---|
| REG-01 | Inscription | `POST /identity/api/auth/signup` | 200 | PASS (200) | PASS (200) |
| REG-02 | Connexion et JWT | `POST /identity/api/auth/login` | 200 + jeton | PASS (200) | PASS (200) |
| REG-03 | Tableau de bord | `GET /identity/api/v2/user/dashboard` | 200 + données | PASS (200) | PASS (200) |
| REG-04 | Gestion des véhicules | `resend_email`, `add_vehicle`, `vehicles` | 200 | PASS (200/200/200) | PASS (200/200/200) |
| REG-05 | Consultation des produits | `GET /workshop/api/shop/products` | 200 + catalogue | PASS (200) | PASS (200) |
| REG-06 | Gestion des commandes | `POST/GET/PUT /workshop/api/shop/orders*` | 200 | PASS (200) | PASS (200) |
| REG-07 | Publications et commentaires | `/community/api/v2/community/posts*` | 200 | PASS (200) | PASS (200) |
| REG-08 | Parcours mécanicien | `contact_mechanic` + demande de service | 200 + demande visible par le propriétaire | PASS (200) | PASS (200) |
| REG-09 | Communications entre microservices | Web → Identity/Workshop/Community ; HTTPS 8443/8444 | 200 partout | PASS (200) | PASS (200) |

## 3. Taux de non-régression

| Indicateur | Avant | Après |
|---|---|---|
| Parcours prévus | 9 | 9 |
| Parcours réussis | 9 | 9 |
| Taux de non-régression | 100 % | 100 % |

Aucune régression fonctionnelle n'est observée sur les 9 parcours après application des contremesures et des correctifs.

## 4. Suites de tests source exécutées (pile sécurisée)

| Suite | Emplacement | Nombre | Résultat |
|---|---|---|---|
| Workshop mécanicien + marchand | `services/workshop/crapi/mechanic/tests.py`, `merchant/tests.py` | 20 | OK |
| Workshop accès commandes | `services/workshop/crapi/shop/order_access_tests.py` | 7 | OK |
| Callback API7 (mocké) | `security-audit/evidence/test_api7_destination_regression.py` | 12 (dont 7 API7) | OK |
| Identity (JUnit via Gradle) | `services/identity/src/test/java/...` | tâche `:test` exécutée | BUILD SUCCESSFUL |
| Community (tests Go) | `services/community/api/middlewares` | 3 tests observés | PASS |

Détails : `evidence/runtime/secure-build-summary.txt`, `secure-workshop-tests.log`, `secure-workshop-xml-summary.txt`, `secure-api7-mocked-tests.log`.

## 5. Limites

- Les collections Postman n'ont pas été rejouées (Newman absent) ; le script Python local couvre les mêmes parcours de base.
- Les tests Java et Go sont constatés via les journaux de build, sans compteur détaillé extrait.
- Les données créées sont fictives et locales aux volumes `crapi-secure-*`.

## 6. Conclusion

Les parcours fonctionnels sont **exécutés et réussis** : 9/9 avant et 9/9 après, soit un taux de non-régression de 100 %. Les suites source exécutées sur l'image sécurisée ne montrent aucune régression.
