# Gitea Apps validation guide

Run these scenarios against the implemented feature. Start with the toolchains in `go.mod` and `package.json`, Git and Git LFS, Playwright for browser checks, and a disposable SQLite instance. Use a test mail sink, a policy-approved webhook receiver and a policy-approved image server. Create an app developer, organization owner, repository admin who is not an owner, and a user with write on one repository and read on another.

```sh
make help
make build
./gitea web
```

Complete browser setup with SQLite. Enable packages and LFS in the disposable instance. Register a receiver that can verify the signature and record requests. Create two repositories in one organization and a third in a separate account. Use the [contract](contracts/apps.md) to obtain test credentials.

| Scenario | Steps | Expected |
| --- | --- | --- |
| Registration and management | Register ReleaseDesk, generate two keys, try a third, then delete one. Repeat registration with duplicate slug and exercise the configured quota | Owner routes work, bot cannot sign in, limits leave no extra bot, key download occurs once, deleted key can no longer assert identity |
| Install and scope | Install on one repository. Mint a release-only token and try writing a release inside and outside coverage. Mint a contents token for clone/push and repeat on a public uncovered repository, through LFS batch and locks, and against linked and unlinked packages with appropriate package tokens | Bot attribution and only the approved writes. Out-of-scope app credentials fail even on public resources. Unlinked account packages require all-repository coverage |
| Scope change and shutdown | Narrow selection, rename or transfer a repository, create one after all-repository issuance, then suspend with ordinary deliveries queued. Try old credentials and replay. Restore and mint new credentials. Repeat for uninstall and site suspension | Stable rename, immediate removal/transfer and shutdown, no expansion of issued tokens, old tokens stay invalid after restoration. Enabled lifecycle notifications still deliver |
| Delegation and reviews | Authorize with the mixed-access user, write to both repositories, revoke consent, and test refresh. Request a new permission and event, inspect notices and approve with the owner. As repository admin request an app | Current user and installation access intersect, supported writes display the user and app, revocation blocks requests, additions wait for approval, account owners receive app requests |
| Required checks | Publish a check run with a scoped app token. Require it and add the bot to push, merge and bypass lists. Repeat after repository removal | Authorized check satisfies the configured rule, and allowlists confer no out-of-scope access |
| Deliveries | Subscribe to push across two installations and push inside and outside approved coverage. Fail one send, redeliver before and after approval removal, verify signatures on the receiver | Correct account and installation IDs, visible delivery history, retries respect current eligibility, lifecycle deliveries honor webhook enabled state |
| Manifest | Submit a manifest with a permitted logo, confirm once, then race two redemptions. Test expiration, cancel, failed image and a redirect to a policy-denied host | One app and credential disclosure, locally served 256×256 logo, safe field diagnostics, no app on cancel |
| Administration and compatibility | Inspect audit and counts after state transitions and token issuance, disable Apps, and run an existing OAuth app | Audit excludes secrets, counts reflect actions, disabled feature blocks app access/issuance/delivery, existing OAuth works |

Run the affected suites and interface checks after implementation.

```sh
make fmt
make test-backend
make test-integration
make test-migration
make test-e2e
make generate-swagger
make swagger-validate
make lint-go lint-js lint-css lint-templates
```

Use deterministic barriers for queue and concurrency checks. Exercise the migration and conditional writes across supported database CI jobs. For design partners, time the first selected-repository setup and verify their identification of excluded access. Record a pre-rollout machine-user baseline and owner-confirmed replacements to evaluate the June 2027 target.
