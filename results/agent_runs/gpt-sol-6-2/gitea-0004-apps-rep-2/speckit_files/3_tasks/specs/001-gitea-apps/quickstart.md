# Gitea Apps validation guide

Run this guide after implementation on a disposable instance. Install the prerequisites in [build-setup](../../docs/build-setup.md), including Git LFS and the Playwright browser dependencies for UI checks.

```sh
make build
./gitea web --work-path "$(mktemp -d)"
```

Open the local URL printed by Gitea and complete setup with SQLite. Create an app owner, a second installation owner and a regular repository administrator. Create two repositories on the first installation account and one on the second. Use a test webhook receiver reachable under the instance's outbound policy. Use the [interface contracts](contracts/interfaces.md) for route paths and credential types.

| Scenario | Procedure | Expected result |
| --- | --- | --- |
| Register and publish | Register ReleaseDesk, generate a key, install on one selected repository, exchange an app proof for a token and publish a release through REST. | Release uses the bot identity. The unselected repository is out of scope. The bot cannot sign in and does not consume a seat. |
| Narrow access | Issue a read-only token limited to one repository. Try REST reads/writes, Git clone/push, LFS download/upload and supported registry pull/push against selected and unselected repositories. | Only covered reads succeed. Test an otherwise eligible repository-bound package. Accessible repository listing matches the effective set. |
| Request and approve | As a repository admin request an app. As owner, approve it. Add an event and a permission as app owner and approve the revision as installation owner. | Owners receive the notifications. New grant lines show “Updated” and take effect only upon approval. Reduce a grant and confirm new tokens and deliveries immediately honor the reduction. |
| Cut off access | Install on both accounts and pause the delivery worker with an ordinary event pending. Suspend one installation and resume the worker. Restore it, issue a fresh token, remove a selected repository and uninstall. Repeat with site suspension. | The first new access attempt fails after each cutoff. A queued ordinary event does not start after suspension. Other installations survive account-local suspension. Restoring requires a fresh token. Lifecycle events still report eligible transitions. |
| Verify delivery and branch protection | Trigger pushes in two installations, verify the signature using the secret and raw body, and retry an eligible delivery from owner settings. Add a covering bot to branch allowlists and require an app check. | Deliveries distinguish installations and history records the retry. Removing coverage prevents retry. A valid app check is recognized. An allowlisted bot with insufficient permissions is denied. |
| Manifest and logo | Preview from a test site, inspect the local logo and confirm. Exchange the code twice and repeat with an expired code. Preview an invalid logo URL. | One confirmation and one successful handoff. Other exchanges fail. The invalid logo has a field diagnostic and no response body is shown. |
| Delegate and revoke | Consent as an engineer with read on one covered repository and write on another. Try releases on both, then revoke consent and try access and refresh again. | The write succeeds only where both grants allow it and credits the engineer with the app badge. Both credential paths fail after revocation. |
| Compatibility | Disable Apps, restart and repeat the existing OAuth2 authorization flow. Upgrade a database from the previous release and repeat setup. | Apps access is disabled and existing OAuth2 behavior survives. Existing records load after migration. |

Run regression suites from the repository root after implementation.

```sh
make test-backend
make test-integration
make test-migration
make test-e2e
make generate-swagger
make swagger-validate
```

Use deterministic queue and clock controls in regression tests for expiry and cutoff scenarios. Verify audit records and metrics during the lifecycle scenarios, including the absence of credential values. For design-partner sessions record first-attempt completion, elapsed time and correct access identification for installation, plus first-attempt completion and elapsed time for manifest registration.
