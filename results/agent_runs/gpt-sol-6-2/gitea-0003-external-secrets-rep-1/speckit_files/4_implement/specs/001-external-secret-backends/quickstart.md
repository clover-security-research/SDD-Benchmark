# Validate External Secrets

Run from the repository root after implementation. Use an isolated SQLite instance, a supported runner, a disposable Vault with KV v2 and a renewable dynamic engine, and a disposable AWS Secrets Manager secret. Use test values throughout. Configure TLS and the instance outbound allow policy for Vault, AWS and STS.

```sh
make build
./gitea web --config /absolute/path/to/test-app.ini
```

Start with the flag absent. Register the runner to the test organization, create a repository and dispatch an existing built-in secret workflow. Confirm legacy delivery succeeds and the backend management routes are unavailable. Set `EXTERNAL_SECRETS = true` under `[actions]` in the test config and restart.

1. Set up the provider trust profiles in the [interface contract](contracts/interfaces.md) and [research notes](research.md). Create connections and exact grants in the organization settings or API. Verify that owner reads omit auth material, non-owner requests are denied, and the health result changes after a scheduled probe. Confirm a blocked destination receives no request.
2. Commit a dispatchable workflow with a reusable child job using the example declaration. Seed a known sentinel field in each provider and use a step that checks it by comparison without printing the value. Dispatch for authorized and unauthorized inputs, repositories and environments. Check that an environment job waits for approval, reruns require approval again, and provider audit identifies the invoking repository and applicable environment. Deny provider policy while retaining the Gitea grant and expect a pre-step failure. Submit a fork PR, approve the run and rerun it as maintainer. Expect no backend issuance.
3. Rotate the seeded field and dispatch again immediately after the provider confirms the update. Expect the new value. Revoke access and dispatch again within 60 seconds. Expect a pre-step failure. Use the provider's version timestamp and the first successful new-version delivery to verify the rotation metric where observable.
4. Run two jobs that acquire Vault leases. Observe independent acquisition and renewal, then cancel one and finish the other. Confirm each credential loses backend access at its own termination. Repeat with a reachable backend after a transient release failure, with forced provider revocation, and with a grant removed during execution. Observe release retries or bounded expiry and job failure when lease validity is lost. Repeat for approved passthrough and verify scope and opt-in denial.
5. Review summaries, audit history, runner log uploads and the test database and log storage for seeded values and issued credentials. Confirm references and outcomes appear only to authorized viewers, lifecycle and resolution counts agree with trial activity, and no seeded material was persisted. Time and record unsupported pilot attempts as well as completed first runs for the 90% onboarding measure.

Run automated verification after implementation:

```sh
make test-backend
make test-integration
make test-migration
make lint-go lint-templates
```

Use the test selectors in [repository testing guidance](../../docs/testing.md) for focused reruns. Run the targeted Playwright organization settings and job-view scenarios using the corresponding test file filter. Run `make fmt`, `make tidy` if dependencies changed, and `make generate-swagger` for the API changes.

## Acceptance results

The automated Vault test uses the normal Gitea claim path against a disposable TLS Vault with a test-only JWT mount and KV v2 secret. Set `SSL_CERT_FILE` to the Vault test CA, and set `GITEA_TEST_EXTERNAL_VAULT_ADDR` and `GITEA_TEST_EXTERNAL_VAULT_TOKEN` for the disposable instance.

```sh
go test -tags 'sqlite sqlite_unlock_notify' -run '^TestActionsExternalSecretRotation$' ./tests/integration/
GITEA_TEST_E2E_FLAGS='tests/e2e/actions-external-secrets.test.ts' make test-e2e
```

| Criterion | Result |
| --- | --- |
| SC-001 Pilot onboarding | Pending. All six targeted browser checks passed across Chromium, Firefox, and WebKit, including owner setup and grants. A timed pilot with owners and maintainers is still required. |
| SC-002 Provider authorization | Vault 1.21.4 accepted the signed repository, organization, broker, and environment claims and an exact KV grant. The fork-origin and incompatible-runner tests withheld delivery. The AWS SDK test verified a regional STS request with repository and environment tags and an exact ARN session policy. Live AWS enforcement is pending. |
| SC-003 Rotation and revocation | A second Vault delivery immediately returned the updated value. Removing the provider role caused the following attempt to fail before execution. The AWS SDK test observed fresh `AWSCURRENT` reads and denial without fallback. Live AWS rotation is pending. |
| SC-004 Lease lifecycle | A disposable Vault and PostgreSQL database produced separate credentials, renewed one, and revoked each independently. A real Vault passthrough token could read its exact resource, could not read a different resource, and lost access on release. Vault denied a release under a temporary policy and confirmed release after policy restoration. Simulated provider tests also covered partial acquisition. |
| SC-005 Durable records | The live Vault managed test uploaded a test value through the runner log, output, and summary interfaces and checked that the persisted values were masked. Reporting tests checked job and owner audit access. A full live AWS and dynamic-credential sentinel scan is pending. |

Live AWS acceptance requires a disposable secret, a role with the session-tag policy, and bootstrap credentials. Pilot timing requires participation from the pilot group.
