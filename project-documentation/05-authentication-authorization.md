# 05 — Authentification, autorisation et validation

L’authentification détermine l’identité du demandeur. L’autorisation détermine les actions disponibles pour cette identité sur une route ou une ressource. La validation vérifie les données de la requête, par exemple le format d’un e-mail ou la valeur d’un statut.

## Identity et cycle du JWT

1. `POST /identity/api/auth/login` reçoit les identifiants du formulaire. `AuthenticationManager` et `DaoAuthenticationProvider` consultent le compte et utilisent BCrypt pour vérifier le mot de passe.
2. `JwtProvider.generateJwtToken` émet un jeton signé avec la clé privée RSA. Le jeton contient l’e-mail dans `sub`, le rôle dans `role`, une date d’émission et une date d’expiration. Compose fixe la période ajoutée à l’émission à 604 800 000 ms, soit sept jours. La date inscrite dans le jeton et son contrôle à la réception sont deux étapes distinctes du code.
3. Le navigateur conserve l’état utilisateur via Redux Persist. Les sagas envoient le jeton dans `Authorization: Bearer …` pour les appels concernés.
4. `JwtAuthTokenFilter` intervient avant le filtre standard utilisateur/mot de passe. Pour Bearer, il appelle le fournisseur de jetons, récupère le sujet, recharge les données du compte et ses autorités, puis remplit le contexte Spring Security si le compte est accepté. La politique de session Spring est `STATELESS`.
5. Le service publie un ensemble de clés publiques (JWKS) à `GET /identity/api/auth/jwks.json`. Nginx fournit aussi l’alias `/.well-known/jwks.json`. Community et Workshop sollicitent principalement le point de vérification HTTP d’Identity.

Les vérifications varient selon le mode d’authentification et la route. `JwtProvider.validateJwtToken` et les traitements du filtre sont les références pour les décisions effectives. Le tableau de bord passe par une règle Spring `permitAll()`, puis le service détermine l’utilisateur d’après le sujet du jeton. Le détail de l’accès est donc à lire à la fois dans la configuration Spring et dans le service métier.

Sources — `services/identity/src/main/java/com/crapi/config/{WebSecurityConfig,JwtAuthTokenFilter,JwtProvider}.java`, `services/identity/src/main/java/com/crapi/service/Impl/UserServiceImpl.java`, `services/identity/src/main/resources/application.properties`, `services/web/src/index.tsx`, `services/web/src/sagas/`.

## Autres preuves d’identité

- **Basic et clé API dans Identity.** Le filtre distingue Basic, Bearer et `ApiKey`. Basic transmet les identifiants à l’`AuthenticationManager`. Le point de délivrance de clé demande lui-même des identifiants. La clé est représentée par un JWT signé avec une date d’émission et sans champ d’expiration. Les modes admis par le filtre général et les preuves attendues par un contrôleur sont à lire ensemble.
- **Vérifications de compte.** Identity a des flux distincts pour la récupération par OTP, le changement de téléphone, le jeton de vérification d’e-mail et le déverrouillage par code. Les variantes versionnées d’OTP et de connexion par jeton appellent des méthodes de service distinctes.
- **API partenaire.** Le concessionnaire simulé vérifie les identifiants Basic des deux opérations métier. Identity authentifie sa demande de propriétaire et Workshop sa demande de détail de paiement.
- **Chatbot.** L’API Quart utilise le cookie de corrélation `chat_session_id`, créé au besoin avec les attributs `HttpOnly` et `Secure`. La clé du fournisseur, obtenue via la configuration ou la session selon le fournisseur, sert à joindre le service de modèle. Le traitement de la conversation peut transmettre un Bearer au client MCP. Le middleware MCP valide les en-têtes Bearer et Basic reçus via Identity. Avec un en-tête absent, ce middleware laisse l’application MCP poursuivre. Les appels sortants des outils peuvent utiliser un compte de service et sa clé API. La session de conversation, le compte crAPI et l’authentification chez le fournisseur sont trois notions distinctes.

Sources — `services/identity/src/main/java/com/crapi/controller/`, `services/identity/src/main/java/com/crapi/config/JwtAuthTokenFilter.java`, `services/gateway-service/main.go`, `services/chatbot/src/chatbot/session_service.py`, `services/chatbot/src/chatbot/mcp_client.py`, `services/chatbot/src/mcpserver/auth/middleware.py`, `services/chatbot/src/mcpserver/server.py`.

## Rôles et contrôle des ressources

Identity déclare `ROLE_USER`, `ROLE_MECHANIC`, `ROLE_ADMIN` et `ROLE_PREDEFINE`. L’inscription générale crée un utilisateur. L’inscription mécanicien de Workshop crée un compte avec le rôle mécanicien. Spring exige `ROLE_ADMIN` sur `/identity/management/admin/**`. Ailleurs, les règles Spring autorisent certains chemins sans session authentifiée et exigent par défaut un compte authentifié. Pour connaître l’autorisation effective, il faut ensuite lire le contrôle métier. Le nom d’une route administrative à lui seul indique sa fonction.

Community vérifie les routes métier avec son middleware et consulte le compte dans PostgreSQL. Workshop décore certaines vues avec `jwt_auth_required`, délègue la vérification à Identity, puis charge le compte en PostgreSQL. Son code vérifie par exemple que la commande appartient au demandeur pour sa modification et son retour, filtre la liste des commandes sur le compte et exige le rôle mécanicien pour publier un commentaire de prestation. Les contrôles diffèrent entre deux méthodes d’un même chemin. Le détail est dans [l’inventaire](04-api-inventory.md).

Sources — `services/identity/src/main/java/com/crapi/enums/ERole.java`, `services/identity/src/main/java/com/crapi/entity/UserPrinciple.java`, `services/identity/src/main/java/com/crapi/config/WebSecurityConfig.java`, `services/community/api/{router,auth,middlewares}/`, `services/workshop/utils/jwt.py`, `services/workshop/crapi/{mechanic,shop}/views.py`.

## Validation des entrées

| Composant | Mécanismes observés |
| --- | --- |
| Identity | Désérialisation Spring MVC, annotations Jakarta sur certains formulaires à `@Valid` et vérifications métier dans les services. Les identifiants typés des routes, les formulaires JSON et les fichiers multipart passent par des traitements différents |
| Community | Décodage JSON en structures Go ou BSON selon l’opération, lecture de paramètres via Gorilla Mux et contrôles dans les contrôleurs et modèles. Par exemple, ajout de coupon avec contrôle de doublon |
| Workshop | Champs typés et validations des sérialiseurs DRF, `is_valid()` dans les vues concernées, motifs Django pour les identifiants numériques et contrôles métier tels que solde, propriétaire et statut |
| Chatbot | Limite de taille configurée pour Quart, validation de la forme JSON et de la présence du message à l’envoi, contrôles propres à l’initialisation du fournisseur |
| Concessionnaire | Extraction du VIN et décodage du corps de paiement par le serveur Go avec retours HTTP en cas d’entrée invalide |

CORS est configuré dans les applications selon leur framework, par exemple dans les middlewares de Community et dans les applications Django et Quart. Ce mécanisme règle la lecture des réponses par le navigateur sur une autre origine. Les protections d’API proviennent des contrôles d’identité, de rôle et de ressource décrits ci-dessus. Cette lecture statique ne mesure pas le comportement des contrôles en conditions d’audit.

Sources — `services/identity/src/main/java/com/crapi/{controller,model,service}/`, `services/community/api/{controllers,models,middlewares}/`, `services/workshop/crapi/*/serializers.py`, `services/workshop/crapi_site/settings.py`, `services/chatbot/src/chatbot/{chat_api,config,app}.py`, `services/gateway-service/main.go`.
