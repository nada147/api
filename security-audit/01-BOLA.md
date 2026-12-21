# API1:2023 — Lecture de commande limitée au propriétaire

**Service et opération** — Workshop, `GET /workshop/api/shop/orders/{order_id}`.

**Attendu** — Un propriétaire authentifié récupère sa commande. Une demande sans authentification reçoit 401. Une commande absente ou appartenant à un autre compte reçoit 404 selon la politique proposée.

**Constat avant correction** — `OrderControlView.get` charge la commande par identifiant seul, puis sérialise la commande et demande les détails de paiement. Le chemin de lecture ne porte pas le décorateur JWT. Le test existant `ProductTestCase.test_unauthenticated_get_order` attend actuellement 200. Cette assertion a été lue, sans exécuter le test. L’impact potentiel est la divulgation d’informations de commande et de paiement.

**Emplacement** — `services/workshop/crapi/shop/views.py`, `OrderControlView.get`. Voir aussi `crapi/shop/models.py` pour la relation `Order.user`, `crapi/shop/urls.py` pour le routage et `utils/jwt.py` pour le décorateur, sous `services/workshop/`.

**Modification proposée** — Réutiliser `jwt_auth_required`, puis limiter la recherche à une commande dont l’identifiant et le propriétaire correspondent simultanément. Traiter l’absence par un retour 404 avant la sérialisation et avant l’appel au partenaire. Pour le motif de route sans identifiant, conserver un rejet explicite sur GET. La liste, la création, la modification et le retour restent des parcours de non-régression. [OWASP API1:2023](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization/)

| Test prévu après correction | Attendu |
| --- | --- |
| Test de vue avec une commande fictive et son propriétaire authentifié | 200 et détail de sa commande, partenaire de paiement simulé |
| Test du contrôle de propriétaire sur données isolées | 404 pour une commande hors du périmètre du compte ou inexistante. Aucun appel paiement dans ces cas |
| Mettre à jour le test de lecture sans authentification | 401 |
| Non-régression Workshop via les tests ciblés de boutique | La liste reste limitée au compte. Création, modification et retour restent utilisables dans le cadre prévu |

Préparer deux comptes fictifs distincts dans les fixtures de test et une commande possédée par le premier. La collection fonctionnelle utilise seulement un compte de démonstration et ses propres commandes. Reconstruire **Workshop** depuis `services/workshop/Dockerfile` avec la procédure de [référence locale](../project-documentation/07-baseline.md#reconstruction-proposée-après-validation).
