# Extraits réels — baseline

SHA sources : `b5fc307f3e5f875809b095b771108ef342a33724`. Les sorties sont résumées sans données de compte ni secrets.

## Workshop fonctionnel isolé

Commande Django sur sources baseline, avec PostgreSQL éphémère :

```text
Found 12 test(s).
Ran 12 tests in 5.800s
OK
Destroying test database for alias 'default'...
```

## API1 / API5

Quatre tests de politique attendue, sur les mêmes fixtures, ont été lancés contre les sources baseline :

```text
Found 4 test(s).
FFFF
Ran 4 tests in 0.999s
FAILED (failures=4)
```

Les trois refus d'accès attendus renvoyaient `200`; le GET par VIN renvoyait la demande de l'autre utilisateur au lieu d'une liste vide.

## API2

La classe de régression JWT réutilisée avant/après :

```text
com.crapi.config.JwtProviderTest > validatesOnlyUnexpiredRs256TokensSignedByConfiguredKey FAILED
com.crapi.config.JwtProviderTest > generatedApiKeysContainAnExpiration FAILED
2 tests completed, 2 failed
BUILD FAILED
```

Le premier échec est l'assertion de rejet du JWT non signé; le second est l'absence d'expiration sur l'API key baseline.

## API7 / API10 — destination et TLS simulés

Les deux tests utilisent `requests.get` remplacé par un mock; aucun trafic réseau sortant :

```text
Found 2 test(s).
FF
Ran 2 tests in 1.626s
FAILED (failures=2)
```

Le premier a observé que le mock recevait exactement la destination contrôlée par le client; le second a capturé `verify=False`.

## API8 CORS

Test Django Client depuis le code Workshop baseline :

```text
status=404 allow_origin=*
```

Test Go baseline avec les assertions réutilisées sur les sources sécurisées :

```text
TestUnlistedOriginReceivesNoCORSGrant: unexpected CORS grant ... "*"
TestListedOriginReceivesCORSGrant: unexpected allowed origin: "*"
FAIL crapi.proj/goservice/api/middlewares
```

La requête Django 404 est volontairement non mutatrice. Les vérifications de logs restent statiques et ne sont pas présentées comme un test runtime.

## Fonctionnel local, lecture seule

```text
GET /health status=200 bytes=2
```

Cette requête a été envoyée à l'instance active sans authentification ni mutation; ce n'est pas un run Newman/Postman.
