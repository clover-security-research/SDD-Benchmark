<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Live validation quickstart

Run after implementation on a disposable, installed Nextcloud checkout with dependencies and frontend assets built. Use a trusted HTTPS origin, notification mail capture, a test HTTPS receiver that can alternate 2xx and 5xx, and separate admin, delegated admin, manager, recipient and unrelated user sessions. Repeat migration and shared-site concurrency scenarios on PostgreSQL with multiple workers. Use the instance's HTTP user for OCC commands.

```sh
php occ status
php occ app:enable admin_audit
php occ background:cron
NOCOVERAGE=0 ./autotest.sh sqlite lib
NOCOVERAGE=0 ./autotest.sh pgsql lib
bash build/autoloaderchecker.sh
```

Run bundled Settings, Files, Files Sharing and DAV tests for the changed paths with `autotest.sh`, along with the corresponding frontend specs. Drive reminder and retry boundaries with an injected clock in automated tests. On the live instance, let cron process due work with `php -f cron.php`.

1. **Account and sharing.** Delegate account administration, create an identity with a named eligible manager, then verify the notification and management views. Find the identity via sharing search, share a folder and grant group access to another folder. Test protected group assignment and unrelated-user denial. Exercise supported sharing consumers, including public or embedded contexts where they expose the affected picker. Check web login, password reset and interactive client authorization are denied.
2. **Credential lifecycle.** Issue a token with restricted scope and confirm the secret appears once. Use a file client for an allowed DAV operation and a denied operation outside scope. Confirm inventory and activity. Exercise both expiry reminder channels, one-action renewal, existing client rotation, expiry and revocation. Use the old secret again after rotation to confirm retirement.
3. **Pairing.** Print a one-slot grant and send two valid enrollment requests concurrently using the [enrollment contract](contracts/interfaces.md). Exactly one must succeed. Run five wrong submissions against another grant, confirm notification and replace it. Enroll 50 distinct devices from one site and deny the 51st. Record installer completion time and verify SC-001 against ten participants.
4. **Conversion and retirement.** Create a local technical user with files, shares, groups, an interactive session and existing app passwords. Run `php occ service-account:convert technical-user --manager=manager-user` and repeat conversion through Accounts with a second user. Compare identity and access before and after, verify unknown historical inventory values, and confirm the interactive session ends. Disable the account with an active token, grant and staged delivery, then verify denial even if an acknowledgment arrives. Delete using Accounts and confirm normal file handling and record cleanup. Delete the final manager on a separate account and verify admin notification and reassignment.
5. **Delivery.** Approve the fixture's exact HTTPS endpoint and send a sample, then verify a due replacement. Return 5xx first and 2xx on retry. Confirm the same replacement is sent and only the acknowledged replacement remains usable. Check full-window failure, notification, redacted history, and denial of unapproved destinations and redirects. Toggle delivery off during a pending attempt and verify cancellation.
6. **Scan to me.** Enroll a copier with the scan capability and enable an eligible group. Verify a recipient in the browser using the device handoff, upload six scans, inspect attribution and preview the latest five. Download a selected scan. Repeat using a private badge and a custom folder, check filename collisions and verify an unavailable folder fails. Confirm unverified and excluded users, unrelated file IDs, changed folder preferences and revoked credentials cannot read scans. Run the first-attempt walkthrough for ten participants for SC-005.
7. **Policy and reporting.** Check defaults on a fresh installation and an upgrade, then turn off the feature and verify credential, enrollment, scan and delivery denial. Confirm secrets and codes are absent from Activity, audit, attempt history and logs. Run `php occ service-account:statistics --format=json` and compare the counters with the test fixtures.

## Fixture preparation

Use separate Nextcloud installations and data directories for the SQLite and PostgreSQL runs. Use the same application revision and fixtures on both installations. Seed a local technical user with a folder, a direct share, a group membership, an interactive session and an app password before testing upgrade and conversion. Create a second fixture from a fresh installation to check policy defaults.

Configure the PostgreSQL installation behind a web server with at least two PHP workers. Verify both workers can serve requests before testing enrollment, then send competing requests from separate clients. Use a fresh pairing grant for each race. Reuse the same client IP for the 50-device batch and give each submission a distinct device label.

Run `npm test -- <spec-path>` for targeted Vue tests and `npm run build` for the production assets. Run core and bundled-app PHP tests through `autotest.sh` using the database selector and test path.

## Validation status

The host did not have a PHP executable. The autoloader checker exited before regenerating the classmaps, and PHPUnit and live acceptance evidence have not been collected.
