# Quickstart: validating External Secret Backends

This guide lists runnable checks that prove the feature works end to end. For the shapes of the inputs and outputs, see [contracts/](contracts/). For the stored fields, see [data-model.md](data-model.md).

## Prerequisites

- A Gitea dev build (`make build`, see `make help`) with this in `custom/conf/app.ini`:

  ```ini
  [actions]
  ENABLED = true
  EXTERNAL_SECRETS_ENABLED = true
  ENDLESS_TASK_TIMEOUT = 3h
  [security]
  ALLOWED_HOST_LIST = 127.0.0.0/8   ; the dev Vault runs on loopback, which lax mode blocks without this
  ```

- A Vault dev server with TLS, because connections require `https`: run `vault server -dev-tls`, which listens on `https://127.0.0.1:8200`. Paste the CA file it prints into the connection's CA certificate field.
- An act_runner registered to the test org.

## Automated tests (primary validation)

| What | Command | Proves |
|---|---|---|
| Path normalization and grant matching | `go test -run '^TestNormalizePath$\|^TestMatchGrant$' ./services/actions/externalsecret/` | FR-010, FR-011, US3.1–2, US6.3 |
| Vault client against an `httptest` fake Vault | `go test -run '^TestVault' ./services/actions/externalsecret/` | KV v1/v2, leases, renew to deadline, TTL rejection, revoke-self, no body leakage |
| AWS client against an `httptest` fake | `go test -run '^TestAWS' ./services/actions/externalsecret/` | Session naming, JSON key pick, passthrough duration |
| Jobparser key and validation | `go test -run '^TestExternalSecrets' ./modules/actions/jobparser/` | Syntax rules and stripping from runner payload |
| OIDC claims | `go test -run '^TestCreateOIDCClaims$' ./services/actions/` | `environment`, `job_id` claims |
| Lease sweep | `go test -run '^TestExternalSecretLeaseSweep$' ./services/actions/externalsecret/` | Revoke on end/cancel/timeout/abandon, restart path, conditional state updates |
| End to end with mock runner and fake Vault | `make test-integration#TestActionsExternalSecrets` | US1–US7 flows: value in `task.Secrets`, isolation of two repos, fork skip, `pull_request_target` refusal, denied path fails the job with summary, audit rows, no value in the DB |
| API permissions and validation | `make test-integration#TestAPIOrgSecretBackends` | FR-002, FR-005, FR-006, FR-008, FR-024, US1.2–3, US1.5 |
| Migration | `make test-migration` (see `docs/testing.md`) | New tables create cleanly |

The integration test fake Vault is an `httptest.NewTLSServer` on loopback. Its certificate is passed as the connection's CA PEM, and loopback is allowed with `test.MockVariableValue(&setting.Security.AllowedHostList, ...)`. It records every request, so the tests can assert per-repository JWT `repository_id` claims (US3.3 and SC-005) and that the fake received no requests for fork runs (US6.1).

## Manual scenario (against a real Vault)

1. **Configure Vault**:
   - Enable the JWT auth method: `vault auth enable jwt`.
   - Point it at Gitea's issuer: `vault write auth/jwt/config oidc_discovery_url=<ROOT_URL>api/actions/oidc bound_issuer=<ROOT_URL>api/actions/oidc`.
   - Add a policy and a role bound to `repository_id` and `ref_protected`, as in [contracts/backend-identity-and-calls.md](contracts/backend-identity-and-calls.md).
   - Store a test value: `vault kv put secret/payments/db password=s3cr3t`.
2. **Connect the backend**: As an org owner, open **Org → Settings → Actions → Secret backends → New**. Create `vault-prod` (type Vault, the endpoint, role `payments-api`). Expected: the connection is saved, and **Check health** shows *reachable* with a timestamp.
3. **Network policy check**: Remove `127.0.0.0/8` from `ALLOWED_HOST_LIST`, restart Gitea and try to save the endpoint again. Expected: the save is rejected with the network policy message.
4. **Add a grant**: repository `payments-api`, pattern `secret/data/payments/*`, protected refs only.
5. **Resolve a secret**: Push a workflow to the protected default branch that uses `external-secrets` (see [contracts/workflow-syntax.md](contracts/workflow-syntax.md)) and runs `echo "${{ secrets.DB_PASSWORD }}"`. Expected:
   - the job log shows `***`;
   - the job summary lists `vault-prod  secret/data/payments/db  password  resolved`;
   - `vault audit` shows a read under the `payments-api` role.
6. **Denied path**: Change the path to `secret/data/other/db` and re-run. Expected: the job fails before any step runs, the summary says "not allowed by policy", Vault received no request, and the org audit log shows `actions:external_secret:deny`.
7. **Rotation**: Run `vault kv put secret/payments/db password=new` and re-run immediately. Expected: the new value is used. The masked output cannot be compared directly, so compare `sha256sum` output instead.
8. **Leases**: Enable the database secrets engine, reference `database/creds/payments`, then cancel the job mid-run. Expected: `vault list sys/leases/lookup/database/creds/payments` shows no lease within 1 minute.
9. **Fork pull request**: Open a pull request from a fork. Expected: the step sees an empty `secrets.DB_PASSWORD`, the summary says "skipped: fork pull request", Vault received no request, and the audit log shows `actions:external_secret:skip`.
10. **Feature off**: Set `EXTERNAL_SECRETS_ENABLED = false` and restart. Expected: the Secret backends menu entry is gone, the API returns 404, and the workflow from step 5 fails with "external secrets are disabled".

## Checking that no secret value is stored (SC-008)

After the integration test runs, the test asserts that `s3cr3t` does not appear in any of these:

- `action_task_external_secret`;
- `audit_event`;
- `action_run_job_summary`;
- `secret`;
- the task log file.
