# Quickstart: Validate External Secret Backends

Proves the feature end to end against a real Vault. References: [workflow syntax](contracts/workflow-syntax.md), [REST API](contracts/rest-api.md), [backend setup](contracts/backend-identity.md).

## Prerequisites

- Built Gitea (`make build`) reachable at `http://localhost:3000/`, and one registered runner
- `vault`, `curl` and `jq`
- Organization `acme` with repositories `payments` and `other`, an owner token in `$OWNER_TOKEN`, and a fork of `payments` owned by a user without write access

```ini
[security]
ALLOWED_HOST_LIST = loopback

[actions]
EXTERNAL_SECRETS = true

[audit]
RECORD_OUTPUT = database
```

## Setup

1. Start Vault with TLS. It prints the CA path and root token to export as `VAULT_CACERT` and `VAULT_TOKEN`:

   ```shell
   vault server -dev -dev-tls
   export VAULT_ADDR=https://127.0.0.1:8200
   vault audit enable file file_path=/tmp/vault-audit.log
   vault kv put secret/payments password=marker-value-1
   ```

2. Configure JWT authentication as in [backend setup](contracts/backend-identity.md#vault-with-jwt), using `http://localhost:3000/` as the root URL, `https://127.0.0.1:8200` as the audience and the ID of `payments`. For role `payments`, leave out the `environment` mapping.

3. Connect and grant:

   ```shell
   API=http://localhost:3000/api/v1/orgs/acme/actions
   AUTH="Authorization: token $OWNER_TOKEN"
   jq -n --rawfile ca "$VAULT_CACERT" '{name:"vault-prod", type:"vault", endpoint:"https://127.0.0.1:8200",
     auth_method:"jwt", vault:{auth_mount:"jwt", role:"payments"}, ca_cert:$ca}' |
     curl -sS -H "$AUTH" -H 'Content-Type: application/json' -d @- "$API/secret-backends"
   curl -sS -H "$AUTH" -H 'Content-Type: application/json' \
     -d '{"repositories":["acme/payments"],"paths":["secret/data/payments"]}' \
     "$API/secret-backends/vault-prod/grants"
   curl -sS -H "$AUTH" -H 'Content-Type: application/json' \
     -d '{"repository":"acme/payments"}' "$API/secret-backends/vault-prod/test"
   ```

   Expected: 201, 201, then `"ok": true`.

4. Push this workflow to `payments`:

   ```yaml
   on: [push, pull_request, pull_request_target, issue_comment, workflow_dispatch]
   jobs:
     read:
       runs-on: ubuntu-latest
       steps:
         - run: |
             echo "value: $PASSWORD"
             printf %s "$PASSWORD" | sha256sum
           env:
             PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/payments', 'password') }}
   ```

## Scenarios

| # | Do | Expect | Covers |
|---|----|--------|--------|
| 1 | Push to `payments` | Job succeeds; log shows `value: ***` and the hash of `marker-value-1` | US1 |
| 2 | Change the path to `secret/data/billing` and push | Fails before the first step as "not permitted"; no new line in the Vault audit log | US1, SC-003 |
| 3 | Push the workflow to `other` | Same as 2 | US1 |
| 4 | Open a pull request from the fork, approve it, re-run it, and comment on it as its author | Every run is refused; no new line in the Vault audit log | US2, SC-004 |
| 5 | `vault kv put secret/payments password=marker-value-2` and re-run at once | Hash of the new value | US3, SC-002 |
| 6 | `vault kv delete secret/payments` and re-run, then restore it | Fails; the old value is not used | US3 |
| 7 | Stop Vault and re-run while another workflow without references is queued | The other workflow starts normally; the first fails after about 30 s | US3, SC-008 |
| 8 | Grant `other` in Gitea but leave the Vault role bound to `payments` | `other` fails, refused by Vault | US4 |
| 9 | `grep repository_id /tmp/vault-audit.log` | Reads carry repository and run IDs | US4, SC-005 |
| 10 | Restrict the grant to `production` on protected `main`; run with that environment on `main`, on a branch, and after removing protection | Only the first run resolves | US5 |
| 11 | Grant a dynamic secret with a 1 minute lease to a 3 minute job; restart Gitea while it runs, then let it end or cancel it | The credential works throughout and stops within a minute of the end; `vault list sys/leases/lookup/<mount>/creds/<role>` finds nothing | US6, SC-009 |
| 12 | Open the organization's audit log and resolutions, then the run as an anonymous visitor | Changes and results listed without values; the visitor sees no references | US7 |
| 13 | Enable passthrough, use the token on a granted and another path, and again after the job | Works, refused, refused | US8 |
| 14 | Point a connection at a private address that is not allowed, and at a server that redirects | Both blocked with the same message | SC-010 |
| 15 | Set `EXTERNAL_SECRETS = false` and restart | Pages return 404, the job fails with a clear message, other workflows are unaffected | FR-044 |

Scenario 10 needs a second Vault role that maps `environment`. For the redirect in scenario 14, any local HTTPS server that returns 302 will do.

**Leak check (SC-006)**: after scenario 1, none of these may match. The database command is for SQLite.

```shell
sqlite3 data/gitea.db .dump | grep -c marker-value
grep -rc marker-value log/ | grep -v ':0$'
```

Compressed job logs are not searchable this way. Set `LOG_COMPRESSION = none` before running the check and include `data/actions_log/`.

AWS is covered by integration tests with a fake server. Before release, repeat scenarios 1, 2, 5, 8 and 9 (CloudTrail) with a real AWS account.

## Automated checks

```shell
go test ./modules/secretbackend/ ./modules/actions/jobparser/ ./models/secretbackend/ ./services/secretbackend/ ./services/actions/
make test-integration#TestActionsExternalSecret
make test-integration#TestAPIOrgSecretBackend
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/secret-backends.test.ts' make test-e2e
make lint-go lint-js lint-templates swagger-check
```
