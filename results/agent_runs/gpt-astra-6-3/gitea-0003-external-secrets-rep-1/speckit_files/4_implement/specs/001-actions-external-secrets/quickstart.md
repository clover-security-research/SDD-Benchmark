# Validation after implementation

Use an isolated checkout with the repository Go toolchain, Node, pnpm, SQLite and a compatible test runner. Prepare disposable Vault and AWS accounts with scope-specific policies, synchronized version authority, audit access and synthetic markers. Use a provider extension supporting key-limited revocation for the positive direct test. Never use production credentials.

```sh
make help
make build
go test ./services/actions/externalsecrets/...
make test-integration#TestActionsExternalSecrets
./gitea web
```

Complete local installation, enable Actions and register the runner. Create an org, owner, maintainer, payments and sibling repos and a fork. Verify ordinary local-secret jobs succeed and management and external jobs are blocked by default. Set the following in custom/conf/app.ini and restart.

```ini
[actions]
EXTERNAL_SECRETS = true
EXTERNAL_SECRETS_REUSE_TTL = 60s
```

1. Follow [management](contracts/management.md) to bind payments with no environment and grant secret/data/billing key password. Check health and credential omission. Repeat UI and API as maintainer and site admin without ownership. Expect denial. Use instrumented DNS and redirect fixtures to confirm zero prohibited contacts on save and runtime calls.
2. Put the [example](contracts/workflow.md) under an executable job in a dispatch workflow with service input. Set billing and compare a synthetic marker in memory, emitting only pass/fail. Repeat for AWS with its exact name. Match every success to scope and job in backend audit.
3. Try a different input, missing key, sibling, unapproved environment, transferred repo, fork and target-context rerun through nested calls. Expect no unauthorized reads or tokens. Verify approved environment separately. Deny backend policy and simulate outage. Confirm no fallback, partial delivery or steps.
4. Run 100 rotation and revocation trials per provider within 60 seconds, pausing a pending delivery during changes. Require zero stale deliveries. Check miss counters, participating orgs and rotation latency including unknown timestamps.
5. Run concurrent dynamic jobs. Cancel one and verify independent renewal. Exercise timeout, runner loss, renewal denial, restart during failed release and feature disable. Confirm watchdog stop and eventual release or expiry in [access records](data-model.md). Test direct mode with each opt-in absent, unsupported key scope and both enabled. Verify only approved reads and rejection after termination.
6. Scan retained SQL, logs, outputs, summaries and audit for synthetic markers and temporary tokens with zero matches. Require 9 of 10 owner-maintainer pairs to complete setup and first run unaided within 15 minutes and all three reviewers to trace a failed job within five minutes.

## Implementation verification

The test deployment needs an instance-controlled coordination service. Set `EXTERNAL_SECRETS_AUTHORITY` to its HTTPS origin and inject `GITEA_EXTERNAL_SECRETS_AUTHORITY_TOKEN` into each server process. No authority means no delivery. The authority must be independent of organization administrators, authenticate each request, constrain the identity and exact resource independently, and register every acquisition before any provider mutation. A native Vault or AWS endpoint alone does not implement this protocol.

The server sends authenticated JSON POSTs to `/v1/{operation}`. Every request carries operation UUID, task, connection, revision, binding and sequence. Scope operations additionally carry org, repo, environment (zero for none), endpoint, provider, identity, path, key and direct mode. The authority must implement these operations.

- `reserve` fences policy and resource writers, validates the binding and establishes durable recovery before login. Match AWS role sessions by operation UUID and mandatory scope tags. Match Vault logins via the audited X-Gitea-Operation header and `correlate` the accessor. Release must prevent late acquisition after timeouts.
- `issue` creates short-lived key-only authority. Reject whole-document grants or delayed revocation. `validate` confirms the current resource version under the reservation. For dynamic Vault credentials the operation UUID identifies the issuance.
- `ack` validates the offer before first execution. Hold the provider fence through acknowledgement. `renew` checks version and policy and renews only a still-active lease. Reject replay and never restore a released operation.
- `release` revokes the whole operation idempotently under fresh authentication. Return success only on confirmed termination or confirmed expiry. Recovery uses the operation UUID without a job token or a deleted connection's credentials.

A successful JSON response echoes `Operation` and returns `Scoped`, `Correlated`, `Fenced`, `Revocable`, `Policy`, `Version`, Unix `ValidUntil`, optional Unix `Rotated` and, for direct access, `KeyOnly` and the single issuance `Token`. Release returns `Operation` and `Released`. Denials use HTTP 403. Never log request or response bodies. Rotate the coordination endpoint only after all nodes have drained.

Local checks passed for migration 370 on SQLite, PostgreSQL 16 and MySQL 8.4, SQLite owner API and page rendering, default-off behavior, synthetic Vault reads, signed AWS STS and AWSCURRENT requests against a mock transport, replay denial, direct opt-ins, revocation retry, rotation rejection, and retained audit markers. Outstanding rollout gates include SQL Server, real runners and provider-side enforcement, chunk-split masking, retained-log and artifact scans, 100 invalidations per provider, backend attribution, and pilot targets SC-001–005. Do not enable production rollout on synthetic evidence alone.
