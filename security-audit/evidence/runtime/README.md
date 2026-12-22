# Preuves runtime — Mission 05

Date de la vérification locale : 2026-12-22 (poste Windows de l'auditeur).
Dépôt analysé : `C:\Users\zaidr\Documents\GitHub\api` (branche `main`, commit `7a9cff0`).

## Résumé

Les tests runtime avant/après ont été exécutés sur deux piles Docker locales isolées :

- **Pile originale** (`crapi-original`, ports 8888/8443/8025) : images publiques Docker Hub `latest` (digests consignés, sans attribution au commit `b5fc307`). 10 services démarrés, healthchecks sains.
- **Pile sécurisée** (`crapi-secure`, ports 8889/8444/8026/5501) : 6 images construites localement depuis le snapshot `7a9cff0` (tag `secure-7a9cff0`), avec 3 correctifs minimaux (voir `secure-build-summary.txt`). 10 services démarrés, healthchecks sains ; HTTP 200 sur 8889/health et HTTPS 200 sur 8444/health avec la CA locale.

Résultats réels :
- Sécurité : **3/18** tests réussis avant, **18/18** après (détail dans `runtime-test-matrix.md`).
- Non-régression fonctionnelle : **9/9** parcours réussis avant et après.
- Canari dans les journaux Web : présent avant (1 occurrence), absent après (0 occurrence).
- Tests source sur le conteneur sécurisé : Workshop 27/27, test mocké API7 12/12 ; builds Identity (Gradle avec tests) et Community (tests Go) réussis.

## Inventaire des preuves

| Fichier | Contenu |
|---|---|
| [00-environment.md](00-environment.md) | Poste, outils, références Git et Docker, état final |
| [docker-inventory.txt](docker-inventory.txt) | Inventaire initial (avant déploiement) |
| [images-and-digests.txt](images-and-digests.txt) | Digests des images originales, IDs et labels des images sécurisées |
| [compose-validation.txt](compose-validation.txt) | Résolution des deux configurations Compose |
| [tls-certificate-validation.txt](tls-certificate-validation.txt) | Génération des certificats locaux et vérification CA/SAN |
| [static-checks.txt](static-checks.txt) | Syntaxe Python, JSON, compteurs OpenAPI |
| [baseline-runtime-security.json](baseline-runtime-security.json) | Résultats sécurité avant (pile 8888) |
| [secure-runtime-security.json](secure-runtime-security.json) | Résultats sécurité après (pile 8889) |
| [baseline-runtime-functional.json](baseline-runtime-functional.json) | Parcours fonctionnels avant (9/9) |
| [secure-runtime-functional.json](secure-runtime-functional.json) | Parcours fonctionnels après (9/9) |
| [baseline-security-tests.log](baseline-security-tests.log) / [secure-security-tests.log](secure-security-tests.log) | Sorties texte des tests de sécurité |
| [secure-functional-tests.log](secure-functional-tests.log) | Sortie texte des parcours fonctionnels sécurisés |
| [baseline-log-canary.txt](baseline-log-canary.txt) / [secure-log-canary.txt](secure-log-canary.txt) | Preuve de journalisation du canari (présent avant, absent après) |
| [secure-build-summary.txt](secure-build-summary.txt) | Correctifs, builds et tests source exécutés |
| [secure-workshop-tests.log](secure-workshop-tests.log) / [secure-workshop-xml-summary.txt](secure-workshop-xml-summary.txt) | 27 tests Workshop (20 + 7) et rapports XML |
| [secure-api7-mocked-tests.log](secure-api7-mocked-tests.log) | 12 tests mockés dont 7 tests API7 |
| [runtime-security-tests.py](runtime-security-tests.py) / [runtime-functional-tests.py](runtime-functional-tests.py) | Scripts rejouables (local uniquement) |
| [runtime-test-matrix.md](runtime-test-matrix.md) | Matrice des 18 tests de sécurité avant/après |
| [runtime-tests-status.svg](runtime-tests-status.svg) | Graphique : tests avant/après |
| [countermeasure-validation.svg](countermeasure-validation.svg) | Graphique : contremesures présentes / validées |

## Règles respectées

- Aucun test n'a été envoyé vers un système externe (sentinelles locales uniquement).
- Aucun conteneur, volume ou réseau existant hors du laboratoire n'a été supprimé ou modifié.
- Les comptes de test sont fictifs et créés à la volée ; aucun mot de passe, jeton ou secret généré n'est consigné dans les preuves JSON, journaux ou synthèses. Le script de test contient uniquement l'identifiant de démonstration seed du laboratoire (`james@example.com`) pour le test du mécanicien non assigné, sans que ce mot de passe n'apparaisse dans les sorties.
- Les certificats et clés privées restent dans `deploy/docker/certs/`, ignoré par Git.
- Les images originales `latest` ne sont pas attribuées au commit `b5fc307` : seuls leurs digests sont consignés.

## Limites

- La baseline correspond aux images publiques `latest`, pas au commit `b5fc307`.
- Les captures d'écran n'ont pas été réalisées.
- API3, API4, API6 et API9 ne sont pas évaluées.
- Les tests Java et Go sont constatés via les journaux de build (BUILD SUCCESSFUL / PASS), sans compteur détaillé extrait.
