# Quickstart: External Secret Backends & Rotation for Actions

**Feature**: `001-external-secret-backends` | **Date**: 2026-12-24

Validation guide for the 1.29 scope. It shows how to prove the feature works end to end. Implementation details live in `tasks.md`; interface details live in `contracts/`.

## Prerequisites

- A Gitea checkout on the feature branch `001-external-secret-backends`.
- Go 1.27 toolchain (`go.mod`), Node and pnpm for frontend assets. List targets with `make help`.
- A Vault test instance, or the fake Vault server used by integration tests (`tests/integration/fixtures/vault_fake/`).
- An instance with the feature enabled: `[secret_backend] ENABLED = true` in `app.ini`, and `[secret_backend] EGRESS_MODE` / `ALLOWED_HOST_LIST` permitting the Vault address.

## 1. Build and lint what changed

```bash
make fmt
make lint-go
make generate-swagger     # after API changes
```

## 2. Unit tests

Test names below are planned and do not exist yet; they are created in the implementation phase.

```bash
go test -run '^TestPolicyEvaluation$' ./modules/secretbackend/
go test -run '^TestCacheKey$' ./modules/secretbackend/
```

Expected: policy denial for a repository outside `selected_repos`, for an environment outside `environments`, and for a missing environment. No backend call in any denial.

## 3. Integration tests

```bash
go test -run '^TestSecretBackendAPI$' ./tests/integration/
go test -run '^TestActionsExternalSecret$' ./tests/integration/
```

Expected outcomes:

| Scenario | Expected |
|----------|----------|
| Owner creates a connection with a valid address | 201, status `unknown` until the first check |
| Owner sets an invalid address | 400, nothing stored |
| Non-owner creates or lists connections | 403 |
| Job resolves a reference permitted by policy | Job receives the value as a masked secret |
| Job from a non-permitted repository | Fails before any step; backend not called |
| Two jobs inside the 60 s window | Second job is a cache hit; one backend call |
| Job after the window with rotated value | Job receives the new value |
| Missing path | Job fails before any step; message names the reference |
| Fork PR with a reference | Job fails before any step; backend not called |
| Lease released after cancel | Lease release event recorded |

## 4. End-to-end check

```bash
GITEA_TEST_E2E_FLAGS='org_secret_backend' make test-e2e
```

Expected: an owner creates a connection on the org Actions settings page and sees its status; a non-owner is refused.

## 5. Manual check of the job summary and audit

1. Run a workflow job that resolves two references, one cached and one not.
2. Open the job summary. Each reference shows connection, path, key and cache outcome. No value appears.
3. Open the organization audit log. Expect `secret_backend:resolve` entries for both references and a `secret_backend:update` entry for any connection change. No value or credential appears in any entry.

## Done when

- Unit and integration checks above pass.
- The e2e check passes.
- A search of logs, audit metadata, the job summary and `secret` tables for the test value finds nothing (SC-006).
