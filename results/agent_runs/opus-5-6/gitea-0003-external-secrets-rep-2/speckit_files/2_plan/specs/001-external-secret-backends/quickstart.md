# Quickstart: Validating External Secret Backends

Proves the feature end to end. Syntax, API and identity details are in [contracts/](contracts/).

## Prerequisites

- Go, Node and pnpm as in `docs/build-setup.md`
- A runner registered to the instance
- Vault reachable over HTTPS with a certificate the Gitea host trusts. Vault must reach Gitea to verify tokens, or be given the public key

`app.ini`:

```ini
[actions]
EXTERNAL_SECRETS = true

[security]
; needed when Vault has a private address
ALLOWED_HOST_LIST = 10.0.0.5/32
```

## Automated checks

```bash
go test -run 'ExternalSecret' ./modules/actions/jobparser/ ./modules/externalsecrets/... ./models/secret/ ./services/externalsecrets/ ./services/actions/
make test-integration#TestExternalSecrets
make test-integration#TestAPIOrgSecretBackends
GITEA_TEST_E2E_FLAGS='tests/e2e/org-secret-backends.test.ts' make test-e2e
```

Integration tests use an in-process TLS server that imitates Vault and AWS and records every request, so "the backend was not contacted" is asserted directly.

## Manual scenarios

Set up the organization `acme` with repositories `payments` and `web`, then configure Vault as in [contracts/job-identity.md](contracts/job-identity.md#vault).

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | Add connection `vault` under Org → Settings → Actions → Secret backends | Listed as reachable, no grants | US1 |
| 2 | Save an address the outbound policy forbids | Refused with a clear message | US1, FR-012 |
| 3 | Open the page and API as a member who is not an owner | Refused | US1, FR-009 |
| 4 | Grant `payments` the path `secret/data/payments/*` and run a job using `secret/data/payments/db` | The job gets the value, the log shows `***` | US2 |
| 5 | Reference `secret/data/billing/db` | The job fails before its first step with "not permitted". Vault's audit log has no read | US2, FR-017 |
| 6 | Dispatch with `service` set to `../billing` | Same as 5 | US2, FR-024 |
| 7 | Open a fork pull request that uses a reference. Approve it. Repeat with `pull_request_target`, and with a `workflow_run` workflow it triggers | Every job fails as an untrusted run, Vault is not contacted | US3 |
| 8 | Change the secret in Vault, start a job at once | It gets the new value | US4 |
| 9 | Stop Vault, start a job | It fails with "backend unavailable" within about 30 seconds and is not requeued | US4, FR-031 |
| 10 | Resolve one path from `payments` and `web` | Vault's audit log shows two identities | US5 |
| 11 | In a job with `id-token: write`, request a token for the connection's audience | 401 | US5, FR-036 |
| 12 | Grant `production` on protected `main`. Run from `main`, from a branch, from a pull request, then from `main` after removing protection | Only the first works | US6 |
| 13 | Use a Vault database role with a 2-minute lease in a 5-minute job. End jobs by success, failure, cancellation and killing the runner | The login works throughout. Each lease is gone within a minute after Gitea records the end | US7, SC-008 |
| 14 | During a job with a lease, disable the connection. In another, restart Gitea before the job ends | The lease is released in both | FR-040, FR-042 |
| 15 | View the run as a writer, then signed out in a public repository | The reference list is shown only to the writer | US8, FR-050 |
| 16 | Use `secrets.ext_token('vault')` without, then with, a passthrough role | Fails, then a masked token that stops working after the job | US9 |

## No stored values

After the scenarios, search for a value used in them:

```bash
sqlite3 data/gitea.db .dump | grep -c 'THE_VALUE'   # 0
grep -r 'THE_VALUE' data/ log/                      # no matches
```

Task logs are compressed by default. Set `[actions] LOG_COMPRESSION = none` first so `grep` can read them.

## Performance

- Compare the start of the first step for a job with 20 references and one without: at most 5 seconds more in 95% of runs (SC-007).
- Start 200 jobs on one connection. The imitation backend must never see more than 10 requests at once from one Gitea process (SC-009).
