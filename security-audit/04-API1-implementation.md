# Mission 04 — API1, contrôle du propriétaire des commandes

## Problème et correction

Dans `GET /workshop/api/shop/orders/{order_id}`, la lecture de détail utilisait uniquement l’identifiant fourni et ne passait pas par l’authentification Workshop. La réponse comprend les détails de la commande et peut inclure des informations de paiement.

Le changement est dans la copie Git dédiée à `secure-version`, `../API-Security-Project-secure`. Les deux branches pointent encore vers `b5fc307f3e5f875809b095b771108ef342a33724` et les changements applicatifs sont dans l’arbre de travail de `secure-version`. La copie `develop` conserve les modifications du wrapper Gradle relevées auparavant.

**Avant**, dans `services/workshop/crapi/shop/views.py`, `OrderControlView.get` :

```python
def get(self, request, order_id=None, user=None):
    order = Order.objects.get(id=order_id)
    order_serializer = OrderSerializer(order)
    user = order.user
```

**Après**, extrait de la même méthode :

```python
@jwt_auth_required
def get(self, request, order_id=None, user=None):
    order = get_object_or_404(Order, id=order_id, user=user)
    order_serializer = OrderSerializer(order)
```

Le décorateur transmet le compte déjà authentifié à la vue. La requête ORM exige que ce compte possède la commande. Une commande absente et une commande hors du compte suivent le même chemin 404 avant la sérialisation et l’appel de paiement. Le propriétaire reçoit la même structure de réponse qu’auparavant.

| Fichier dans `secure-version` | Changement |
| --- | --- |
| `services/workshop/crapi/shop/views.py` | Authentification et recherche limitée au propriétaire |
| `services/workshop/crapi/shop/tests.py` | L’ancien test de lecture anonyme attend 401 |
| `services/workshop/crapi/shop/order_access_tests.py` | Tests ciblés sur données fictives, avec Identity et paiement simulés |

## Résultats de validation

| Exécution | Résultat |
| --- | --- |
| Référence avant correction, parcours légitimes | **3/3**. Détail et paiement simulé, liste du propriétaire, création puis modification et retour |
| Après correction, suite ciblée | **7/7** sur les sources locales, puis **7/7** avec le code applicatif de l’image reconstruite. Les trois parcours précédents et quatre contrôles de refus |
| Détail des refus | 401 sans authentification ou après rejet de la vérification. 404 pour une commande hors du compte, inexistante ou pour le détail sans identifiant. Aucun appel au paiement pour ces cas |
| Collection fonctionnelle avant déploiement | Les deux sondes GET ont renvoyé 200 sur le déploiement initial. Les résultats sur l’image corrigée figurent ci-dessous |

La suite crée les comptes, produits et commandes dans SQLite en mémoire. Le conteneur de test n’a pas de réseau et les deux clients HTTP sont simulés. Les tests ont été lancés explicitement par module pour éviter les décorateurs simulés installés globalement par les anciens tests Workshop. La suite historique complète, qui dépend aussi des bases configurées pour le laboratoire, n’a pas été exécutée. Le contrôle du propriétaire s’appuie sur le mécanisme d’authentification actuel. Le durcissement d’Identity relève d’API2.

## Rejouer les tests isolés

Depuis la racine de la copie `secure-version` dans PowerShell :

```powershell
$crapiWorkshop = (Resolve-Path ./services/workshop).Path
@'
import os
import sys
from django.test.runner import DiscoverRunner

for name in ("SECRET_KEY", "DB_NAME", "DB_USER", "DB_PASSWORD", "DB_HOST", "MONGO_DB_NAME", "MONGO_DB_HOST", "MONGO_DB_USER", "MONGO_DB_PASSWORD", "IDENTITY_SERVICE"):
    os.environ[name] = "fixture"
os.environ.update(DJANGO_SETTINGS_MODULE="crapi_site.settings", IS_TESTING="1", DB_PORT="5432", MONGO_DB_PORT="27017", API_GATEWAY_URL="http://payment.invalid")
from crapi_site import settings
settings.DATABASES = {"default":{"ENGINE":"django.db.backends.sqlite3", "NAME":":memory:"}}
settings.MIGRATION_MODULES = {"crapi":None}
settings.LOGGING_CONFIG = None
import django
django.setup()
suite = "crapi.shop.order_access_tests.OrderAccessTests"
labels = [f"{suite}.{name}" for name in ("test_owner_can_read_order_with_payment", "test_list_is_scoped_to_owner", "test_owner_can_create_update_and_request_return")] if os.environ.get("CRAPI_TEST_MODE") == "baseline" else [suite]
sys.exit(bool(DiscoverRunner(verbosity=2).run_tests(labels)))
'@ | docker run --rm -i --network none --env CRAPI_TEST_MODE=fixed --env PYTHONDONTWRITEBYTECODE=1 --mount "type=bind,source=$crapiWorkshop,target=/app,readonly" --workdir /app --entrypoint python crapi/crapi-workshop:latest -
```

## Images et déploiement

Les conteneurs Identity et Workshop en cours utilisent les digests consignés dans [la référence de mission 03](../project-documentation/07-baseline.md). Les deux images historiques sont dépourvues de révision OCI. Le build Workshop utilise le Dockerfile de la copie `secure-version` et le tag local `crapi/crapi-workshop:api1-local-b5fc307`. Le label de révision indique le commit de base, et `crapi.local.worktree=modified` signale la présence du correctif non commité.

Le build a réussi. L’ID de l’image est `sha256:b63f2ffecaad8a071fc392ba7161d5ab835986daafb3852e7d6d115832f4b977`. L’empreinte SHA-256 de `crapi/shop/views.py` dans cette image correspond au fichier local, `c1c222af9771de97a771dbe75df279be961f6f14f4a0a9d8ddfdb611146709fe`. Le fichier de tests a été renommé pendant la construction. La validation de cette image a monté uniquement le fichier de tests final en lecture seule, puis exécuté les sept tests sans remplacer le code applicatif de l’image.

```powershell
docker build --label org.opencontainers.image.revision=b5fc307f3e5f875809b095b771108ef342a33724 --label crapi.local.worktree=modified -t crapi/crapi-workshop:api1-local-b5fc307 services/workshop
```

La commande de déploiement utilisée après autorisation vise uniquement `crapi-workshop` et réutilise les volumes existants :

```powershell
$crapiPreviousVersion = [Environment]::GetEnvironmentVariable('VERSION', 'Process')
$crapiPreviousTls = [Environment]::GetEnvironmentVariable('TLS_ENABLED', 'Process')
try {
    $env:VERSION = 'api1-local-b5fc307'
    $env:TLS_ENABLED = 'false'
    docker compose -f deploy/docker/docker-compose.yml up -d --no-deps --pull never --wait --wait-timeout 150 crapi-workshop
} finally {
    [Environment]::SetEnvironmentVariable('VERSION', $crapiPreviousVersion, 'Process')
    [Environment]::SetEnvironmentVariable('TLS_ENABLED', $crapiPreviousTls, 'Process')
}
```

La commande a été exécutée dans la racine historique `API-Security-Project` pour conserver les chemins de montage du projet Docker déjà démarré.

## Déploiement local validé le 14 décembre 2026

- L’ancienne image a été conservée sous `crapi/crapi-workshop:rollback-pre-api1-d4d2d94`. Le tag pointe vers l’image originale `sha256:d4d2d94d35a31e211b04d5a771881f5ae13e358e8fa0804463ae3bace05dd815`. Pour un retour arrière ciblé, le suffixe `rollback-pre-api1-d4d2d94` peut remplacer la valeur de `VERSION` dans la commande ci-dessus.
- Le premier démarrage a quitté avec le code 1. Compose avait fourni `TLS_ENABLED=true` à Workshop, alors qu’Identity et le proxy Web en cours utilisent HTTP pour les services internes. La sonde appelée pendant l’initialisation Workshop a échoué sur la négociation TLS. Le second démarrage a utilisé `TLS_ENABLED=false` pour la seule recréation de Workshop. Les variables de processus ont été restaurées ensuite.
- Le nouveau conteneur `e424f018942e` utilise l’image corrigée `sha256:b63f2ffecaad8a071fc392ba7161d5ab835986daafb3852e7d6d115832f4b977`. Son état final est `healthy` avec zéro redémarrage. Les neuf autres identifiants de conteneurs et leurs images correspondent au relevé initial. Les cinq montages correspondent aussi, dont ceux de PostgreSQL, MongoDB et ChromaDB.
- Les logs du démarrage réussi indiquent qu’aucune migration n’était à appliquer, que les contrôles Django passent et que quatre workers Gunicorn ont démarré. Le relevé des 250 dernières lignes après les essais ne contenait ni erreur, ni trace d’exception, ni accès HTTP 5xx.

### Tests isolés

Sur l’image corrigée, **7/7 tests ciblés** et **1/1 test historique ciblé** (`ProductTestCase.test_unauthenticated_get_order`) ont réussi lors de cette étape. Les deux exécutions utilisaient des conteneurs éphémères sans réseau et SQLite en mémoire. Les contrôles de refus ont été exercés exclusivement dans cet environnement isolé. La suite historique complète reste hors de cette exécution ciblée.

### Tests d’intégration sur le service déployé

Les six requêtes de la [collection fonctionnelle locale](crAPI-local.postman_collection.json) ont été lues et exécutées par un lanceur Python local. Les vérifications de statut et de session prévues par la collection ont été reproduites, avec des assertions sur le propriétaire des données. Les requêtes complémentaires ont préparé et manipulé uniquement la commande du compte créé pour l’essai.

| Parcours | Résultat |
| --- | --- |
| Sondes Identity et Workshop | 200 chacune |
| Inscription du compte fictif, connexion et tableau de bord | 200 chacune. La session est émise et le tableau de bord correspond au compte |
| Catalogue et création de commande | 200 chacun. Un produit du catalogue a été acheté avec le crédit du compte |
| Liste et détail | 200 chacun. La liste contient la commande créée et toutes les commandes renvoyées appartiennent au compte. Le détail correspond à la commande et contient les informations de paiement simulées |
| Modification et demande de retour | 200 chacune. La quantité lue après modification est 2 et le retour est en attente avec une URL de QR code |

Les identifiants de connexion et le jeton ont été gardés en mémoire pendant l’essai. Le compte fictif et sa commande en attente sont restés dans la base du laboratoire. Aucun test de refus n’a été effectué sur le service déployé.

### Commit préparé

L’index Git de `secure-version` contient les trois fichiers Workshop listés dans la section du correctif. Le message proposé est `fix(workshop): enforce ownership on order detail reads`. Ce rapport est enregistré localement dans le dossier d’audit de la copie principale. Le wrapper Gradle préexistant reste dans la copie `develop`. Aucun commit ni push n’a été exécuté.
