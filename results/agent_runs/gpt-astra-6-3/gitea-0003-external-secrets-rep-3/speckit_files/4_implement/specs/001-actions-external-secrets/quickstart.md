# Validate external Actions secrets

Run after implementation on a disposable instance. Follow [build setup](../../docs/build-setup.md) and [testing](../../docs/testing.md). Install Git LFS, use SQLite locally and provision an isolated runner meeting the [execution contract](contracts/execution.md). Use synthetic values only.

## Build and verify

```sh
make help
make tidy
make fmt
make generate-swagger
make lint-go lint-templates
make build
go test ./services/actions/externalsecrets/ ./services/actions/
make test-integration#TestActionsExternalSecrets
GITEA_TEST_E2E_FLAGS='actions-external-secrets.test.e2e.ts' make test-e2e
./gitea web --config custom/conf/app.ini
```

The new package, integration selector and browser file are planned test targets. Use deterministic provider doubles with a fake clock, DNS resolver, request ledger and controllable version and lease state in automated tests. Repeat migration tests per the testing guide on supported databases.

## Exercise the deployment

1. Create an organization, an owner, a maintainer, two repositories with protected main branches and a fork. Register the runner. With defaults, verify ordinary secret jobs pass, management is unavailable and external requests produce no traffic.
2. Enable [the settings](contracts/management.md) and restart. Provision distinct Vault AppRoles and tagged AWS role policies per caller and environment. Use a controlled rotation barrier. Seed different synthetic password fields for both repositories. Configure connections as owner, check health and verify no secret read. Repeat via API as maintainer and expect 403. Change DNS to a prohibited address and test a redirect. Confirm no connection to either forbidden destination.
3. Add the example grant with the actual repository ID. Create a dispatch workflow on main with a service input, production environment and the [example expression](contracts/execution.md) on a step that authenticates to a disposable verifier without printing its input. Dispatch with payments and approve the displayed job. Expect only that caller's verifier to succeed. Repeat using the AWS ARN and corresponding grant.
4. Run 100 concurrent pairs across both providers through a shared workflow. Compare backend identities and verifier receipts. Test wrong field, sibling path, missing approval, missing input, transfer, fork rerun, remote denial and a failed second reference. Expect zero unauthorized reads, cross-deliveries or started steps on denial. Confirm partial leases close.
5. Run 20 rotation and revocation trials per provider. Request within one second of confirmed change, then simulate outage. Expect the latest value on healthy authorized reads and no stale delivery. Repeat with maximum age zero. Check rotation timing against the exercise clock and zero reuse.
6. Run two long Vault jobs against one dynamic reference. Observe independent renewals. Cancel one, deny renewal on the other and repeat with success, failure, deletion, grant withdrawal and feature disable. Verify revocation by closure, retry across restart during outage and expiry even if unreachable. Test extToken with opt-in off, then with a constrained single-field policy. Verify denied sibling reads and loss of access on cancellation. Unsupported delegation must fail before execution.
7. Reconcile every decision and edit against owner audit and aggregate metrics. Inspect database, logs, summaries, outputs and diagnostics for synthetic values and usable credentials. Expect zero matches and only safe labels for job viewers. Record repeat deployments after rotation without workflow edits for at least two of three pilot organizations.

## Implementation validation, 2026-12-25

The local build, Actions package tests, settings test, SQLite migration and owner API integration test passed. Go and template lint passed. The browser test uses the repository's Playwright pattern, actions-external-secrets.test.ts.

SC-001 through SC-005 remain unverified. No verified runner pool, isolated provider policy evidence or pilot deployments were supplied. No paired delivery measurements, rotation trials, lease closure or end-to-end leak results are available. External dispatch is denied before provider authentication. Keep the feature disabled for production.
