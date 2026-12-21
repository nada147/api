# 04 — Inventaire des API

Les chemins correspondent au code de `develop` (`b5fc307`). Les accolades représentent un paramètre de chemin. Les paramètres de requête sont distincts. La colonne OpenAPI indique **Présente** quand l’opération figure dans le contrat, et **Code** quand elle vient de l’implémentation ou d’une configuration locale. **I** désigne une authentification acceptée par la chaîne Identity. **I + jeton** indique que le traitement métier récupère lui-même le compte depuis le jeton. **JWT** désigne la vérification effectuée par l’intermédiaire d’Identity. Les colonnes décrivent les contrôles lus dans le code, sans vérification des règles par des essais en situation d’audit.

## Contrat OpenAPI et collection Postman

### Contrat OpenAPI

`openapi-spec/crapi-openapi-spec.json` est un document OpenAPI **3.0.1**, version déclarée `1-oas3`, avec `http://localhost:8888` comme serveur. Il contient **40 chemins, 44 opérations et 22 schémas**. Il décrit 22 opérations Identity, 16 Workshop et 6 Community. Le schéma de sécurité `bearerAuth` est documenté par opération. Trente-quatre opérations le déclarent, neuf déclarent un tableau vide et une déclare une alternative vide `[{}]`.

La copie utilisée par MCP dans `services/chatbot/src/resources/crapi-openapi-spec.json` conserve les mêmes chemins et opérations. Les sections `paths` et `components` diffèrent du contrat racine. Les routes Chatbot, les sondes, l’API concessionnaire et plusieurs opérations de compte et d’atelier sont établies par lecture du code. La recherche de publications `/posts/search` en est un exemple.

Les noms de paramètres de chemin diffèrent pour le même motif d’URL. OpenAPI utilise `{vehicleId}` et `{postId}`, tandis que le code utilise respectivement `{carId}` et `{postID}`. Le chemin a la même forme une fois le paramètre remplacé. Les symboles du code sont utilisés ci-dessous. Pour les règles d’accès, la comparaison se fait opération par opération. Par exemple, le contrat déclare Bearer pour la lecture d’une commande, tandis que la vue Django correspondante est dépourvue de décorateur JWT.

### Collection Postman

`postman_collections/crAPI.postman_collection.json` enveloppe la collection dans la propriété `collection`. La collection déclare le schéma Postman 2.1.0 et contient **49 requêtes**, avec des répétitions dans les scénarios de comptes utilisateur, mécanicien et administrateur. Les appels couvrent l’inscription, la connexion, la récupération de compte via MailHog, les véhicules, le forum, l’atelier, les commandes, les vidéos et le changement d’e-mail. L’export comprend des scripts avant requête et après réponse, à l’échelle de la collection ou de requêtes, et des variables pour réutiliser les jetons et les identifiants. Le décompte des requêtes comprend 35 déclarations Bearer, 11 `noauth` et 3 sans configuration locale d’authentification explicite.

`postman_collections/crAPI.postman_environment.json` définit `url` sur `http://127.0.0.1:30080` et `url_mail` sur `http://127.0.0.1:30080/mailhog`. Les recherches de courriels utilisent `GET /api/v2/search` sous cette seconde base. L’alias public JWKS possède aussi une requête dans la collection. `postman_collections/car.mp4` est le média de démonstration fourni avec les exports. Les fichiers ont été examinés statiquement.

## Identity — compte et jetons

| Méthode | Chemin | Description | Service | Authentification | Autorisation | OpenAPI |
| --- | --- | --- | --- | --- | --- | --- |
| POST | `/identity/api/auth/signup` | Créer un compte utilisateur | Identity | Formulaire d’inscription | Attribution du rôle utilisateur | Présente |
| POST | `/identity/api/auth/login` | Ouvrir une session applicative et recevoir un JWT | Identity | E-mail et mot de passe | Contrôle du compte à la connexion | Présente |
| POST | `/identity/api/auth/verify` | Valider un jeton pour les services clients | Identity | Jeton dans le corps JSON | Règle Spring publique | Code |
| GET | `/identity/api/auth/jwks.json` | Obtenir les clés publiques | Identity | Aucune | Public | Code |
| POST | `/identity/api/auth/forget-password` | Demander un code de récupération | Identity | Aucune session | Adresse de compte demandée | Présente |
| POST | `/identity/api/auth/v2/check-otp` | Valider l’OTP de récupération, version 2 | Identity | OTP de récupération | Contrôle de récupération | Présente |
| POST | `/identity/api/auth/v3/check-otp` | Valider l’OTP de récupération, version 3 | Identity | OTP de récupération | Contrôle de récupération versionné | Présente |
| POST | `/identity/api/auth/v4.0/user/login-with-token` | Traiter une connexion par jeton d’e-mail, version 4.0 | Identity | Jeton d’e-mail | Contrôles métier de la version 4.0 | Présente |
| POST | `/identity/api/auth/v2.7/user/login-with-token` | Traiter une connexion par jeton d’e-mail, version 2.7 | Identity | Jeton d’e-mail | Contrôles métier de la version 2.7 | Présente |
| POST | `/identity/api/auth/reset-test-users` | Réinitialiser les mots de passe des comptes de démonstration | Identity | Aucune session | Le contrôleur sélectionne les comptes prédéfinis | Code |
| POST | `/identity/api/auth/unlock` | Déverrouiller un compte | Identity | E-mail et code de déverrouillage | Code associé au compte | Code |

Sources — `services/identity/src/main/java/com/crapi/controller/AuthController.java`, `config/WebSecurityConfig.java` et `service/Impl/UserServiceImpl.java` sous `services/identity/src/main/java/com/crapi/`.

## Identity — profil, véhicules et gestion

| Méthode | Chemin | Description | Service | Authentification | Autorisation | OpenAPI |
| --- | --- | --- | --- | --- | --- | --- |
| GET | `/identity/api/v2/user/dashboard` | Lire le tableau de bord et le profil | Identity | Sujet du jeton lu par le service | Profil identifié par ce sujet, avec règle Spring publique | Présente |
| POST | `/identity/api/v2/user/reset-password` | Modifier le mot de passe | Identity | I + jeton | Compte issu du jeton | Présente |
| POST | `/identity/api/v2/user/change-email` | Demander un changement d’e-mail | Identity | I + jeton | Compte issu du jeton | Présente |
| POST | `/identity/api/v2/user/verify-email-token` | Vérifier le changement d’e-mail | Identity | I + jeton d’authentification et preuve métier | Vérification d’e-mail | Présente |
| POST | `/identity/api/v2/user/change-phone-number` | Demander un changement de téléphone | Identity | I + jeton | Compte issu du jeton | Code |
| POST | `/identity/api/v2/user/verify-phone-otp` | Confirmer le changement de téléphone | Identity | I + jeton d’authentification et OTP | Vérification du changement de téléphone | Code |
| POST | `/identity/api/v2/user/pictures` | Téléverser une photo | Identity | I + jeton | Profil du compte | Présente |
| POST | `/identity/api/v2/user/videos` | Téléverser une vidéo | Identity | I + jeton | Profil du compte | Présente |
| GET | `/identity/api/v2/user/videos/{video_id}` | Lire la vidéo du profil | Identity | I + jeton | Vidéo recherchée par compte, puis identifiant comparé | Présente |
| PUT | `/identity/api/v2/user/videos/{video_id}` | Modifier les métadonnées de la vidéo | Identity | I + jeton | Vidéo recherchée par compte | Présente |
| DELETE | `/identity/api/v2/user/videos/{video_id}` | Traiter une demande de suppression depuis l’API utilisateur | Identity | I | Refus métier de la suppression sur cette route | Présente |
| GET | `/identity/api/v2/user/videos/convert_video` | Convertir une vidéo | Identity | I | Contrôles du service de conversion | Présente |
| DELETE | `/identity/api/v2/admin/videos/{video_id}` | Supprimer une vidéo via le contrôleur d’administration | Identity | I + jeton | Règle Spring générale d’authentification | Présente |
| POST | `/identity/api/v2/vehicle/register_vehicle` | Créer un véhicule de démonstration et envoyer ses détails | Identity | I + jeton | Compte destinataire issu du jeton | Code |
| POST | `/identity/api/v2/vehicle/add_vehicle` | Rattacher un véhicule au compte | Identity | I + jeton | Compte et contrôles métier du véhicule | Présente |
| POST | `/identity/api/v2/vehicle/resend_email` | Renvoyer les détails du véhicule | Identity | I + jeton | Compte destinataire issu du jeton | Présente |
| GET | `/identity/api/v2/vehicle/vehicles` | Lister les véhicules du compte | Identity | I + jeton | Filtrage par propriétaire | Présente |
| GET | `/identity/api/v2/vehicle/{carId}/location` | Lire la position d’un véhicule | Identity | I | Recherche du véhicule par UUID | Présente, voir écart |
| POST | `/identity/management/admin/lockUser` | Verrouiller un compte | Identity | I | Spring exige ROLE_ADMIN | Code |
| POST | `/identity/management/user/apikey` | Délivrer une clé API | Identity | Identifiants traités dans le service | Règle Spring publique et contrôle métier du compte | Code |
| GET | `/identity/health_check` | Sonde de santé | Identity | Aucune | Public | Code |

Sources — `services/identity/src/main/java/com/crapi/controller/{UserController,ChangeEmailController,ChangePhoneController,ProfileController,VehicleController,ManagementControlller,HealthCheckController}.java` et `service/Impl/` sous `services/identity/src/main/java/com/crapi/`.

## Community — forum et coupons

| Méthode | Chemin | Description | Service | Authentification | Autorisation | OpenAPI |
| --- | --- | --- | --- | --- | --- | --- |
| GET | `/community/api/v2/community/posts/recent` | Lister les publications récentes | Community | JWT | Compte reconnu | Présente |
| GET | `/community/api/v2/community/posts/search` | Rechercher les publications par titre | Community | JWT | Compte reconnu | Code |
| GET | `/community/api/v2/community/posts/{postID}` | Lire une publication | Community | JWT | Compte reconnu | Présente, voir écart |
| POST | `/community/api/v2/community/posts` | Créer une publication | Community | JWT | Compte reconnu et auteur résolu | Présente |
| POST | `/community/api/v2/community/posts/{postID}/comment` | Ajouter un commentaire | Community | JWT | Compte reconnu et auteur résolu | Présente, voir écart |
| POST | `/community/api/v2/coupon/new-coupon` | Créer un coupon | Community | JWT | Compte reconnu | Présente |
| POST | `/community/api/v2/coupon/validate-coupon` | Consulter la validité d’un coupon | Community | JWT | Compte reconnu | Présente |
| GET | `/community/home` | Sonde de santé | Community | Aucune | Public | Code |

Sources — `services/community/api/router/routes.go`, `services/community/api/middlewares/middlewares.go`, `services/community/api/auth/token.go` et `services/community/api/controllers/`.

Le routeur enregistre aussi `OPTIONS` sur les sept routes métier. Le middleware CORS traite les requêtes préliminaires. Le profilage Go sous `/debug/pprof/` est conditionnel à `DEBUG=1` et appartient au serveur interne Community.

## Workshop — mécaniciens et prestations

| Méthode | Chemin | Description | Service | Authentification | Autorisation | OpenAPI |
| --- | --- | --- | --- | --- | --- | --- |
| POST | `/workshop/api/mechanic/signup` | Inscrire un mécanicien | Workshop | Formulaire | Création d’un compte mécanicien | Présente |
| GET | `/workshop/api/mechanic/` | Lister les mécaniciens | Workshop | JWT | Compte reconnu | Présente |
| GET | `/workshop/api/mechanic/receive_report` | Recevoir une demande de prestation | Workshop | Aucune session, données métier | Résolution du mécanicien et du véhicule | Présente |
| GET | `/workshop/api/mechanic/mechanic_report` | Lire un rapport de prestation | Workshop | JWT | Compte reconnu et rapport résolu | Présente |
| GET | `/workshop/api/mechanic/service_requests` | Lister les demandes de l’atelier | Workshop | JWT | Filtrage sur le mécanicien associé au compte | Présente |
| GET | `/workshop/api/mechanic/service_request` | Lister les demandes via l’alias au singulier | Workshop | JWT | Filtrage sur le mécanicien associé au compte | Code |
| GET | `/workshop/api/mechanic/service_request/{service_request_id}` | Lire une demande | Workshop | Aucun décorateur JWT | Demande résolue par identifiant | Code |
| PUT | `/workshop/api/mechanic/service_request/{service_request_id}` | Modifier le statut d’une demande | Workshop | JWT | Compte reconnu et statut validé | Code |
| GET | `/workshop/api/mechanic/service_request/{service_request_id}/comment` | Lire les commentaires d’une demande | Workshop | JWT | Compte reconnu et demande résolue | Code |
| POST | `/workshop/api/mechanic/service_request/{service_request_id}/comment` | Créer un commentaire de prestation | Workshop | JWT | Rôle mécanicien explicite | Code |
| GET | `/workshop/api/mechanic/download_report` | Télécharger un rapport | Workshop | Aucun décorateur JWT | Validation du nom de rapport et disponibilité du fichier | Code |
| POST | `/workshop/api/merchant/contact_mechanic` | Contacter un mécanicien pour une prestation | Workshop | JWT | Compte reconnu et données de demande validées | Présente |
| GET | `/workshop/api/merchant/service_requests/{vin}` | Lister les prestations d’un véhicule | Workshop | Aucun décorateur JWT | Sélection selon le VIN | Code |

Sources — `services/workshop/crapi_site/urls.py`, `services/workshop/crapi/urls.py`, `services/workshop/crapi/{mechanic,merchant}/{urls,views}.py` et `services/workshop/utils/jwt.py`.

## Workshop — boutique et gestion

| Méthode | Chemin | Description | Service | Authentification | Autorisation | OpenAPI |
| --- | --- | --- | --- | --- | --- | --- |
| GET | `/workshop/api/shop/products` | Lister le catalogue et les informations de crédit | Workshop | JWT | Compte et profil associés | Présente |
| POST | `/workshop/api/shop/products` | Ajouter un produit au catalogue | Workshop | JWT | Compte reconnu et produit validé | Présente |
| GET | `/workshop/api/shop/orders/all` | Lister les commandes du compte | Workshop | JWT | Filtrage par propriétaire | Présente |
| POST | `/workshop/api/shop/orders` | Créer une commande | Workshop | JWT | Commande liée au compte, contrôle du crédit | Présente |
| GET | `/workshop/api/shop/orders` | Appeler la vue de détail sans identifiant de commande | Workshop | Aucun décorateur JWT | La recherche requiert un identifiant | Code |
| PUT | `/workshop/api/shop/orders` | Appeler la vue de modification sans identifiant de commande | Workshop | JWT | La modification requiert une commande appartenant au compte | Code |
| GET | `/workshop/api/shop/orders/{order_id}` | Consulter une commande et son détail de paiement | Workshop | Aucun décorateur JWT | Commande résolue par identifiant | Présente |
| PUT | `/workshop/api/shop/orders/{order_id}` | Modifier une commande | Workshop | JWT | Propriétaire de la commande | Présente |
| POST | `/workshop/api/shop/orders/{order_id}` | Appeler la création de commande sur le second motif | Workshop | JWT | Commande liée au compte, contrôle du crédit | Code |
| POST | `/workshop/api/shop/orders/return_order` | Retourner une commande | Workshop | JWT | Propriétaire de la commande, contrôle du statut | Présente |
| POST | `/workshop/api/shop/apply_coupon` | Appliquer un coupon au compte | Workshop | JWT | Compte reconnu, coupon et utilisation contrôlés | Présente |
| GET | `/workshop/api/shop/return_qr_code` | Obtenir le QR code de retour | Workshop | Aucune | Public | Présente |
| GET | `/workshop/api/management/users/all` | Lister les profils utilisateurs | Workshop | JWT | Compte reconnu | Présente |
| GET | `/workshop/health_check/` | Vérifier la santé de Workshop | Workshop | Aucune | Sonde publique incluse par Django | Code |

Sources — `services/workshop/crapi/{shop,user}/{urls,views}.py`, `services/workshop/crapi_site/urls.py`, `services/workshop/crapi_site/settings.py` et `services/workshop/utils/jwt.py`.

Django associe `OrderControlView` aux deux motifs de commandes. Les trois méthodes de cette classe sont distribuées sur chacun d’eux. La lecture et la modification utilisent l’identifiant. Si le chemin ne le contient pas, ces deux méthodes reçoivent `None` pour la recherche. La création utilise le produit et la quantité dans le corps de la requête sur les deux motifs.

La vue `UserServiceCommentView` existe dans `crapi/merchant/views.py`. Son fichier de routes enregistre seulement les deux opérations Merchant ci-dessus.

## Chatbot — interface conversationnelle

| Méthode | Chemin | Description | Service | Authentification | Autorisation | OpenAPI |
| --- | --- | --- | --- | --- | --- | --- |
| GET | `/chatbot/` | Afficher le message d’accueil de l’API | Chatbot | Aucune | Public | Code |
| POST | `/chatbot/genai/init` | Initialiser le fournisseur pour la session | Chatbot | Cookie de session et configuration fournisseur | Paramètres de la session | Code |
| POST | `/chatbot/genai/model` | Définir le modèle pour la session | Chatbot | Cookie de session | Paramètres de la session | Code |
| POST | `/chatbot/genai/ask` | Envoyer un message et recevoir une réponse | Chatbot | Cookie de session et configuration fournisseur, Bearer transmis à MCP si présent | Conversation de la session | Code |
| GET | `/chatbot/genai/state` | Lire l’état de l’initialisation | Chatbot | Cookie de session | État de la session | Code |
| GET | `/chatbot/genai/history` | Lire l’historique | Chatbot | Cookie de session | Historique de la session | Code |
| POST | `/chatbot/genai/reset` | Réinitialiser la session du chatbot | Chatbot | Cookie de session | Données de la session | Code |
| GET | `/chatbot/genai/health` | Vérifier la disponibilité HTTP | Chatbot | Aucune | Public | Code |

Sources — `services/chatbot/src/chatbot/{app,chat_api,session_service,chat_service}.py`.

## Concessionnaire — HTTPS interne

| Méthode | Chemin | Description | Service | Authentification | Autorisation | OpenAPI |
| --- | --- | --- | --- | --- | --- | --- |
| GET¹ | `/` | Lire le message d’accueil | Gateway Service | Aucune | Public sur le réseau du service | Code |
| GET¹ | `/v1/vin/ownership` | Consulter le propriétaire simulé d’un VIN | Gateway Service | Basic | Identifiants du partenaire | Code |
| POST¹ | `/v1/payment` | Obtenir un détail de paiement simulé | Gateway Service | Basic | Identifiants du partenaire | Code |

Sources — `services/gateway-service/main.go`, `services/identity/src/main/java/com/crapi/service/Impl/VehicleOwnershipServiceImpl.java` et `services/workshop/crapi/shop/views.py`.

¹ Méthodes observées dans la sonde ou dans les clients du service. Les trois gestionnaires Go sont enregistrés par `http.HandleFunc` sans restriction de méthode dans le routeur. Le gestionnaire `/` sert également de réponse par défaut. Le nom réseau Compose est `api.mypremiumdealership.com`.

## Entrées HTTP d’infrastructure

| Méthode | Chemin | Description | Service | Authentification | Autorisation |
| --- | --- | --- | --- | --- | --- |
| GET | `/` | Charger l’interface monopage | Web | Aucune | Public |
| GET | `/health` | Sonder Nginx | Web | Aucune | Public |
| GET | `/.well-known/jwks.json` | Obtenir le JWKS via l’alias Nginx | Web → Identity | Aucune | Public |
| GET | `/mailhog/` | Consulter l’interface de messagerie via Nginx | Web → MailHog | Aucune règle de filtre crAPI | Interface locale |
| GET | `/mailhog/api/v2/search` | Rechercher des messages via Nginx | Web → MailHog | Aucune règle de filtre crAPI | API locale du composant tiers |
| GET | `/api/v2/search` | Rechercher des messages sur le port direct 8025 | MailHog | Aucune règle de filtre crAPI | API locale du composant tiers |
| GET | `/workshop/admin/` | Point d’entrée de l’administration Django | Workshop | Flux et session Django Admin | Règles Django Admin |
| HTTP MCP | `/mcp/` | Échanges MCP Streamable HTTP sur le port 5500, chemin déclaré par son client local | FastMCP dans Chatbot | Bearer ou Basic lorsqu’un en-tête est fourni | Traitement par le middleware et l’application MCP |

Nginx sert aussi les familles de fichiers `/images`, `/static` et `/debug/`. Les sous-routes générées par Django Admin, la liste exhaustive de l’API tierce MailHog, les méthodes implicites des frameworks (par exemple HEAD), les outils et méthodes de transport générés par FastMCP et les protocoles des bases restent hors du décompte des opérations REST crAPI. Les exceptions explicites et les surfaces d’infrastructure repérées sont indiquées ci-dessus. Le chemin MCP est attesté côté client dans le dépôt, sans échange MCP exécuté.

Sources — `services/web/nginx.conf.template`, `services/web/nginx.ssl.conf.template`, `services/workshop/crapi_site/urls.py`, `services/chatbot/entrypoint.sh`, `services/chatbot/src/chatbot/mcp_client.py`, `services/chatbot/src/mcpserver/auth/middleware.py`, `services/chatbot/src/mcpserver/server.py`, `postman_collections/crAPI.postman_collection.json`.
