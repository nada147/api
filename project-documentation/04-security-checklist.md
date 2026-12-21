# Checklist sécurité — OWASP API Security Top 10 2023

Évaluation statique du dépôt et de la configuration locale, sans tests d'exploitation. « À valider » indique qu'une observation fonctionnelle ou un test contrôlé sera nécessaire à la mission suivante.

| Risque OWASP API 2023 | Statut de mission | Indice observé / vérification à prévoir |
|---|---|---|
| API1 — Broken Object Level Authorization | À valider; surface à risque | Les routes objets incluent véhicules, vidéos, commandes et rapports. Vérifier en labo l'accès aux objets de deux comptes fictifs; aucun essai inter-compte effectué. |
| API2 — Broken Authentication | Partiel; à valider | JWT et BCrypt présents; branches atypiques dans la validation JWT et routes de compte/OTP à examiner. Aucun essai de contournement réalisé. |
| API3 — Broken Object Property Level Authorization | À valider | DTO/serializers existent, mais contrôle des champs lisibles/modifiables pas uniformément documenté. Tester le filtrage de propriétés avec données fictives. |
| API4 — Unrestricted Resource Consumption | Partiel; à valider | Pas de rate limiting général repéré; pagination sur certaines vues et limite de tentatives OTP v3. Examiner tailles upload, pagination et coût chatbot dans un test autorisé. |
| API5 — Broken Function Level Authorization | À valider; surface à risque | Spring possède une règle de rôle admin sur une partie de management; le dashboard est configuré `permitAll`; Workshop utilise une logique métier différente selon les vues. Comparer les rôles utilisateur/mécanicien/admin. |
| API6 — Unrestricted Access to Sensitive Business Flows | À valider | Création de comptes, commandes, coupons, contact mécanicien et récupération OTP. Aucune automatisation d'abus ou de test de charge effectuée. |
| API7 — Server Side Request Forgery | Indice statique; non testé | Le flux Workshop `contact_mechanic` accepte un champ de destination (`mechanic_api`) et effectue une requête sortante. Vérifier les destinations autorisées uniquement dans un environnement contrôlé. |
| API8 — Security Misconfiguration | Insuffisances statiques identifiées | CORS/hosts permissifs, TLS 1.1 configuré, vérification de certificats internes désactivée, secrets de démonstration en configuration, journaux susceptibles d'inclure corps/env. |
| API9 — Improper Inventory Management | Partiel | OpenAPI décrit 40 chemins mais les routeurs contiennent des routes supplémentaires (chatbot, health, Workshop, Community, Identity). Inventaire exact des versions et contrats à maintenir. |
| API10 — Unsafe Consumption of APIs | À valider; indice statique | Workshop et Community appellent Identity; Workshop appelle le Gateway. Quelques appels ne vérifient pas les certificats TLS. Valider les destinations, délais, erreurs et données renvoyées. |

## Synthèse de préparation pour la mission suivante

- **Déjà observé à l'exécution :** HTTP et HTTPS locaux répondent; inscription/connexion fictives et quelques appels authentifiés fonctionnent; un appel anonyme à Products renvoie 401; les routes JWKS renvoient uniquement une clé publique.
- **À corriger dans la cartographie, pas dans le code à cette étape :** la spécification OpenAPI ne représente pas tous les endpoints; certaines annotations d'authentification divergent de la configuration Spring.
- **Priorités d'expérimentation autorisée :** autorisation par objet et par rôle entre deux comptes de test; flux OTP et réinitialisation; validation/limites des entrées; comportement CORS et TLS; appels sortants Workshop/Gateway; contenu de journaux en évitant toute collecte de secret.
- **Limite de reproductibilité :** aucune correspondance commit/image `latest` n'a pu être établie; refaire les vérifications après identification d'une image liée à un commit ou construction explicitement contrôlée.

Les mécanismes sont volontairement observés, non modifiés. OAuth 2.0 et WebAuthn ne sont pas implémentés; cette absence n'est pas classée comme vulnérabilité en soi.
