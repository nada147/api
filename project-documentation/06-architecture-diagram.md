# 06 — Diagrammes de l’architecture et des flux

## Déploiement Docker Compose

```mermaid
flowchart LR
    U["Navigateur"]
    P["Client MCP local"]
    subgraph D["Réseau Docker Compose"]
        N["crapi-web<br/>React et Nginx/OpenResty"]
        I["crapi-identity<br/>Spring Boot"]
        C["crapi-community<br/>Go et Gorilla Mux"]
        W["crapi-workshop<br/>Django REST Framework"]
        subgraph B["Conteneur crapi-chatbot"]
            Q["Quart :5002"]
            M["FastMCP :5500"]
        end
        G["API concessionnaire simulée<br/>Go :443"]
        H["MailHog<br/>SMTP :1025 · Web :8025"]
        PG[("PostgreSQL<br/>:5432")]
        MO[("MongoDB<br/>:27017")]
        CH[("ChromaDB<br/>:8000")]
    end
    L["Fournisseur de modèle<br/>selon configuration"]

    U -->|"HTTP :8888 ou :30080<br/>HTTPS :8443 ou :30443"| N
    U -->|"Interface locale :8025"| H
    P -->|"Port hôte :5500"| M
    N -->|"/identity/"| I
    N -->|"/community/"| C
    N -->|"/workshop/"| W
    N -->|"/chatbot/"| Q
    N -->|"/mailhog/"| H
    W -->|"Vérification du JWT"| I
    C -->|"Vérification du JWT"| I
    I -->|"HTTPS · propriétaire"| G
    W -->|"HTTPS · paiement"| G
    I -->|"SMTP · courriels de démonstration"| H
    I --> PG
    C --> PG
    C --> MO
    W --> PG
    W -->|"Lecture des coupons"| MO
    Q --> PG
    Q --> MO
    Q --> CH
    Q -->|"MCP local"| M
    M -->|"Contrôle d’identité"| I
    M -->|"Appels aux API crAPI"| N
    Q -->|"Modèle et embeddings"| L
```

Sources — `deploy/docker/docker-compose.yml`, `services/web/nginx.conf.template`, `services/community/api/auth/token.go`, `services/workshop/utils/jwt.py`, `services/workshop/crapi/shop/views.py`, `services/identity/src/main/java/com/crapi/service/Impl/VehicleOwnershipServiceImpl.java`, `services/chatbot/src/chatbot/`, `services/chatbot/src/mcpserver/server.py`.

## Du navigateur à PostgreSQL — liste des produits

```mermaid
sequenceDiagram
    actor U as Utilisatrice
    participant R as React et Redux Saga
    participant N as Nginx
    participant W as Workshop
    participant I as Identity
    participant D as PostgreSQL
    U->>R: Ouvre la boutique
    R->>N: GET /workshop/api/shop/products avec Bearer
    N->>W: Relais de la requête HTTP
    W->>I: POST /identity/api/auth/verify avec le jeton en JSON
    I-->>W: Résultat de la validation
    alt Identity renvoie 200
        W->>D: Recherche du compte, du profil et des produits
        D-->>W: Compte, profil et lignes de produits
        W-->>N: Réponse JSON paginée
        N-->>R: Réponse HTTP
        R-->>U: Affichage des produits
    else Vérification refusée
        W-->>N: Réponse 401
        N-->>R: Réponse HTTP
    end
```

Sources — `services/web/src/sagas/shopSaga.ts`, `services/web/nginx.conf.template`, `services/workshop/crapi/shop/{urls,views,serializers}.py`, `services/workshop/utils/jwt.py`, `services/identity/src/main/java/com/crapi/controller/AuthController.java`.

## Une lecture qui utilise deux bases — publications récentes

```mermaid
sequenceDiagram
    participant R as Navigateur
    participant N as Nginx
    participant C as Community
    participant I as Identity
    participant P as PostgreSQL
    participant M as MongoDB
    R->>N: GET /community/api/v2/community/posts/recent avec Bearer
    N->>C: Relais vers Community
    C->>I: POST /identity/api/auth/verify
    I-->>C: Jeton accepté
    C->>P: Recherche des données du compte
    P-->>C: Résultat de la recherche
    C->>M: Lecture paginée de la collection post
    M-->>C: Documents
    C-->>N: Publications au format JSON
    N-->>R: Réponse HTTP
```

Sources — `services/community/api/router/routes.go`, `services/community/api/auth/token.go`, `services/community/api/controllers/post_controller.go`, `services/community/api/models/{user,post}.go`.

Les diagrammes décrivent les flux du code. Les échanges avec un fournisseur de modèle et les parcours qui exigent un compte restent sans vérification à l’exécution.
