# Extraits réels — sources sécurisées

Ces tests ont été exécutés sur le working tree `secure-version`; ce résultat ne représente pas encore une image sécurisée reconstruite.

## API1 / API5 / API7 / API10

Les quatre tests d'accès Workshop et les deux tests callback/TLS simulés utilisés sur la baseline :

```text
Found 6 test(s).
Ran 6 tests in 2.733s
OK
```

## API2

`gradlew.bat test --no-daemon --tests com.crapi.config.JwtProviderTest` :

```text
BUILD SUCCESSFUL in 44s
```

## API8 CORS

`go test -mod=vendor ./api/middlewares`, avec les deux tests réutilisés avant/après :

```text
ok crapi.proj/goservice/api/middlewares 0.023s
```

## Limites

Ces résultats valident des fonctions et middleware des sources avec fixtures/mocks. Ils ne remplacent pas les tests Postman authentifiés, les tests de journalisation avec canari fictif ou un handshake TLS entre services construits. Les conteneurs actifs sont restés inchangés.
