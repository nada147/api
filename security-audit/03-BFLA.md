# API5:2023 — Suppression de vidéo réservée à l’administrateur

**Service et opération** — Identity, `DELETE /identity/api/v2/admin/videos/{video_id}`.

**Attendu** — La fonction administrative requiert `ROLE_ADMIN`. Une requête anonyme reçoit 401. Un compte authentifié sans le rôle requis reçoit 403 sans opération de suppression.

**Constat avant correction** — `WebSecurityConfig.securityFilterChainWeb` protège le préfixe `/identity/management/admin/**` par `hasRole("ADMIN")`. L’opération de suppression de vidéo appartient à un autre préfixe et relève de la règle générale d’authentification. `ProfileController` délègue à `ProfileServiceImpl.deleteAdminProfileVideo`, qui résout le compte et supprime la vidéo sans contrôler l’autorité du compte. L’impact possible est la suppression non autorisée de vidéos et la perte d’intégrité. Ce constat provient du code, sans suppression sur le laboratoire.

**Emplacements** — Sous `services/identity/src/main/java/com/crapi/`, `config/WebSecurityConfig.java` (`securityFilterChainWeb`), `controller/ProfileController.java` (`deleteVideoBOLA`, le gestionnaire DELETE administratif), `service/Impl/ProfileServiceImpl.java` (`deleteAdminProfileVideo`) et `entity/UserPrinciple.java` (`build`).

**Modification proposée** — Déclarer sur cette opération DELETE une règle d’accès explicite qui exige `ROLE_ADMIN` avant la règle générale d’authentification. Utiliser les autorités construites d’après le compte chargé par Identity. Conserver la règle de gestion administrative existante et vérifier que le chemin de suppression utilisateur conserve sa politique distincte. [OWASP API5:2023](https://api-security.owasp.org/editions/2023/en/0xa5-broken-function-level-authorization/)

| Test prévu après correction | Attendu |
| --- | --- |
| Test unitaire de la conversion des rôles en autorités | Seul le rôle administrateur de la fixture produit `ROLE_ADMIN` |
| Test Spring avec service de profil simulé | Anonyme 401, rôles utilisateur et mécanicien 403, aucun appel au service pour ces cas |
| Test de non-régression Spring avec identité administratrice et vidéo de test | La route délègue au service et renvoie le statut attendu. Une vidéo inexistante conserve la réponse métier prévue |
| Test de non-régression de la route DELETE utilisateur | La règle métier actuelle reste appliquée |

Prévoir un compte utilisateur, un compte mécanicien, un compte administrateur et une vidéo fictive dans les fixtures de test. Le scénario de suppression reste dans les tests isolés. Reconstruire **Identity** depuis `services/identity/Dockerfile` avec la procédure de [référence locale](../project-documentation/07-baseline.md#reconstruction-proposée-après-validation).
