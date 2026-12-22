<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Validate file access requests after implementation

Use a disposable Nextcloud checkout with PHP and extensions, configured SQLite and PostgreSQL test environments, and Node/npm versions from package.json. Prepare an installed local instance, an SMTP capture inbox, and a second Nextcloud instance for federation. Create owner, direct viewer, group and team deciders with Share permission, a local requester, and an out-of-office fallback recipient without Share permission. Create owner-home files and folders plus representative excluded mounts.

From the checkout root, with the project’s PHP dependencies and test database configuration in place:

```sh
npm ci
npm run build
php occ upgrade
php occ app:enable files_sharing
php occ app:enable sharebymail
php occ app:enable federatedfilesharing
php occ app:enable admin_audit
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests
npm test -- apps/files_sharing
build/autoloaderchecker.sh
```

Configure Sharing modes, trusted proxies if used, partner approval and SMTP through the test instance. Use separate browser profiles for owner, requester and signed-out visitor. Refer to the [interface contract](contracts/access-requests.md) and [state model](data-model.md) for expected authorization.

| Scenario | Exercise and expected outcome |
|---|---|
| Internal link and privacy | Open existing numeric links as owner and unauthorized viewer, including unavailable, trashed and excluded items. Compare generic submission and receipt responses. Enable owner disclosure, test rich card and icon fallback, then revoke disclosure and check the thumbnail is unavailable. |
| Local request | Ask for Edit, then approve View from a notification. Verify one ordinary owner-managed share and the local outcome notification. Repeat and withdraw from the private status link. Test replacement and stale actions. |
| Upgrades | Request Edit from the direct View entry and approve in Sharing. Verify the same share ID and unchanged share count, unrelated rights and recipients. Repeat after the target share is revoked and confirm pending failure. |
| Recipients | Verify deduplicated grant holders get notifications and email, including group and team users. Put the owner out of office and verify the modifier receives information without decision controls. Remove a decider’s Share permission before they use an existing action. |
| Signed-out and federation | Submit via login for each external mode. Open email URLs with GET only and verify pending, then confirm on a phone without signing in. Verify standard mail and federated share types and status access. Exercise permitted private partner delivery, unapproved destinations and controlled transport failures. |
| Rules | Create a group and domain rule. Try matching and nonmatching identities and an unverified address. Prove mailbox ownership and verify same-tab opening plus email. Remove the rule as another decider and revoke the creator’s authority in a second run. |
| Limits and expiry | Disable each mode and verify pending status and withdrawal still work. Confirm the 21st public submission in one rolling hour receives 429. Set one-day expiry, use a test clock or backdated fixture and run `php -f cron.php` as the app user. Confirm expiry, notifications and closed actions. |
| Concurrency and recovery | Parallelize verified submissions and competing resolutions using independent DB connections. Inject failures around grant persistence, federation acceptance and notification delivery. Verify one pending slot, one terminal transition, and at most one grant. Confirm recovery after a worker interruption. |
| Activity, audit and metrics | Enable Activity and audit. Exercise every lifecycle and rule event and compare attribution and share ID. Enable opt-in reporting and inspect the payload for the five aggregates and absence of private data. |
| Release targets | Time first request and phone email decisions with representative users for SC-001 and SC-003. Track internal-link not-found rate for opted-in instances over the first full month after GA for SC-004. |

The contributor should repeat runtime scenarios on a live Nextcloud instance before submission.
