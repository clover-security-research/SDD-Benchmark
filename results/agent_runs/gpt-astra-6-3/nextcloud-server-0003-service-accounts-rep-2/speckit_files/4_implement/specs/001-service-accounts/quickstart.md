<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Validation after implementation

Use a disposable Nextcloud 36 checkout with installed PHP and JS dependencies, a separate test database, HTTPS, cron, mail capture, Activity, notifications, admin_audit, previews and an approved test hub able to delay or reject acknowledgements. Run automated tests separately from the live fixture. From repository root run as the appropriate checkout or web user.

```sh
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite lib/ServiceAccounts
NOCOVERAGE=0 ./autotest.sh pgsql lib/ServiceAccounts
npm test -- apps/settings apps/files
php occ status
php occ upgrade
php occ app:enable admin_audit
php occ user:add tomasz
php occ user:add backup
```

Run the ServiceAccounts suite on both databases. Include a fake clock, fake HTTP client and concurrent independent database connections. Run changed controller, authentication, Files and sharing suites too. Require regression tests for ordinary users and every changed permission branch. Follow [interfaces](contracts/interfaces.md) and [state rules](data-model.md) for payloads and expected transitions.

1. **Ownership, SC-01.** On fresh and upgraded fixtures verify enabled defaults, 90 days, valid limits 7 and 365 and unchanged policy after 6 or 366. Delegate only the section to Ines. Reject group-only creation, add Tomasz and verify notification. Compare delegate, manager and unrelated views. Share directly and through a group, remove membership and confirm only direct access remains. Check badges and privileged group denial. Remove effective owners and verify alerts and reassignment. Have ten managers repeat identification, membership change and revocation unaided. Require nine successes.
2. **Conversion, SC-02.** Before conversion create files, shares, group membership, browser session and two differently scoped app passwords as backup. Record DAV results. Try an ineligible manager and verify no changes. Then run:

   ```sh
   php occ user:convert-service backup --manager=tomasz
   curl --user backup https://cloud.example/remote.php/dav/files/backup/ -X PROPFIND -H 'Depth: 0'
   ```

   Substitute the fixture host and enter each app password at the prompt. Compare access and inventory deadlines. Verify browser session, sign-in, reset and client authorization fail. Issue a restricted credential, reload and confirm secret absence. Advance test clock to reminder and exact expiry. Renew expired, revoke another, then disable and repeat DAV immediately. Check feature suspension separately.
3. **Pairing, SC-03.** Print a two-place sheet, submit three simultaneous pair requests and expect two distinct successes. Revoke one independently. Repeat with 50 places and 50 workers. Test five cumulative wrong entries interleaved with successes on a larger code, replacement, seven-day boundary, unrelated same-network code and disable race. Verify exhaustion notifications. Time installers from entry to completion, requiring 95% under one minute.
4. **Delivery, SC-04.** Use a separate enabled account with 140 tokens valid for 90 days. Register the hub and send a synthetic sample. Advance the fixture clock 30 days and run php cron.php repeatedly as jobs become due. Return 503 for two hours then 204. Verify stable retry payloads, old access until acknowledgement, all replacements within a day and sanitized history. Repeat through 24 hours of failure and verify cancellation and alert. Cover unapproved hops, fourth redirect, timeout, changed destination, revocation during send, late acknowledgement, disabled delivery and immediate self-rotation.
5. **Scans, SC-05.** Configure two local people, one restricted group, private badges and six existing files. Deliver 100 mixed username and badge uploads including duplicate names. Compare hashes, recipient Activity, newest five thumbnails and selected print bytes. Move a file before preview. Test ambiguous badges, missing custom folder, quota failure, excluded users, read-only scope and disabled scanning. Expect no unauthorized bytes or file changes.
6. **Evidence, SC-06.** Keep a timestamped ledger through these scenarios. Compare every event, audience, mail and metric against [the plan](plan.md). Delete via admin and verify dependent state is gone. Have each audience repeat its story using only its guide. Record human live results before submission.

## Implementation validation, 2026-12-25

The implementation stores related account state in a revisioned JSON record with separate recipient and event tables. This keeps changes under one account revision and requires decoding records for reporting. Delivery uses explicitly configured HTTPS origins and pinned IPv4 addresses. Review these choices before deployment.

- SQLite and PostgreSQL installations and upgrade commands succeeded. The upgrade fixtures already contained the feature schema. An upgrade from a pre-feature database remains unverified.
- The combined PHP run passed 505 tests with one SQLite skip. A separate PostgreSQL run passed 13 tests with 127 assertions, including concurrent allocation, failure, replacement and disablement. Same-network isolation and recovery after owner loss also passed focused checks. Regenerating autoloaders against the updated maps produced no further changes. A subsequent focused run passed all three access tests, including policy suspension and recovery. The Settings and Files Vue run passed 915 tests and additional focused UI checks passed. The production build succeeded.
- Disposable live checks exercised account creation, conversion, existing credential use, rotation, suspension, revocation, pairing, reminders, metrics and deletion. Independent PostgreSQL processes accepted 50 distinct allocations and denied the extra request.
- A controlled clock and simulated hub exercised 140 replacements through two hours of failure and recovery. A separate local HTTPS redirect test verified response redaction. This does not establish production cron throughput or the full cancellation matrix.
- Loopback HTTP with HTTPS server configuration exercised 100 mixed badge and username uploads, duplicate names, newest-five ordering and print bytes. End-to-end TLS for scanning, all failure paths and recipient Activity reconciliation remain unverified.
- No human manager or installer trials were conducted. The timing and success thresholds, independent guide trials, external email delivery and complete event audience comparison remain outstanding. Unchecked tasks include partially exercised cases.
