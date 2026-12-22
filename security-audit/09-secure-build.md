# Mission 04 — Construction des images (état final local)

Date : 2026-12-22. Ce document remplace l'état antérieur « builds partiels » par l'état final observé sur ce poste.

## Révisions et correctifs

- Snapshot source : `7a9cff0e0edfb6ca14346ab83838df45b7c2eca5` (branche `main`).
- 3 correctifs minimaux locaux non commités avant build :
  1. `services/identity/src/main/java/com/crapi/config/WebSecurityConfig.java` : règle `hasRole("ADMIN")` sur `DELETE /identity/api/v2/admin/videos/**`.
  2. `services/chatbot/requirements.txt` : `SQLAlchemy==2.0.43`.
  3. `services/chatbot/src/chatbot/config.py` : ajout de `CORS_ALLOWED_ORIGINS` lu depuis l'environnement.

## Images construites localement

| Service | Tag local | ID image | Révision source | Résultat |
|---|---|---|---|---|
| Identity | `crapi/crapi-identity:secure-7a9cff0` | `1d795840788f` | `7a9cff0` + correctif API5 | Build réussi ; `gradle build` (tâche `:test` incluse) → BUILD SUCCESSFUL ; labels OCI `revision=7a9cff0…`, `version=secure-7a9cff0-api5patch` |
| Community | `crapi/crapi-community:secure-7a9cff0` | `dd0a53251166` | `7a9cff0` | Build réussi ; tests Go PASS (3 tests : `TestServer_Home`, `TestAccessControlMiddlewareAllowsConfiguredOrigin`, `TestAccessControlMiddlewareRejectsUnconfiguredPreflight`) |
| Workshop | `crapi/crapi-workshop:secure-7a9cff0` | `41711d1418a2` | `7a9cff0` | Build réussi |
| Web | `crapi/crapi-web:secure-7a9cff0` | `31695346a70f` | `7a9cff0` | Build réussi |
| Chatbot | `crapi/crapi-chatbot:secure-7a9cff0` | `5ae2075d1afd` | `7a9cff0` + épinglage SQLAlchemy + correctif CORS | Build réussi ; label `com.crapi.patch=pin-sqlalchemy-2.0.43,cors-origins-from-env` |
| Gateway | `crapi/gateway-service:secure-7a9cff0` | `946b2466ab7e` | `7a9cff0` | Build réussi |

Images de base : `mailhog` réutilise `crapi/mailhog:latest` ; PostgreSQL, MongoDB et ChromaDB utilisent leurs images officielles.

## Incidents de build résolus

1. Identity : échec `spotlessJavaCheck` sur la première tentative (formatage de la ligne ajoutée) → mise en forme corrigée, build suivant réussi.
2. Chatbot (premier build) : démarrage en échec `ModuleNotFoundError: No module named 'psycopg'` car SQLAlchemy 2.1.10 (non épinglé) exige `psycopg` → épinglage `SQLAlchemy==2.0.43`.
3. Chatbot (deuxième build) : démarrage en échec `AttributeError: type object 'Config' has no attribute 'CORS_ALLOWED_ORIGINS'` → ajout du bloc dans `config.py`, rebuild réussi.
4. Un export d'image Chatbot interrompu par un redémarrage du runner a été relancé ; cache BuildKit réutilisé.

## Note

Les builds antérieurs documentés par la collègue (`secure-a7c0266`, `secure-17dc76f`, `secure-125fdf3`) ne sont pas présents dans ce clone et n'ont pas été utilisés. Les scripts `build-secure-images.ps1` et `deploy-secure.ps1` n'ont pas été exécutés.
