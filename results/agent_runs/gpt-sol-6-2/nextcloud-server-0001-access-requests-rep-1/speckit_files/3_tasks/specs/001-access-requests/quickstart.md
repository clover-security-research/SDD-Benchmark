<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Live Validation Guide

Run after implementing the plan. Use a disposable Nextcloud 36 instance with SQLite or PostgreSQL, cron, Activity, Notifications, audit logging, a test SMTP capture mailbox, and a second trusted Nextcloud instance for federation. Configure a second database run for concurrency validation. Set up owner Alice, requester Bob, another Share-authorized user, a group and a team. Enable email and federation sharing where required. Use a file and folder Alice owns, a read-only direct share, an inherited team share and an excluded mount.

```bash
php occ status
php occ background:cron
php occ app:enable files_sharing sharebymail federatedfilesharing admin_audit
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests
npm test -- apps/files_sharing
bash build/autoloaderchecker.sh
```

Run jobs with `php -f cron.php` as the instance's web-server user, using the test clock or a seeded deadline for expiry validation.

1. Copy Alice's numeric Files link. Open it as Alice, Bob and a signed-out visitor. Compare a private real ID, unknown ID and excluded mount. Alice retains normal file behavior. Bob and the public visitor get equivalent neutral entry, and the login CTA works when enabled. Check source, previews, verification mail and receipts for item disclosure. Submit 21 valid form attempts from one test IP within an hour and verify the last receives 429.
2. Submit Edit as Bob. Verify the eligible deciders receive notifications and mail. Open the View approval email on a phone or narrow viewport in a signed-out browser. Verify GET preserves Pending, then confirm View. Check Alice's Sharing tab for one revocable read-only grant and check attribution, requester notice and notification dismissal.
3. Request Edit from Bob's direct read-only share. Verify the same share ID gains the Edit mask while retaining unrelated permissions. Repeat on inherited team access and verify only Bob receives an additional grant. Revoke a decider's Share permission before confirmation and check that their action fails.
4. On the public form, verify an email and a federated identity separately. Confirm no decider notification ahead of verification. Approve the federated request and inspect the ordinary share on the second instance. Withdraw the email request through its private status page and verify an old decider action cannot change it. Check a wrong identity and an unsupported peer leave the draft unsubmitted.
5. Add an exact-domain rule on Alice's folder and submit verified View for a descendant. Check same-tab access, the share link by email and Activity credit to the rule creator. Repeat with matching Edit, a subdomain and a removed rule. Each goes to human review when otherwise eligible. Exercise mandatory password and share expiry policy.
6. Submit two requests concurrently for the same identity and item. Verify only the replacement is actionable. Race independent approval, withdrawal and expiry and verify one outcome and at most one grant. Simulate provider failure and confirm Pending remains. Restart a delivery worker after a send with a lost acknowledgement and verify federation replay produces one received share.
7. Check the settings defaults and provider switch dependencies, audit payloads, status disclosure and expiry cleanup. Verify opted-out telemetry collects no request metrics, then opt in and inspect aggregate counters and duration buckets. Measure the usability targets in moderated sessions and compare the first full month of opted-in not-found rates with the spec baseline.

See the [interface contract](contracts/access-requests.md) for inputs and [data model](data-model.md) for lifecycle invariants.
