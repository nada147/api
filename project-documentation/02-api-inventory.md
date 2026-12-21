# Cartographie des API — Mission 01

## Conventions et limites

Base utilisée pour les appels externes : `http://localhost:8888` (ou `https://localhost:8443`). Le contrat OpenAPI contient 40 chemins et 44 opérations HTTP. Les colonnes de paramètres/corps résument OpenAPI; quand la route n'y figure pas, elles proviennent de la déclaration et du handler source. Les codes sont ceux documentés dans OpenAPI ou explicitement retournés par le code; ils ne constituent pas une garantie de conformité. `JWT` signifie `Authorization: Bearer …`; les permissions de données sont indiquées uniquement lorsqu'elles sont visibles dans le code. Les routes workshop sont sous-versionnées (pas de version dans le chemin).

## Identity

Sources principales : `services/identity/src/main/java/com/crapi/controller/` et `.../config/WebSecurityConfig.java`.

| Méthode et URL | Version | Paramètres / corps | Authentification et permission | Résultat / codes documentés ou source | Traitement |
|---|---|---|---|---|---|
| POST `/identity/api/auth/signup` | non versionnée | JSON `name,email,number,password` | Publique | Message/statut; 200, 403, 500 | `AuthController.java`, `UserRegistrationServiceImpl.java` |
| POST `/identity/api/auth/login` | non versionnée | JSON `email,password` | Publique | JWT (`token`, `type`); 200, 401 dans le handler | `AuthController.java`, `UserServiceImpl.java` |
| POST `/identity/api/auth/verify` | non versionnée | JSON `token` | Publique | Message de validité; 200, 401 | `AuthController.java` |
| GET `/identity/api/auth/jwks.json` | non versionnée | aucun | Publique | JWKS; 200 | `AuthController.java`, `JwtProvider.java` |
| POST `/identity/api/auth/forget-password` | non versionnée | JSON `email` | Publique | Message; 200, 404 | `AuthController.java`, `OtpServiceImpl.java` |
| POST `/identity/api/auth/v2/check-otp` | v2 | JSON `email,otp,password` | Publique | Message; 200, 500 | `AuthController.java`, `OtpServiceImpl.java` |
| POST `/identity/api/auth/v3/check-otp` | v3 | JSON `email,otp,password` | Publique | Message; 200, 500, 503 | `AuthController.java`, `OtpServiceImpl.java` |
| POST `/identity/api/auth/v4.0/user/login-with-token` | v4.0 | JSON `email,token` | Publique | Réponse d'authentification; 400, 403 | `AuthController.java`, `UserServiceImpl.java` |
| POST `/identity/api/auth/v2.7/user/login-with-token` | v2.7 | JSON `email,token` | Publique | JWT; 200 | `AuthController.java`, `UserServiceImpl.java` |
| POST `/identity/api/auth/reset-test-users` | non versionnée | aucun | Le filtre Spring autorise `/identity/api/auth/**` | Message; 200, 500. Route utilitaire de test | `AuthController.java` |
| POST `/identity/api/auth/unlock` | non versionnée | JSON `UnlockAccountForm` (champs non documentés) | Route publique dans Spring; le service consulte la requête | JWT ou erreur; 200, 401 | `AuthController.java`, `UserServiceImpl.java` |
| GET `/identity/health_check` | health | aucun | Publique | Health; 200 | `HealthCheckController.java` |
| GET `/identity/api/v2/user/dashboard` | v2 | aucun | OpenAPI: Bearer; configuration Spring: `permitAll` | Profil/tableau de bord; 200, 404 | `UserController.java` |
| POST `/identity/api/v2/user/reset-password` | v2 | JSON `email,password` | Bearer selon OpenAPI; service valide l'utilisateur | Message; 200, 500 | `UserController.java` |
| POST `/identity/api/v2/user/change-email` | v2 | JSON `old_email,new_email` | Bearer | Message; 200 | `ChangeEmailController.java` |
| POST `/identity/api/v2/user/verify-email-token` | v2 | JSON `old_email,new_email,token` | Bearer | Message; 200 | `ChangeEmailController.java` |
| POST `/identity/api/v2/user/change-phone-number` | v2 | JSON `ChangePhoneForm` (ancien/nouveau numéro) | Bearer attendu par le service | Message; 200, 403, 404 | `ChangePhoneController.java` |
| POST `/identity/api/v2/user/verify-phone-otp` | v2 | JSON `ChangePhoneForm` (numéro et OTP) | Bearer attendu par le service | Message; 200, 404, 500 | `ChangePhoneController.java` |
| POST `/identity/api/v2/user/pictures` | v2 | multipart `file` | Bearer | Profil; 200, 500 | `ProfileController.java` |
| POST `/identity/api/v2/user/videos` | v2 | multipart `file` | Bearer | Profil/vidéo; 200, 500 | `ProfileController.java` |
| GET `/identity/api/v2/user/videos/{video_id}` | v2 | chemin `video_id` | Bearer; ressource de l'utilisateur | Vidéo; 200, 204 | `ProfileController.java` |
| PUT `/identity/api/v2/user/videos/{video_id}` | v2 | chemin `video_id`; JSON `videoName` | Bearer; ressource de l'utilisateur | Vidéo; 200, 204 | `ProfileController.java` |
| DELETE `/identity/api/v2/user/videos/{video_id}` | v2 | chemin `video_id` | Bearer; suppression utilisateur refusée par le handler | 403, 404 (OpenAPI mentionne aussi 200) | `ProfileController.java` |
| GET `/identity/api/v2/user/videos/convert_video?video_id=…` | v2 | query `video_id` facultatif | Bearer selon OpenAPI | Message; 200 | `ProfileController.java` |
| DELETE `/identity/api/v2/admin/videos/{video_id}` | v2 | chemin `video_id` | Bearer; intention admin, règle exacte dans le service | Message; 200, 403, 404 | `ProfileController.java` |
| GET `/identity/api/v2/vehicle/vehicles` | v2 | aucun | Bearer | Liste de véhicules; 200, 500 | `VehicleController.java` |
| POST `/identity/api/v2/vehicle/add_vehicle` | v2 | JSON `vin,pincode` | Bearer | Message; 200, 403 | `VehicleController.java` |
| GET `/identity/api/v2/vehicle/{carId}/location` | v2 | chemin UUID `carId` | Bearer selon OpenAPI | Localisation; 200, 404 | `VehicleController.java` |
| POST `/identity/api/v2/vehicle/resend_email` | v2 | aucun | Bearer | Message; 200, 500 | `VehicleController.java` |
| POST `/identity/api/v2/vehicle/register_vehicle` | v2 | corps non défini par OpenAPI; utilise la requête | Bearer | Message; 200, 403 | `VehicleController.java` |
| POST `/identity/management/admin/lockUser` | non versionnée | JSON `LockAccountForm` | Rôle `ADMIN` exigé par la configuration Spring pour `/identity/management/admin/**` | Message; 200 au niveau du handler | `ManagementControlller.java` |
| POST `/identity/management/user/apikey` | non versionnée | JSON `email,password` | Route `permitAll` dans Spring; authentification des identifiants dans le service | Réponse de création de clé; 200 | `ManagementControlller.java`, `UserServiceImpl.java` |

Écart de spécification : OpenAPI nomme le paramètre de localisation `{vehicleId}`; le contrôleur Java attend `{carId}`. Le routage accepte une variable de chemin, mais ce nom n'est pas fonctionnellement significatif pour le client.

## Community

Sources : `services/community/api/router/routes.go`, `api/controllers/`, `api/middlewares/middlewares.go`.

| Méthode et URL | Version | Paramètres / corps | Authentification et permission | Résultat / codes | Traitement |
|---|---|---|---|---|---|
| GET `/community/api/v2/community/posts/recent?limit=…&offset=…` | v2 | pagination query | JWT | Publications; 200 | `post_controller.go` |
| GET `/community/api/v2/community/posts/search?title=…&limit=…&offset=…` | v2 | `title` obligatoire; pagination facultative | JWT | Publications; 200, 400, 500 (non décrit OpenAPI) | `post_controller.go` |
| GET `/community/api/v2/community/posts/{postId}` | v2 | chemin `postId` | JWT | Publication; 200 | `post_controller.go` |
| POST `/community/api/v2/community/posts` | v2 | JSON `title,content` | JWT | Publication créée; 200 | `post_controller.go` |
| POST `/community/api/v2/community/posts/{postId}/comment` | v2 | chemin `postId`; JSON `content` | JWT | Commentaire; 200 | `post_controller.go` |
| POST `/community/api/v2/coupon/new-coupon` | v2 | JSON `coupon_code,amount` | JWT; rôle métier non précisé par le routeur | Message; 200, 400, 500 | `coupon_controller.go` |
| POST `/community/api/v2/coupon/validate-coupon` | v2 | JSON `coupon_code` | JWT | Informations du coupon; 200, 400, 500 | `coupon_controller.go` |
| GET `/community/home` | health | aucun | Publique | Health; 200 | `router/routes.go` |

## Workshop

Sources : `services/workshop/crapi/{shop,mechanic,merchant,user}/urls.py` et `views.py`; l'URL inclut le préfixe racine `/workshop/`.

| Méthode et URL | Version | Paramètres / corps | Authentification et permission | Résultat / codes | Traitement |
|---|---|---|---|---|---|
| GET `/workshop/api/shop/products?limit=…&offset=…` | aucune | pagination | JWT | Produits; 200 | `shop/views.py` |
| POST `/workshop/api/shop/products` | aucune | JSON `name,price,image_url` | JWT; permission métier à confirmer | Produit; 200, 400 | `shop/views.py` |
| POST `/workshop/api/shop/orders` | aucune | JSON `product_id,quantity` | JWT utilisateur | Commande; 200, 400 | `shop/views.py` |
| GET `/workshop/api/shop/orders/all?limit=…&offset=…` | aucune | pagination obligatoire | JWT utilisateur | Commandes; 200 | `shop/views.py` |
| GET `/workshop/api/shop/orders/{order_id}` | aucune | chemin `order_id` | JWT; contrôle propriétaire attendu par le flux | Commande; 200, 403 | `shop/views.py` |
| PUT `/workshop/api/shop/orders/{order_id}` | aucune | chemin; JSON `product_id,quantity` | JWT; contrôle propriétaire attendu par le flux | Commande; 200, 400, 403 | `shop/views.py` |
| POST `/workshop/api/shop/orders/return_order?order_id=…` | aucune | query `order_id` | JWT; commande appartenant à l'utilisateur attendu | Message; 200, 400, 403 | `shop/views.py` |
| POST `/workshop/api/shop/apply_coupon` | aucune | JSON `coupon_code,amount` | JWT | Crédit/message; 200, 400 | `shop/views.py` |
| GET `/workshop/api/shop/return_qr_code` | aucune | en-tête `Accept` | Pas de décorateur JWT dans le handler | Image PNG; 200 | `shop/views.py` |
| GET `/workshop/api/management/users/all?limit=…&offset=…` | aucune | pagination facultative | JWT; rôle précis non établi par le routeur | Utilisateurs; 200 | `user/views.py` |
| GET `/workshop/health_check/` | health | aucun | Public | Health; 200 si les checks réussissent | `services/workshop/crapi_site/urls.py` |
| GET `/workshop/api/mechanic/` | aucune | aucun | JWT | Mécaniciens; 200 | `mechanic/views.py` |
| POST `/workshop/api/mechanic/signup` | aucune | JSON `name,email,number,password,mechanic_code` | Publique | Réponse; 200, 400 | `mechanic/views.py` |
| GET `/workshop/api/mechanic/receive_report?mechanic_code=…&problem_details=…&vin=…` | aucune | trois paramètres query obligatoires | Publique | Rapport; 200, 400 | `mechanic/views.py` |
| GET `/workshop/api/mechanic/mechanic_report?report_id=…` | aucune | query `report_id` | JWT mécanicien | Rapport; 200, 400 | `mechanic/views.py` |
| GET `/workshop/api/mechanic/service_requests?limit=…&offset=…` | aucune | pagination obligatoire | JWT mécanicien | Rapports; 200, 400 (source); OpenAPI mentionne aussi 401, 403 | `mechanic/views.py` |
| GET `/workshop/api/mechanic/service_request?limit=…&offset=…` | aucune | query de pagination | JWT mécanicien | Rapports; 200, 400 | `mechanic/views.py` |
| GET `/workshop/api/mechanic/service_request/{service_request_id}` | aucune | chemin numérique | **Aucun décorateur JWT sur cette méthode GET** | Demande; 200 | `mechanic/views.py` |
| PUT `/workshop/api/mechanic/service_request/{service_request_id}` | aucune | chemin; JSON selon serializer de demande | JWT mécanicien | Demande; 200, 400 | `mechanic/views.py` |
| GET `/workshop/api/mechanic/service_request/{service_request_id}/comment` | aucune | chemin numérique | JWT | Commentaires; 200 | `mechanic/views.py` |
| POST `/workshop/api/mechanic/service_request/{service_request_id}/comment` | aucune | chemin; JSON serializer de commentaire | JWT mécanicien | Commentaire; 200, 400, 401 | `mechanic/views.py` |
| GET `/workshop/api/mechanic/download_report?filename=…` | aucune | query `filename` obligatoire | Aucun décorateur JWT dans cette vue | Fichier; 200, 400, 403, 404 | `mechanic/views.py` |
| POST `/workshop/api/merchant/contact_mechanic` | aucune | JSON `mechanic_code,problem_details,vin,mechanic_api,repeat_request_if_failed,number_of_repeats` | JWT utilisateur | Résultat du contact; 200, 400, 503 | `merchant/views.py` |
| GET `/workshop/api/merchant/service_requests/{vin}` | aucune | chemin `vin` | **Aucun décorateur JWT dans cette vue** | Demandes de service; 200, 400 | `merchant/views.py` |

## Chatbot et API Gateway interne

Ces routes ne figurent pas dans le fichier OpenAPI principal. Le chatbot utilise une session; aucune authentification JWT de route n'a été trouvée dans les handlers listés.

| Méthode et URL | Version | Entrées | Authentification | Résultat / codes | Traitement |
|---|---|---|---|---|---|
| GET `/chatbot/` | aucune | aucun | Session | Message; 200 | `services/chatbot/src/chatbot/app.py` |
| POST `/chatbot/genai/init` | aucune | JSON clé fournisseur LLM, selon configuration | Session | Message; 200, 400 | `chat_api.py` |
| POST `/chatbot/genai/model` | aucune | JSON optionnel `model_name` | Session | `model_used`; 200 | `chat_api.py` |
| POST `/chatbot/genai/ask` | aucune | JSON `message`, `id` facultatif | Session | Réponse et id; 200; requête invalide/config absente 400 | `chat_api.py` |
| GET `/chatbot/genai/state` | aucune | aucun | Session | État d'initialisation; 200 | `chat_api.py` |
| GET `/chatbot/genai/history` | aucune | aucun | Session | Historique; 200 | `chat_api.py` |
| POST `/chatbot/genai/reset` | aucune | aucun | Session | État réinitialisé; 200 | `chat_api.py` |
| GET `/chatbot/genai/health` | health | aucun | Publique | Message health; 200 | `chat_api.py` |
| GET `/v1/vin/ownership?vin=…` | v1 | query `vin` obligatoire | HTTP Basic interne | Liste de propriétaires synthétiques; 200, 400, 401 | `services/gateway-service/main.go` |
| POST `/v1/payment` | v1 | JSON commande/utilisateur/montant | HTTP Basic interne | Informations de paiement synthétiques; 200, 400, 401 | `services/gateway-service/main.go` |

Le code Gateway n'impose pas de méthode HTTP dans les handlers; `GET` et `POST` ci-dessus représentent les usages fonctionnels prévus par leur rôle, pas une restriction de méthode vérifiée. Ces routes ne sont pas publiées sur l'hôte par Compose.

## Comparaison d'exécution locale

**Vérifié sur les conteneurs démarrés** (21/12/2026, données fictives; aucun secret ni jeton consigné) :

| Scénario | Résultat observé |
|---|---|
| `GET /health` via HTTP 8888 et HTTPS 8443 | 200 sur les deux schémas |
| `GET /workshop/api/shop/products` sans jeton | 401 |
| Création d'un compte fictif puis connexion | inscription 200; connexion 200 et jeton reçu en mémoire |
| `GET /identity/api/v2/user/dashboard` authentifié | 200 |
| `GET /identity/api/v2/vehicle/vehicles` authentifié | 200, liste vide au moment du test |
| `GET /workshop/api/shop/products?limit=5&offset=0` authentifié | 200 |
| `GET /community/api/v2/community/posts/recent?limit=5&offset=0` authentifié | 200 |
| `GET /.well-known/jwks.json` et `/identity/api/auth/jwks.json` | 200; réponse contient une clé et aucun champ privé |

Le compte fictif de vérification est resté dans la base locale; ses identifiants et le jeton n'ont pas été enregistrés dans ces livrables. Les codes testés couvrent seulement les chemins heureux et un refus anonyme, pas les erreurs, les rôles ou les autorisations inter-comptes. Le JWT de réponse n'a pas été copié dans la collection.

Les routes `/identity/api/auth/verify`, `register_vehicle`, les routes Workshop additionnelles, Community `/search`, les routes chatbot et Gateway sont établies statiquement mais n'ont pas toutes été appelées. Le fichier OpenAPI ne décrit pas l'ensemble des routes découvertes; la collection Postman initiale est un jeu de scripts de formation, pas un inventaire contractuel complet.
