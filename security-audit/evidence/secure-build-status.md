# Preuve synthétique — builds sécurisés

Dernière vérification des tags locaux : `2026-12-21`. Les valeurs ci-dessous sont des IDs d’images, pas des digests publiés.

| Référence | ID image | Build |
|---|---|---|
| `crapi/crapi-community:secure-a7c0266` | `sha256:28f9e97a3a2796c771f5425d90718dc545ea72074b7bb0f0c719ea25efe10a61` | Terminé; tests Go du Dockerfile passés. |
| `crapi/crapi-web:secure-a7c0266` | `sha256:2820d7ee15aa1ff3fbde9652b9407738286484724e035d2fee1036d4726dc8ac` | Terminé; bundle UI compilé. |
| `crapi/crapi-identity:secure-17dc76f` | `sha256:fd393308e99a81c4f7b4fd5a4ba7c45abf91cd96009261ccb856881d8f622287` | Terminé; Spotless, tests Gradle et `bootJar` passés. |
| `crapi/gateway-service:secure-125fdf3` | `sha256:90e4bde8d375f1bd0a7a424f643b23ef509c00dc02e0d4a3bf44869c4bab8d5e` | Terminé; `go build` passé. |
| Workshop, tag `secure-125fdf3` | — | Build arrêté pendant l’étape de création des wheels; pas d’image finale. |
| Chatbot, tag `secure-125fdf3` | — | Non construit. |

La liste des conteneurs vérifiée contenait uniquement le stack original. Aucun volume ou réseau nommé `crapi-secure-*` n’était présent.
