# Validation after implementation

Use an isolated checkout with the repository Go toolchain, Node, pnpm, SQLite and a compatible test runner. Prepare disposable Vault and AWS accounts with scope-specific policies, synchronized version authority, audit access and synthetic markers. Use a provider extension supporting key-limited revocation for the positive direct test. Never use production credentials.

```sh
make help
make build
go test ./services/actions/externalsecrets/...
make test-integration#TestActionsExternalSecrets
./gitea web
```

The package and named integration test are planned additions. Complete local installation, enable Actions and register the runner. Create an org, owner, maintainer, payments and sibling repos and a fork. Verify ordinary local-secret jobs succeed and management and external jobs are blocked by default. Set the following in custom/conf/app.ini and restart.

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
