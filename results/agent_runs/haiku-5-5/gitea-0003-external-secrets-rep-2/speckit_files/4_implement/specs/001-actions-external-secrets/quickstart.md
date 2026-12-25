# Quickstart: Validate Actions External Secret Backends

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Contracts**: [rest-api.md](contracts/rest-api.md), [workflow-and-config.md](contracts/workflow-and-config.md), [audit-events.md](contracts/audit-events.md)

This guide lists the scenarios that prove the feature works end to end. Use it after implementation, from the implementation checklist in `tasks.md`. Each scenario names the spec requirements it covers.

## Prerequisites

- A Gitea build from this branch with the Go toolchain and Node dependencies installed (see `docs/development.md`).
- Git LFS installed for integration tests (`docs/testing.md`).
- For a manual run: a HashiCorp Vault dev server with AppRole and KV v2 enabled, or an AWS account with an IAM role that can read one Secrets Manager secret. The automated scenarios below need neither; they use fake backends.
- Instance configuration for manual runs:

```ini
[actions]
EXTERNAL_SECRETS = true
EXTERNAL_SECRETS_CACHE_TTL = 60
```

## Automated checks

List the available targets first with `make help`.

```bash
make test-backend#TestExternalSecret
make test-integration#TestExternalSecret
```

Single unit test packages:

```bash
go test -run '^TestSecretBackend' ./models/secret/
go test -run '^TestBackendResolve' ./services/secrets/
go test -run '^TestVault' ./modules/secretbackend/vault/
```

Lint and generated files:

```bash
make fmt
make tidy        # after the go.mod change for the AWS SDK
make generate-swagger
make lint-go
```

## Scenarios

### S1. Feature is off by default (FR-036)

1. Start Gitea with the default `[actions]` settings.
2. Request `GET /api/v1/orgs/{org}/actions/secret-backends` as an organization owner.

**Expected**: the route is not available. No connection can be created.

### S2. Owner creates a connection and sees health (FR-001, FR-002, FR-003, FR-006, SC-007)

1. Enable the feature.
2. As an organization owner, `POST /api/v1/orgs/{org}/actions/secret-backends` with a Vault endpoint, `approle` auth and a path rule.
3. Read the connection back.

**Expected**: 201. The response has health fields and no `credentials`. The health check reports `reachable: true` against a working backend.

### S3. Invalid endpoints are refused with a reason (FR-004, User Story 2.2)

Create connections with each of these endpoints and confirm each returns 400 with a message that states the reason:
- `http://vault.example.com`: "endpoint must use https"
- `not a url`: a malformed endpoint message
- a host that the instance egress policy blocks (for example a loopback address in `strict` mode)

**Expected**: no connection is saved for any of them.

### S4. Non-owners cannot manage connections (FR-009, User Story 2.4)

As an organization member who is not an owner, send create, update, delete and policy-change requests.

**Expected**: each is refused with 403 and no change is recorded.

### S5. Job receives the value, masked, and no Actions secret is created (User Story 1, FR-015, FR-016)

1. Connection `prod-vault` with `selected_repos` listing `backend`.
2. A workflow in `backend` with `run: echo "${{ secrets.ext('prod-vault', 'kv/data/ci/app', 'token') }}"`.
3. Run the job through a runner (or the integration harness's fake runner).

**Expected**: the job's environment contains the value; the log shows `***`; the Actions secret list of the repository and organization has no entry with that name or value.

### S6. Same reference in several places resolves once (FR-014, User Story 1.2)

Reference the same `(connection, path, key)` in `env`, `run` and `with`. Count backend calls in the fake backend.

**Expected**: one read per job; every reference receives the same value.

### S7. Repository outside the policy is refused before any read (FR-010, FR-011, SC-001)

1. Connection granted to `backend` only.
2. A job in repository `other` references it.

**Expected**: the job fails at start with "connection "prod-vault" is not available to this repository". The fake backend receives no request. An audit row `org:actions:secretbackend:resolve:refused` exists with no value.

### S8. Path outside the rules is refused (FR-007, User Story 3.2)

Reference `kv/data/secret/x` where the rule is `kv/data/ci/*`.

**Expected**: the job fails at start; no backend request.

### S9. Cross-repository isolation (FR-022, SC-002)

Two permitted repositories resolve the same `(connection, path, key)` in quick succession.

**Expected**: each job receives a value resolved for its own repository. A cache entry created for one repository is not served to the other: the fake backend shows one read per repository.

### S10. Fork pull request gets nothing (FR-033, FR-034, SC-005)

Trigger a pull request from a fork that references `secrets.ext`.

**Expected**: the job fails at start with "external secrets are unavailable for this trigger". The fake backend receives no request, and no passthrough token is issued.

### S11. Cache TTL behaviour (FR-020, FR-021, FR-026, User Story 4.1 to 4.3)

1. Set `EXTERNAL_SECRETS_CACHE_TTL = 60`. Resolve a value, then resolve again within 60 s.
2. Change the value in the fake backend. Resolve after 60 s.
3. Set the TTL to 0 and resolve twice.

**Expected**: step 1 makes one backend call; step 2 receives the new value; step 3 makes one call per resolution.

### S12. Revocation stops serving the value (FR-027, SC-004, User Story 4.4)

1. Resolve a value (cached).
2. Revoke it in the fake backend. Start a new job.

**Expected**: the job fails with "connection "prod-vault" refused access to ..."; the next job also fails; the cached value is not served (the connection generation changed).

### S13. Deletion and policy removal take effect at once (FR-028, User Story 4.5)

1. Cache a value. Remove the repository from the policy. Start a job in that repository.
2. Delete the connection. Start a job that references it.

**Expected**: both jobs fail at start without waiting for the TTL.

### S14. Leases renewed for the job's duration and released (FR-023 to FR-025, User Story 5)

With a fake Vault that issues a 20 s lease, run a job that lasts 60 s.

**Expected**: Gitea renews the lease before expiry; the credential stays valid to the end; the lease is released when the job completes (fake backend records revoke). If the fake backend refuses renewal, the job is cancelled with "external credential is no longer valid".

### S15. Passthrough (FR-030 to FR-032, User Story 6)

1. Passthrough off: a job requests passthrough. **Expected**: fails at start; no token issued.
2. Owner enables passthrough on a Vault connection. A permitted job requests it. **Expected**: the job receives a child token; the token is revoked when the job completes.
3. A non-permitted job requests it. **Expected**: refused.
4. Enable passthrough on an AWS connection. **Expected**: 400, "passthrough is not available for AWS connections in this release".

### S16. Job summary and audit (FR-037 to FR-039, SC-008, SC-009)

Run a job with served, cached and refused references. Change the usage policy.

**Expected**: the job summary lists each reference with its outcome and no value. The audit log holds one resolution row per reference and one policy row, each naming the actor, with no value and no credential material.

## Done when

- Every scenario above passes in the automated suite or in a manual run with the noted backend.
- `make lint-go` and `make generate-swagger` produce no diff.
- The spike items in research.md (R2 parser acceptance, R7 cron per instance, environment field, job summary location) are resolved and recorded there.
