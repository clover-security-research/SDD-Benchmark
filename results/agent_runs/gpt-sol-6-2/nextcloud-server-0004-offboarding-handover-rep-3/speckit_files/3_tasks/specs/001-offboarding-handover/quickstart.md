<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Offboarding validation quickstart

Run after implementation on a disposable Nextcloud 36 development instance with cron, an SMTP capture service, test WebDAV and sync clients, and an approved HTTPS callback fixture. Run OCC and cron as the instance's web-server user from the checkout. Use throwaway accounts and credentials because cutoff intentionally disables accounts and permanently deletes marked data.

```sh
php occ status
php occ app:list
php occ background:cron
php occ offboarding:plans:list --output=json
php occ offboarding:connectors:list --output=json
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
bash build/autoloaderchecker.sh
```

Configure system cron to run `php -f cron.php` every minute for timing validation. Run the relevant Files, DAV and sharing suites for cross-app changes. Use the Playwright setup under `tests/playwright` for browser coverage. Confirm a fresh install has Offboarding enabled. On an upgraded test instance, verify prior plans and manual ownership-transfer behavior where applicable.

## Prepare and inspect

1. In Accounts create throwaway users for a manager, delegated user admin, Offboarding delegate, leaver, two successors, colleague and outside sharer. Assign overlapping groups, one group-admin role and a leaver instance-admin membership in a dedicated instance-admin-managed case. Enable SMTP capture. Create alternate user sessions, app passwords and a registered wipe device.
2. As the leaver, create a work folder, a nested personal subtree, versions of work and personal files, and deleted copies. Record eligible user, group, mail, public and federated URLs plus same-group and outside-group incoming grants. Use separate test instances/accounts for federation.
3. As manager, save a future plan, edit it, and change successor. Verify one plan ID, current plan visibility and expected email and in-app notifications. Verify out-of-scope managers are denied and toggling team-lead access takes effect. Measure first-attempt scheduling and preview discovery with representative users.
4. As successor, inspect the preview on web, desktop, mobile and WebDAV. Add a derived colleague grant and verify read-only behavior. As leaver, add a note and mark nested folders personal, including overlapping marks. Verify listings, direct URLs, version/trash downloads, embedded pickers and derived grants immediately suppress private content. Inspect the ZIP and confirm paths are unique. Rename a marked folder and verify privacy persists. Unmark the child while the parent remains marked, then unmark the parent and confirm eligible content reappears. Reapply the marks for cutoff.
5. In independent plans, verify cancellation and old-successor revocation. Exercise the three-day reminder with a controllable clock in automated tests and one qualifying live plan. Test concurrent edits and cutoff in integration tests and verify the accepted mutation order.

## Execute and retry

1. Save today/past and future plans in separate cases. For future plans compare persisted cutoff with audit start time over a representative batch. Confirm today/past starts dispatch immediately, while 95% of future plans start within five minutes under normal load. Disable a successor before cutoff and confirm preflight failure with no cutoff effects. Correct the successor as an authorized admin and retry.
2. Verify old login, browser session and app-password access is lost, wipe is requested and its handshake is retained. Confirm all personal copies are gone from live and historical storage and no private names appear in report or audit. Check the dated destination, including a collision case, and every eligible recorded link. Confirm incoming re-share actions require the original sharer's authority. Check successor groups and role assignments, original leaver memberships, skipped admin membership and indefinite replacement/reply starting at cutoff.
3. In cutoff integration tests inject a failure before and after each step effect, including a crash before checkpoint and simultaneous retry. For a live retry, create a controlled failure in a test storage backend, restore it, and run `php occ offboarding:plans:retry PLAN_ID`. Verify one destination, grants, memberships and report, deterministic progress and an audit entry for the retry. Reconcile report totals and PDF with fixture counts. Verify completed empty plans still record all step outcomes.
4. Enable survey reporting on a test instance and verify monthly aggregates from fixture plans. Repeat opted out and confirm the feature emits no telemetry.

## Exercise HR

1. Configure a Setup connector and submit a mapping sample in admin settings. Verify no production receipt, callback or plan is created. Approve the HTTPS test fixture as the default callback. Copy the one-time key into a temporary test environment variable.
2. Use the connector path displayed in settings. Save a JSON request with canonical mapping and substitute test emails and a future date. Run the following against the test instance from a shell with `curl` and PHP. Keep the exact bytes of the request file for replay.

```sh
cat > event.json <<'JSON'
{"eventId":"create-1","action":"create","employeeEmail":"leaver@example.test","successorEmail":"successor@example.test","lastWorkingDay":"2030-01-15"}
JSON
export HR_ORIGIN='https://nextcloud.example.test'
export HR_PATH='/apps/offboarding/hr/v1/connectors/CONNECTOR_ID/events'
export HR_METHOD='POST'
export HR_BODY='./event.json'
export HR_TS="$(date +%s)"
HR_SIG="$(php -r '$body = file_get_contents(getenv("HR_BODY")); echo hash_hmac("sha256", implode("\n", [getenv("HR_TS"), getenv("HR_METHOD"), getenv("HR_PATH"), hash("sha256", $body)]), getenv("HR_SECRET"));')"
curl -sS -i -X "$HR_METHOD" "$HR_ORIGIN$HR_PATH" \
  -H 'Content-Type: application/json' \
  -H "X-Offboarding-Timestamp: $HR_TS" \
  -H "X-Offboarding-Signature: $HR_SIG" --data-binary "@$HR_BODY"
```

3. Confirm first delivery activates the connector and a duplicate returns the same identity without another mutation. For polling use `GET`, append the event ID to the path, set `HR_BODY=/dev/null`, recompute timestamp and signature and omit `--data-binary`. Test update/cancel, missing and ambiguous email, preferred-email override, stale/future timestamp, altered request, pause, rotation and deletion. Confirm deduplication after rolling the admin log through 500 records.
4. Trigger callback fixture failures, then success. Verify retry cadence with a controlled clock in tests and validate successful live dispatch. Use an unapproved test fixture to confirm no request is made. Verify an approved fixture's redirect to an unapproved destination is rejected before following and polling exposes sanitized diagnostics. See the [HR contract](contracts/hr.md) for delivery rules.
