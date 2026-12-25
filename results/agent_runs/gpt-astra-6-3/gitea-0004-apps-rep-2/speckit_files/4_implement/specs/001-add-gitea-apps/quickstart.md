# Validate Gitea Apps after implementation

Use an isolated checkout with Go 1.27.4, Git, Make, Node and pnpm as specified by package.json, and Playwright browsers. Run from the repository root. SQLite is the local default. The Apps test file below is planned.

```sh
make help
make build
make generate-swagger
make swagger-validate
make fmt
make lint-go lint-js lint-css lint-templates
make test-migration
make test-backend
make test-frontend
make test-integration
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e
```

Repeat migrations and integration coverage on MySQL, PostgreSQL and SQL Server per docs/testing.md. Verify an upgraded instance retains ordinary OAuth clients and existing webhook behavior. For manual trials run `./gitea web`, complete local setup and open /api/swagger. Use a test callback and webhook receiver reachable under instance policy. Keep credentials out of logs.

## Acceptance walkthrough

Use [interface definitions](contracts/apps.md) and [state rules](data-model.md). Create a developer, site admin, two customer owners, a repository admin and a contributor. Give the first customer private repositories alpha, beta and gamma. Give the contributor write on alpha and read on beta.

1. Register ReleaseDesk personally and another app as an organization owner. Verify bot identity, unchanged seat count and one-time secrets. Race duplicate registrations, owner quota and third key attempts. Confirm no partial records. Sign proofs with both keys, delete one and verify only the surviving key works. Test wrong issuer, fingerprint, algorithm and clock boundaries with a controlled clock.
2. Request ReleaseDesk as repository admin. Confirm notification without access. Approve alpha and beta with release write. Install for the second customer in all mode and create a repository there. Verify the next token includes it. Use the sample narrowed request and publish on alpha as the bot. Expect denial on beta and gamma. Try mixed invalid scope, empty selection, current-token revocation and expiry.
3. Repeat allowed and denied reads and writes with contents and packages permissions over Git HTTP, LFS and linked registries. Confirm branch protection blocks unauthorized pushes even with write. Add a bot allowlist entry and verify it cannot expand scope. Transfer alpha away and remove the final selection. Neither remains accessible. Restore fixtures with fresh credentials.
4. Queue a failing push delivery, then suspend locally. Immediately retry every protocol, mint, replay and delegated action. All must fail for this customer only. Suspend and restore globally. Local suspension persists. Restore locally and require fresh bot tokens. Uninstall and reinstall and verify a new ID and permanent rejection of old tokens.
5. Capture selected and unselected pushes, membership and mandatory lifecycle notices. Verify body signatures, installation IDs, one initial match, delayed retries and owner replay history. Change permissions and subscriptions. Compare notifications, Updated lines, existing token snapshot and fresh token. Require a status and check on a protected branch. Fail then pass each on the current head and verify merge eligibility.
6. Decline then grant consent. List alpha and beta only. Publish as contributor on alpha and deny beta writes. Verify all five delegated publication types display via ReleaseDesk. Renew, revoke and retry access and refresh. Confirm historical labels survive deletion.
7. Submit a manifest, review once and redeem the callback code concurrently. Exactly one response contains credentials. Test cancellation, expiry, invalid fields and safe diagnostics. Exercise approved internal images, blocked redirects, sixth redirect, timeout, oversized and corrupt images. Verify offline rendering and unchanged previous logo on failure.
8. Disable personal creation and verify organization creation. Disable Apps and verify access and dispatch stop while unrelated OAuth works. Inspect audit fields for completeness and secret exclusion. Reconcile admin counts, hourly issues, delivery ratio and mapped deactivations with fixtures.

## Release evidence

Record zero successful out-of-scope actions, correct authorship on every publication and immediate isolation in every suspension trial. Observe ten owners predicting access before approval and ten developers submitting valid manifests. Require at least nine successes in each group without help or re-entry. Compare distinct matching deactivations against the fixed partner machine-user baseline by June 2027, targeting at least 30%.

### Local verification on 2026-12-25

SQLite service tests covered one-time manifest confirmation and redemption, key removal, refresh rotation and revocation, empty and invalid subsets, snapshot pruning, local and global suspension, restoration, audit fields, hourly issuance and active installation counts. The REST integration test covered registration ownership, repository access denials, check creation and completion, commit listing and self-revocation. The webhook test verified the signature on received bytes, the first retry deadline and suppression after suspension. These checks do not establish production success rates.

| Evidence | Status |
| --- | --- |
| Ten-owner access prediction trial | Pending participants |
| Ten-developer onboarding trial | Pending participants |
| Cross-protocol isolation, attribution and seat measurement | Partial automated coverage only |
| Partner baseline and June 2027 deactivation comparison | Pending partner data and observation date |

### Configuration cheat sheet

Under `[apps]`, `ENABLED` and `ALLOW_PERSONAL_REGISTRATION` default to true. Disabling personal registration leaves existing apps manageable. `MAX_PER_OWNER` defaults to 100. `INSTALLATION_TOKEN_LIFETIME` defaults to its maximum of 1h. `USER_TOKEN_LIFETIME` defaults to 8h. `MAX_LOGO_SIZE` defaults to 1048576 bytes. Use the same settings on every node. For optional migration reporting, set `MACHINE_USER_BASELINES` to a JSON array of numeric mappings such as `[{"machine_user":7,"account":3,"apps":[2,5]}]`.

### Additional local verification

The SQLite migration suite and the Apps migration on MySQL and PostgreSQL passed. The browser installation scenario passed in Chromium, Firefox and WebKit. All 352 frontend tests passed in the Playwright container. Protocol tests exercised private-repository denial, LFS upload denial, unlinked registry denial and suspension of Git and registry access. OAuth tests exercised refusal, exact callback matching, delegated repository listing, refresh rotation and grant revocation.

SQL Server, a multi-node rollout, participant trials and the June 2027 partner comparison remain unverified.
