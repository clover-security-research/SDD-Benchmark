<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Validation quickstart

Run after implementing the feature on a disposable full Nextcloud 36 distribution with the bundled sharing/history providers, Activity, Notifications, admin audit, a mail sink, system cron every minute, and a controlled HTTPS callback receiver. Use web, DAV, a registered sync client and representative desktop and mobile clients. Use the planned commands and routes in the [interface contract](contracts/interfaces.md).

## Setup

From the installed server root, as its service account, create test users through Accounts or OCC. Use separate accounts for instance admin, Offboarding admin, delegated user admin, team lead, leaver, successor, teammate, unrelated sharer and preview recipient.

```sh
php occ status
php occ app:list
php occ background:cron
php occ group:add handover-team
php occ group:adduser handover-team leaver
php occ group:adduser handover-team teammate
php occ offboarding:plan:list
php occ offboarding:connector:list
```

Configure the team lead's existing authority to disable the leaver. Delegate Offboarding settings to the Offboarding admin. Assign the leaver an ordinary group-admin role and seed an already-held successor membership. Use a separate instance-admin leaver fixture for restrictions and skipped admin membership. Set unique primary emails. Sign in as the leaver in separate browser sessions, enable remembered login, and register a device and an app password. Create a work directory, nested personal folders, versions and trash, and user, group, public, mail and federated outbound shares. Receive incoming shares from the teammate and unrelated sharer.

## Schedule and privacy

1. As the lead, create a future departure with a message. Verify one plan, leaver notification and email, successor notification, and a reminder for the current schedule. Revise and reassign. Verify the same plan ID, a new successor notification and revoked old preview and derivative shares. Cancel and verify revocation. Repeat with team-lead access disabled, an out-of-scope leaver and an instance-admin leaver under a delegated operator. Check failure responses and unchanged plan records.
2. Create a new future plan. In web, desktop and mobile, locate the root preview. In DAV, use the successor's registered app password and query the actual displayed mount path under the successor's namespace.

   ```sh
   curl --user successor -X PROPFIND -H 'Depth: 1' \
     "$NEXTCLOUD_URL/remote.php/dav/files/successor/"
   ```

   Read eligible files, existing versions and trash, and confirm the successor sees an eligible folder note. Attempt a DAV write and deletion against a fixture under the preview and verify the leaver's data is intact. Share eligible files and a parent directory. Mark a nested folder Personal, then mark its ancestor and rename or move the ancestor. Confirm revoked direct reads, history access, parent share traversal, ZIP visibility through preview shares and only aggregate personal totals in plan views. Use a clean client cache when checking server revocation.
3. As the leaver, download the personal ZIP and inspect it using `unzip -l personal.zip`. Each covered file appears once. Test a schedule inside the three-day window and an edit racing the cutoff claim. Verify one current reminder and that only the transaction winning the claim/edit race takes effect.

## Cutoff, failures and recovery

1. Run future-due and today-due fixtures, also setting today's configured time later than the test time. Let cron run or invoke `php -f cron.php` as the service account. Record effective due time and first claim time. Measure the five-minute target over representative fixtures. Confirm the preview and personal ZIP close at claim.
2. Make the successor unavailable before claim. Verify no leaver disable, failed first stage and denied ordinary edits. Restore eligibility and run `php occ offboarding:plan:retry <plan-id>`. Repeat with a staged fixture failure after a file move, a share update, and message acceptance using test adapter fault injection. Exercise concurrent workers and resume the same plan. Verify the same folder, share tokens and downstream effect identities with no duplicate transfers or deliveries.
3. Verify browser and remembered sessions, ordinary app credentials and device access fail. Let a registered device reconnect and check wipe progress. Compare pre-cutoff inventories with successor files and personal purge results. Check trash and versions for removed personal artifacts. Verify original outbound URLs and recipient access, the teammate incoming share and the unrelated sharer's one-click re-share. Confirm permission is checked again if the original sharer loses sharing rights. Verify expected roles, retained leaver memberships and no new instance-admin authority.
4. Inspect indefinite absence, Activity, admin audit, creator and successor email/in-app reports and the PDF. Reconcile counts, byte totals and retry history with the fixture. Check all report channels for aggregate-only personal data.

## HR delivery

Create a connector in Offboarding settings and enroll the controlled receiver. Preview an unsigned sample in settings. Confirm there is no plan, callback or activation. Export the issued secret as `HR_SECRET` for the disposable test and substitute your connector ID and fixture values. Use the literal request path including any installation prefix, and a future date in the instance time zone.

```sh
export HR_PATH='/index.php/apps/offboarding/api/v1/hr/fixture-connector/events'
export HR_BODY='{"eventId":"create-1","action":"create","employeeEmail":"hr-leaver@example.test","successorEmail":"successor@example.test","lastWorkingDay":"YYYY-MM-DD"}'
sign_hr_request() {
  HR_TIMESTAMP="$(date +%s)"
  export HR_TIMESTAMP
  HR_SIGNATURE="$(python3 -c 'import os, sys, hmac; m, p, b = sys.argv[1:]; print(hmac.digest(os.environ["HR_SECRET"].encode(), "\n".join((m, p, os.environ["HR_TIMESTAMP"], b)).encode(), "sha256").hex())' "$1" "$2" "$3")"
}
sign_hr_request POST "$HR_PATH" "$HR_BODY"
curl -sS -H 'Content-Type: application/json' \
  -H "X-Offboarding-Timestamp: $HR_TIMESTAMP" \
  -H "X-Offboarding-Signature: $HR_SIGNATURE" \
  --data-binary "$HR_BODY" "$NEXTCLOUD_URL$HR_PATH"
sign_hr_request GET "$HR_PATH/create-1" ''
curl -sS -H "X-Offboarding-Timestamp: $HR_TIMESTAMP" \
  -H "X-Offboarding-Signature: $HR_SIGNATURE" \
  "$NEXTCLOUD_URL$HR_PATH/create-1"
```

Replay the signed create with a fresh signature, submit fresh update and cancellation IDs, and verify one effect per ID. Repeat with simultaneous duplicates, missing and ambiguous email matches, an admin leaver, a foreign plan collision, a stale timestamp and a different connector's polling request. Verify Setup activation on first accepted signed event, no plan changes on unmatched or unapplied outcomes, owner-scoped polling and rejection after pause or deletion. Rotate a Live secret and check the new signature works and the old one is rejected.

Return a non-2xx from the controlled receiver, then restore success. Check attempt spacing and the 24-hour deadline under an injected clock in automated coverage. On the live instance verify a retry uses the same delivery identity, diagnostics exclude secrets, and polling exposes status and attempt metadata. Verify an approved redirect works and an unapproved redirect receives no request. Submit 501 distinct events and confirm the log cap and duplicate acknowledgement for the evicted event.

## Automated verification and beta measures

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
npm run test:coverage
npx playwright test --project=admin-settings
bash build/autoloaderchecker.sh
```

Run the affected Files, DAV, sharing, trash, versions, auth and provisioning suites alongside app tests. Include DST gaps and overlaps, stable historical lineage, retries at side-effect boundaries and both fresh install and 35-to-36 upgrade. Verify opted-in aggregation with synthetic plans and preview opens and inspect that opt-out emits no feature metrics. Observe first-time scheduling and revision with design-partner leads and compare completion time and completion rate to SC-001. Record results for SC-002–005 from the live fixtures.

## Implementation verification

The production Vite build, frontend lint, 1,606 Vitest tests on Node 24, and the autoloader checker passed. On each of SQLite and PostgreSQL, 380 PHP tests passed across Offboarding, Files ownership transfer, DAV, Versions, Trash, Shares and Provisioning.

A disposable Nextcloud 36 instance accepted plan creation over OCS. The three Offboarding Playwright cases passed. They exercised Accounts scheduling and cancellation, the Files preparation action, and connector secret rotation. A successor read a fixture through WebDAV before the leaver marked the containing folder Personal. The same request then returned 404, and the leaver’s ZIP contained one copy of the fixture.

| Measure | Evidence from this checkout |
| --- | --- |
| SC-001 | Accounts scheduling exercised with a test account. Design-partner completion time and rate still require measurement. |
| SC-002 | Automated tests trigger an immediately due plan, retain its slot when the successor is unavailable, and complete the original plan on retry. Minute-level cron latency still requires measurement. |
| SC-003 | Automated cutoff disabled the departing account, moved a fixture, and produced an aggregate PDF. Device wipe completion and provider-wide reconciliation still require a full deployment fixture. |
| SC-004 | Live WebDAV and ZIP checks covered folder exclusion. Integration coverage verified public-share traversal, historical trash and version deletion, and a purge retry. Mobile clients and embedded consumers still require end-to-end checks. |
| SC-005 | A test transport recorded message acceptance before simulating a lost acknowledgement. Replay kept the same identity and produced one receipt per message. The standard SMTP transport’s behavior after ambiguous acceptance remains unverified. |

The live fixture lacked Activity and Notifications. The Survey Client reporting integration, 35-to-36 upgrade, and controlled HTTPS callback delivery still require validation.
