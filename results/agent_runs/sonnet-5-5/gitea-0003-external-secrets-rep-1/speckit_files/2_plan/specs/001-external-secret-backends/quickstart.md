# Quickstart: validating the feature

Prerequisites: Go toolchain per `go.mod`; a dev instance with `[actions] ENABLED=true` and `EXTERNAL_SECRETS=true`; fake backends come from `httptest` in tests, or a local `vault server -dev` for manual checks.

## Automated
```bash
go test -run 'TestNormalizePath|TestGrantMatch|TestCache|TestVault|TestAWS' ./services/secretbackend/
go test -run 'TestExternalSecretsTaskAssembly|TestAPIOrgSecretBackend' ./tests/integration/   # via make test-sqlite#...
make lint-go lint-templates generate-swagger
```
Expected: traversal/encoded-path cases rejected; cache never serves an ungranted repo; fork and maintainer-approved fork runs make zero backend calls; 50 concurrent resolves make one backend read; deleting a connection empties cache and leases; API never returns credentials.

## Manual (US1–US3)
1. Org owner creates a Vault connection (UI: org settings → Secret Backends); health shows healthy.
2. Without a grant, a workflow referencing it fails before steps with "not granted".
3. Add a grant (repo, path `kv/data/apps`); rerun: step sees the value, log shows `***`.
4. Open a fork PR with the same workflow: no value, Vault audit shows no read.
5. Rotate the secret, wait 60 s, rerun: new value. Delete the connection: next run fails.

See [contracts/](contracts/) and [data-model.md](data-model.md) for formats.
