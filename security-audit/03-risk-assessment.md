# Évaluation et priorisation des risques

## Méthode

Criticité qualitative adaptée au laboratoire : impact potentiel sur confidentialité/intégrité/disponibilité, préconditions visibles et confiance dans la preuve. Ce n'est pas un score CVSS ni la preuve d'une exploitation. L'instance actuelle écoute sur loopback; une exposition réseau modifierait l'appréciation. Les images `latest` ne sont pas reliées à un commit source connu, donc le code inspecté et le runtime ne sont pas interchangeables.

## Synthèse initiale des constats (baseline)

| ID | Catégorie | Criticité | Impact CIA potentiel | Confiance / validation | Justification |
|---|---|---|---|---|---|
| F1 | API2 + API1 | 🟠 Élevée | C élevée sur les commandes; I/A non établies | Forte pour le chemin de code; statique, non testé à l'exécution | Le contrôle d'appartenance staged est alimenté par un sujet JWT que le validateur peut accepter sans signature. Identité usurpée et accès objet sont une chaîne; aucun jeton construit ou requête inter-compte n'a été testé. |
| F2 | API5 (+ API1 potentiel) | 🟡 Moyenne | C potentielle sur rapports et demandes; I/A non établies | Indice statique hérité de M1; à confirmer | Plusieurs vues Workshop semblent sans décorateur d'auth. L'exposition et les rôles réellement attendus ne sont pas vérifiés par un appel runtime. |
| F3 | API8 | 🟡 Moyenne | C potentielle par logs; risque navigateur conditionnel; I/A non établies | Configuration statique; CORS/logs non testés | Origines/hôtes génériques et journaux susceptibles de contenir corps/environnement. La portée réelle dépend de la config effective, de l'accès aux journaux et de l'auth navigateur. |
| F4 | API10 + API8 | 🟡 Moyenne | C/I potentielles si interception interservice | Configuration statique; non testée | Vérification TLS désactivée sur certains appels. Il faudrait une position d'interception dans le réseau interne; aucun essai de certificat/route effectué. |
| F5 | API7 | 🟡 Moyenne conditionnelle | C possible vers une ressource atteignable par le serveur; I/A inconnues | Hypothèse; la validation d'URL n'est pas établie | Champ de destination et requête sortante sont visibles en M1; l'allowlist effective n'a pas été confirmée. Ne pas traiter comme SSRF prouvée avant validation. |
| — | API3 | ⚪ Non classée | Non établi | Non vérifiée | Aucun comportement de propriété de champ n'a été testé. |
| — | API4 | ⚪ Non classée | Disponibilité hypothétique | Indice statique uniquement | Pas de limite globale identifiée en M1, mais absence complète non prouvée et aucune charge testée. |
| — | API6 | ⚪ Non classée | Non établi | Non vérifiée | Aucun abus de workflow métier testé. |
| — | API9 | ⚪ Faible (écart d'inventaire) | Impact direct CIA non établi | Écart documentaire établi statiquement | OpenAPI couvre moins de routes que les routeurs; risque de contrôle ou de version oublié, pas une exploitation démontrée. |

`C` = confidentialité, `I` = intégrité, `A` = disponibilité. Une hypothèse ne reçoit pas le même niveau de confiance qu'un défaut de code directement établi.

## Contrôles initialement retenus pour l'implémentation (maximum quatre)

| Ordre | Contrôle | Criticité / faisabilité en deux jours | Pourquoi le retenir |
|---|---|---|---|
| 1 | API2 — validation stricte des JWT | Élevée; effort moyen | Cause commune en amont d'autorisation; protège toutes les API qui s'appuient sur l'identité partagée. Ajouter une suite de tests de jetons valides/invalides avant correction. |
| 2 | API1 — propriété des ressources | Élevée; effort moyen | Le filtre propriétaire des commandes a été ajouté en staged, mais ne peut pas garantir l'identité tant que JWT n'est pas fiable. Étendre les contrôles aux routes objet avec tests deux comptes. |
| 3 | API5 — permissions de fonction et de rôle | Moyenne à élevée; effort moyen | Les vues Workshop de rapports doivent être confirmées et protégées de façon explicite; vérifier la matrice utilisateur/mécanicien/admin. |
| 4 | API8 — CORS et hygiène des journaux | Moyenne; effort faible à moyen | Réduire les origines permises et éviter de journaliser corps/env; validation simple par tests proxy et recherche de canaris dans les logs. |

API7, API10 et API4 restent des suivis importants, mais nécessitent une investigation ciblée supplémentaire; ils ne sont pas retenus comme chantiers d'implémentation de cette fenêtre de deux jours. Aucun constat non confirmé n'est promu au rang de vulnérabilité runtime.

## Risque résiduel après remédiation

| Constat | Risque résiduel | Preuve et statut |
|---|---|---|
| F1 — API2/API1 | Réduit dans les sources; risque d'intégration/régression restant tant que les images actives ne sont pas rebâties. | Tests unitaires JWT et tests Workshop ciblés réussis; aucune validation d'un JWT forgé contre les conteneurs. |
| F2 — API5/API1 | Réduit pour les vues Workshop visées; la couverture RBAC des autres endpoints reste incomplète. | Tests de rôle, propriétaire et affectation réussis. |
| F3 — API8 | Réduit par allowlists CORS/hosts et suppression des données sensibles des logs configurés; état runtime des logs non confirmé. | Test Go CORS, analyse statique et syntaxe Nginx réussis; pas de test navigateur/canari runtime. |
| F4 — API10/API8 | Réduit dans les sources et certificats locaux validés; les services actuellement lancés gardent leur ancienne configuration. | Chaînes/SAN vérifiés et `openresty -t` réussi; handshake interservices de la nouvelle configuration non exécuté. |
| F5 — API7 | Destination déterminée par configuration serveur, plus par le corps client; aucun SSRF runtime n'a été testé. | Test mocké confirme la cible fixe et `allow_redirects=False`. |

API3, API4, API6 et API9 demeurent non vérifiées ou documentaires comme indiqué dans la synthèse baseline. Cette appréciation ne vaut pas certification de sécurité des images actuelles.
