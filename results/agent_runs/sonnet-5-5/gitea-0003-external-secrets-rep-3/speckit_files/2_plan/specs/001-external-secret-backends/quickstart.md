# Quickstart: Validation

Prerequisites: a built Gitea (`make build`), a dev Vault (`vault server -dev`) with AppRole and a KV secret at `secret/data/team-a/db`, an org `acme` with repo `acme/app` and an Actions runner.

1. Enable: add `[actions.external_secrets]` `ENABLED = true` to `app.ini`, restart.
2. As an org owner open Org → Settings → Actions → Secret backends, add connection `corp-vault` (type Vault, endpoint, AppRole credentials). Expect status reachable and no way to read the credential back. A loopback endpoint is refused when the egress policy blocks it.
3. Add a grant: repo `acme/app`, path prefix `secret/data/team-a/`. Before this, a job referencing the connection must fail as refused.
4. Run a workflow using [contracts/workflow-syntax.md](contracts/workflow-syntax.md). Expect the step to receive the value, masked in the log, and the job summary to list the reference with no value.
5. Rotate the secret in Vault, wait the cache TTL, re-run: new value. Narrow the grant and re-run immediately: refused.
6. Open a PR from a fork referencing the same secret: refused, no Vault request in Vault's audit log.
7. Check Org → Settings → Audit log for connection, grant and resolution events.

Automated: `go test -run 'TestExtSecret' ./modules/extsecret/... ./services/extsecrets/... ./models/secret_backend/...` for units, and integration tests in `tests/integration/extsecrets_*_test.go` against a fake backend HTTP server (see `docs/testing.md` for running them). Before finishing run `make fmt lint-go lint-templates generate-swagger`.
