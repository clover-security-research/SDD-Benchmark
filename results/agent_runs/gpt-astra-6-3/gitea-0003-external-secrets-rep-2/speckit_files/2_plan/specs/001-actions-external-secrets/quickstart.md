# Validation after implementation

Use a disposable Gitea development instance with Go and pnpm per docs/development.md, SQLite, Actions enabled, an owner, a maintainer, a fork contributor, two organization repositories and two verified deployment environments. Prepare a trusted compatible runner, controlled TLS provider fixtures, and isolated Vault KV v2 and AWS test accounts with [scope bindings](research.md). Use disposable synthetic values only.

From the repository root, run the planned test packages and start a local build. The integration test name below is proposed.

```sh
make help
make build
go test ./services/actions/externalsecrets/ ./services/actions/
GITEA_TEST_DATABASE=sqlite make test-integration#TestActionsExternalSecrets
./gitea web
```

1. Leave EXTERNAL_SECRETS absent. Run a local-secret workflow and the [external example](contracts/runtime.md). Expect local success, external rejection and zero probe or provider traffic. Set EXTERNAL_SECRETS = true under [actions] in custom/conf/app.ini and restart.
2. As owner create vault-prod and an AWS connection through the [management interface](contracts/management.md). Bind separate roles for each repo/environment pair. Test health, replace auth and grant billing production access to secret/data/billing and password. Repeat with an AWS JSON secret name. Verify no read during health checks. Repeat changes as maintainer and against another org through both channels. Expect denial and unchanged grants.
3. Dispatch the example with service input billing and verify a successful canary comparison without printing the value. Repeat on AWS. Compare provider audit identity with the job. Try billing2, missing input, encoded separator, wrong field, unverified environment, queued transfer and approved fork rerun through a reusable workflow. Expect no forbidden reads or steps and no fork authentication.
4. Run the integration fixture with 100 simultaneous attempts distributed across the four scopes. Verify unique task attribution and independent lease release. Inject a second-reference failure, redirect, changed DNS destination and provider outage. Expect no partial delivery, prohibited contact or fallback.
5. Use the publisher protocol to rotate each canary and rerun unchanged within 60 seconds. Expect only the replacement. Repeat with revocation, grant removal and connection replacement. Check blocked transitions, first-delivery timing and zero reuse. Deny renewal, cancel, disconnect and restart with a failed release. Verify job stop, retries and terminal [lease states](data-model.md).
6. Request passthrough with opt-in off, then on with a conforming test extension. Verify only the selected field works and access ends on completion. Native unsupported providers must deny. Compare owner audit with viewer summaries. Scan retained database, queues, logs, traces and summaries for synthetic markers, including split log writes. Expect zero disclosures.
7. Have five maintainers independently diagnose denied and unreachable jobs. At least four must identify both the failed slot and correct reason. Reconcile audit counts and metrics with the trial ledger before enabling the pilot.
