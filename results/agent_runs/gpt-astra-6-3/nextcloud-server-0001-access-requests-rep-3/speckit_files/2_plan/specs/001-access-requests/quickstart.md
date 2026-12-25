<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validation guide

Run after implementation on an isolated Nextcloud 36 development checkout with repository PHP and JS dependencies, supported PHP extensions, SQLite and a disposable PostgreSQL test database. Use a separate installed live test instance with HTTPS, cron, captured outgoing mail and a phone browser. Autotest resets test data.

```sh
npm ci
npm run dev
bash build/autoloaderchecker.sh
npm test -- apps/files_sharing apps/settings core/src
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests
```

On the live development instance as the web server user, deploy the built assets and run

```sh
php occ upgrade
php occ app:enable files_sharing
php occ app:enable sharebymail
php occ app:enable federatedfilesharing
php occ app:enable admin_audit
php occ status
```

Provide Activity and Notifications apps, a trusted partner instance with VPN profile service, and test mailboxes. Create owner, Mia, Jonas and two colleagues. Give colleagues Share via direct and group/team grants, Jonas an individual View share. Create a folder, nested file and unrelated file. Copy internal links from Files. Use separate browser profiles. Compare responses with the [contract](contracts/access-requests.md) and persisted outcomes with the [model](data-model.md).

## Acceptance runs

1. Open as owner, Mia and signed-out visitor. Confirm normal owner navigation, protected card and login invitation. Test authorized details, missing thumbnails, trash and unsupported storage. Submit Edit with 1,000 characters, reject 1,001. Replace, inspect retired alerts, then withdraw signed out from confirmation. Verify zero grants.
2. Repeat on fresh requests for each channel. Preview email without mutation, approve View by phone signed out, lower Edit & share to Edit in Files and decline with a note from notifications. Inspect actual recipient operations, owner revocation, second decider receipt and outcome delivery. Remove a colleague's Share right before answering and again after a successful grant. Only the latter grant persists.
3. Upgrade Jonas from his own entry. Compare share IDs and masks before and after. Repeat with revocation, owner transfer, deletion and group-only access. Confirm no replacement grant. Use a test clock to cross expiry, run the expiry job and verify retained rights and notices.
4. Submit email and partner identities separately. Check invalid types, unavailable contact, VPN redirect allowlist, untrusted profile fallback and cached display. Verify password and expiry policy. In automated tests submit 21 public attempts from one IP within an hour, expect 429 on the last and acceptance after the oldest leaves the window.
5. Add group and domain rules. Check folder, child, unrelated item, subdomain, unverified and verified mailbox, higher level and federation. Confirm only eligible View grants occur once. Check same-tab and mail delivery. Remove membership, creator authority and rule in separate runs. Existing grants persist.
6. Toggle master, each provider and automation independently. Check old links, tracking and withdrawal. Test expiry values 0, 1, 90 and 91 and unchanged existing deadlines. Compare every lifecycle event in Activity and audit, including automatic creator and share ID.
7. Run concurrent integration cases with independent connections for two answers, replacement, withdrawal and expiry. Inject provider failure and interrupted delivery. Assert one terminal outcome, no success on failure, idempotent recovery and scoped status/decision rights. Cover every policy branch with PHPUnit and all form states, keyboard interaction and both sidebar variants with Vitest. Repeat affected Files, core login, settings and audit suites before release.

## Beta evidence

With consent off verify zero metric writes or exports. With consent on compare a known sequence against counts by type, median creation-to-approval/decline seconds, email decisions and automatic approvals each divided by all approvals plus declines. Report empty denominators as unavailable.

- SC-001 time each requester group from eligible link open to receipt. At least 90% per group finish unaided within 30 seconds.
- SC-002 divide final not-found results by internal link opens over the first 30 release days. Target below 2% against roughly 7% baseline.
- SC-003 at least nine of ten phone reviewers identify and answer correctly in one action without login. Record confirmation-page fallbacks separately and count extra taps honestly.
- SC-004 and SC-005 reconcile every trial against actual shares and audit. Require exactly one intended grant per approval, preserved upgrade IDs, zero grants for other outcomes and all eligible automatic cases completed without review.

Have the human contributor repeat live checks before submission. Record client and provider limitations with trial results.
