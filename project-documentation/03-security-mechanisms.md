# Mécanismes de sécurité — Mission 01

## Échelle et précautions

Statut **présent** = mécanisme repéré dans le code/configuration; **partiel** = implémentation ou couverture incomplète; **absent** = non trouvé dans le périmètre examiné; **non applicable** = non requis par le modèle actuel; **non vérifié** = nécessite une observation complémentaire. Les risques ci-dessous sont des constats statiques ou des hypothèses à valider, pas le résultat de tests d'exploitation. crAPI est conçu comme application pédagogique volontairement vulnérable.

## Contrôles demandés

| Mécanisme / objectif | Implémentation et emplacement | Observations et risques potentiels | Statut |
|---|---|---|---|
| HTTPS/TLS — confidentialité et intégrité en transit | `deploy/docker/.env`; Compose publie HTTP 8888 et HTTPS 8443; `services/web/nginx*.conf.template`; services Go/Java/Django ont des options TLS | TLS était activé et `/health` répondait sur HTTP et HTTPS. HTTP reste accessible localement. Les templates acceptent TLS 1.1 en plus de 1.2/1.3. Plusieurs connexions internes désactivent la vérification des certificats (`proxy_ssl_verify off`, `verify=False`, `InsecureSkipVerify`). Certificats de déploiement non certifiés pour la production. | partiel |
| OAuth 2.0 — délégation d'autorisation | Aucun serveur OAuth/OIDC ni flux Authorization Code/Client Credentials trouvé dans les routes/configurations examinées | Le produit utilise des comptes locaux et des JWT. L'absence d'OAuth n'est pas, à elle seule, une vulnérabilité; choix dépendant du besoin. | non applicable |
| WebAuthn — authentification par passkey | Aucun flux WebAuthn/FIDO2 identifié | Fonctionnalité non implémentée; elle n'est pas nécessaire au parcours crAPI actuel. | non applicable |
| Clés API — authentifier les intégrations | Identity contient `/identity/management/user/apikey`, génération via `JwtProvider.generateApiKey`; filtre reconnaît `Authorization: ApiKey …`; Gateway utilise Basic Auth interne | Clé API générée sous forme de JWT sans `exp` dans le générateur. Le flux de révocation/rotation/expiration n'a pas été démontré. Identifiants de service codés dans les configurations/source. Ne pas réutiliser les valeurs de démonstration hors laboratoire. | partiel |
| Authentification et autorisation — confirmer identité et droits | Spring Security/JWT dans `identity`; `jwt_auth_required` côté Workshop; middleware JWT côté Community; logique métier des vues | Contrôles présents mais incohérences à examiner : le dashboard est `permitAll` dans Spring malgré OpenAPI Bearer; certaines autorisations objet/rôle sont déléguées aux services/vues. `JwtProvider.validateJwtToken` contient des branches d'algorithme HMAC, de `jku` distant et de JWT non signé (`PlainJWT`) à revoir. Aucune tentative de falsification n'a été faite. | partiel |
| Rate limiting — limiter abus et coût | Pas de middleware général de limitation identifié | OTP v3 contient une limite de tentatives dans `OtpServiceImpl`; la version v2 est explicitement contrastée dans `AuthController`. Cela ne couvre pas globalement les autres routes ni les flux métier. | partiel |
| Versionnement — maintenir des contrats évolutifs | Versions dans les chemins Identity (`v2`, `v2`, `v3`, `v2.7`, `v4.0`), Community `v2`, Gateway `v1` | Workshop et chatbot sans version dans le chemin; document OpenAPI ne couvre pas toutes les routes. Risque de contrats ambigus et d'inventaire incomplet. | partiel |
| Allowlist — restreindre origines/hôtes/ressources | Workshop `ALLOWED_HOSTS=["*"]`; CORS permissif dans plusieurs services | Aucune allowlist d'origine stricte constatée dans le profil Compose. Une écoute loopback limite l'exposition hôte de cette instance, mais ne remplace pas un contrôle applicatif. | absent |
| API Gateway / reverse proxy — routage central et politique | `services/web/nginx*.conf.template`; service Go interne `services/gateway-service/main.go` | Nginx centralise le routage, mais le contrôle d'accès reste dans les services; pas de politique commune de rate-limit observée. Le Gateway Go est un service métier distinct. Les logs Nginx incluent le corps de requête; le script de démarrage affiche l'environnement du conteneur. | partiel |
| Gestion des erreurs — réponses contrôlées | Réponses Spring/DRF/Go/Quart | Statuts et formats hétérogènes, couverture incomplète dans OpenAPI; l'API chatbot retourne le texte d'une exception avec HTTP 200 dans le chemin d'erreur de `/ask`. À valider pour fuites d'informations et traitement côté client. | partiel |
| Validation des entrées — rejeter données invalides | DTO Java avec `@Valid`; serializers DRF; décodage JSON Go; vérifications Quart | Validation présente sur plusieurs parcours, mais pas systématique (`@RequestBody` non annotés, paramètres query et corps traités manuellement). Absence d'une spécification OpenAPI complète. Pas de fuzzing/validation adversariale exécutée. | partiel |

## Contrôles transversaux

| Domaine | Faits observés dans le code | Point de vigilance |
|---|---|---|
| CORS | `@CrossOrigin` dans les contrôleurs Identity; `CORS_ORIGIN_ALLOW_ALL=True` Workshop; origines `*` dans middleware Community et Quart | Origines permissives; comportement exact derrière proxy et avec credentials à vérifier dans le navigateur. |
| JWT | Génération RSA/RS256, expiration configurée, endpoint JWKS; vérification par Identity et services consommateurs | Branches de validation alternatives et décodage non vérifié dans Workshop à revoir statiquement. La réponse JWKS des deux URLs testées ne contenait que des champs publics. |
| Mots de passe | `BCryptPasswordEncoder` dans `WebSecurityConfig`; encodage dans `UserRegistrationServiceImpl` | Algorithme de stockage identifié; exigences de robustesse, réinitialisation et politique de verrouillage à tester sans brute force. |
| Secrets et clés | Valeurs de configuration de démonstration dans Compose; credentials internes codés dans source/config; clés JWKS avec composants privés présents dans les fichiers de clé du dépôt | Gestion adaptée à un laboratoire, pas à une production. Ne pas copier ces secrets ni jetons dans les livrables. L'exposition réseau de la clé privée n'a pas été constatée lors du contrôle JWKS. |
| Journalisation | Nginx log format contient `$request_body`; `nginx-wrapper.sh` exécute `env`; des logs debug Identity/Workshop mentionnent les données de token | Risque de journaliser données personnelles, corps et secrets selon configuration; à confirmer dans les logs runtime sans les divulguer. |
| Stockage | Compose : PostgreSQL, MongoDB, ChromaDB avec volumes; bases sans ports hôte publiés | Protection au repos/rotation de secrets et permissions de volumes non évaluées. |

## Images exécutées et confiance dans les observations

Les services applicatifs tournent sur des images préconstruites taguées `latest` sans révision Git vérifiable (détails dans [01-architecture.md](01-architecture.md)). Le checkout comporte des modifications Workshop staged. Les résultats d'exécution décrivent donc les conteneurs actuellement présents; ils ne valident pas forcément la version exacte du code local. Aucun conteneur ni volume n'a été recréé.
