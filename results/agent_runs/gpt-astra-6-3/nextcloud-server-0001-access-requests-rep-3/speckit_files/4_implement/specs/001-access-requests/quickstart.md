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

## Local validation on 2026-12-24

The development build passed with Node 24. Tests used PHP 8.4, isolated SQLite and PostgreSQL installations, and a separate SQLite development instance. The broader PHPUnit runs each reported 917 tests, one skip and two failures in CacheTest (testShareRenameOriginalFileInRecentResults and testWatcherRootChange). These failures also reproduced with the original mount-cache implementation. The autoloader checker generated the app classmaps and reported their working-tree differences.

1. Chromium at 375 pixels showed the login invitation and email form. Submission returned 201 and exposed receipt, replacement and withdrawal actions. The live controller returned replaced for the previous generation and accepted withdrawal.
2. Local review granted View for an Edit request. A second decision conflicted. A local SMTP sink captured requester and reviewer messages. Mail links use a confirmation page with explicit submission. Count both taps in phone trials.
3. The live upgrade returned 200 and the original share ID resolved to permission mask 3. PHPUnit exercised expiry and revoked or changed upgrades.
4. Public email submission used a test address. Raster and network configuration checks ran locally. A trusted VPN, remote acceptance and external mail delivery remain unverified. For a partner trial configure the system setting `access_request_avatar_origins` as a map from the HTTPS partner origin to each permitted HTTPS origin, including itself. Each entry needs an IPv4 `address` and matching `cidr`. Test redirects with a second explicitly configured origin.
5. The live group rule rejected a nonmember creator. After both users joined, the child received View automatically. PHPUnit exercised mailbox verification.
6. Turning off requests blocked submission with 403. Original settings were restored. Automated checks covered metrics and consent. Repeat Activity and audit reconciliation with the deployment apps installed.
7. Separate PHP processes raced approval against approval, decline and withdrawal. Each pair returned one 200 and one 409. Deadline and interrupted-write tests used automated fixtures. Repeat the replacement and expiry races on the deployment database.

These checks do not establish beta results. Before release run SC-001 and SC-003 with representative people and physical phones, recording the mail client and any fallback. Reconcile SC-004 and SC-005 after each trial and again at beta close. Collect SC-002 only with consent from release day through day 30 and calculate the final rate on day 31.
