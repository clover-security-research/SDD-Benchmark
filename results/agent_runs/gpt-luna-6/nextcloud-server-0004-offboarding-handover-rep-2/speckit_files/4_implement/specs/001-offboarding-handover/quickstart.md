# Quickstart: Offboarding and Handover Validation

This guide validates the implemented feature after `apps/offboarding` and its Files/DAV integrations are available. It covers the required behavior on a live Nextcloud instance; automated tests complement these acceptance scenarios.

## Implementation readiness

The acceptance scenarios below describe the target behavior after the Files, Trashbin, Versions, share-transfer, and DAV adapters are available. The current app deliberately checks those integrations before cutoff; because they are not wired yet, a due plan records an `integration_unavailable` failure before disabling the leaver account. Do not use a production account for cutoff acceptance until those adapters and the PDF dependency are reviewed and installed. The live-instance scenarios have not been run in this worktree.

## Prerequisites

- A disposable Nextcloud Server instance from this checkout with Files, Files Trashbin, Files Versions, DAV, and Offboarding enabled.
- Working database, mail, in-app notifications, and Nextcloud background jobs.
- Four enabled test accounts: administrator, team lead, leaver, and successor. A second enabled successor is useful for edits/retries.
- Test files in the leaver's Files home, including one deleted file and one versioned file. Keep copies of any data used for destructive cutoff tests.
- An HR connector endpoint and a callback test receiver using HTTPS, or a local HTTPS test receiver trusted by the instance.

## Enable and prepare

1. Install and enable the app: `php occ app:enable offboarding`.
2. Set the instance background job mode to cron in **Administration settings → Basic settings** and run the regular `cron.php` runner during the scenario. The cutoff, reminder, and callback retry jobs are driven by this runner.
3. Configure the Offboarding admin group and default cutoff time. Confirm the instance timezone is the one used by the scenario.
4. Give the team lead delegated access to a test group containing the leaver. Confirm the lead cannot manage a user outside that scope.
5. Record the leaver's existing session and app-password state. Register a test device token that supports remote wipe if the instance has a compatible test client.

## Validate plan, preview, and privacy

1. As the scoped team lead, create a plan for the leaver with an enabled successor and a future cutoff. Confirm the plan is saved once, the status is `scheduled`, and in-app/email notices reach leaver and successor.
2. Open Files as the successor. Confirm the live preview contains current files, deleted items, and an older version. Attempt write/delete through the web UI and WebDAV; both must be denied. Share one preview item with a handover colleague.
3. As the leaver, mark a nested folder personal and add a note to another folder. Confirm the marked subtree disappears from the successor preview and the matching note appears there.
4. As the leaver, download the personal-folder archive and verify the nested subtree occurs once. As administrator and team lead, inspect plan details and verify only personal-folder count and combined size are present; no name/path/content is returned by API or UI.
5. Change successor and cutoff before execution, then cancel a separate plan. Verify notices/audit history and that cancellation leaves the account, files, and shares unchanged.
6. Try a disabled successor, the leaver as their own successor, and a manager outside the leaver's scope; each invalid request must be rejected. Submit a second authorized request for the same leaver and confirm it updates the existing open plan without creating another one.

## Validate cutoff and retry

1. Create a test plan whose cutoff is due, or use the test-only clock/job mechanism provided by the implementation. Run the background job runner.
2. Verify the ordered steps: access disable and credential/session revocation; personal-folder permanent deletion including trash and versions; file/share transfer; incoming-share handling; eligible groups/admin roles; DAV out-of-office; report.
3. Confirm the successor's dated handover folder has non-personal files, and a previously shared preview item remains shared after transfer. Verify a public link and recipient access for supported share types.
4. Verify group membership/admin changes, retained leaver membership while disabled, remote-wipe request, replacement named in out-of-office, and a PDF/in-app/email report for creator and successor.
5. In a disposable run, force a transfer or role step to fail. Confirm later steps do not run, the plan becomes `failed`, administrator sees the failed step, and retry resumes there without repeating completed steps.
6. Disable the successor before cutoff in a separate run. Confirm cutoff stops before data transfer. As an authorized manager, assign an enabled successor from the remediation control, verify the reassignment appears in audit history, then retry.

## Validate HR connector behavior

1. Create a setup connector and save its generated secret in the test harness. Submit a canonical unsigned setup event and verify it is recorded and mapped without duplicate plan creation.
2. Sign a request using the documented HMAC-SHA256 input and timestamp headers in [HR Connector API Contract](contracts/hr-api.md). Verify the connector becomes live and the event creates/updates the uniquely matched plan.
3. Replay the exact event ID and payload. Verify the existing result is returned and there is no duplicate plan or change. Reuse the ID with changed content; verify `review_required` and no mutation.
4. Submit an event with an invalid signature and one with a timestamp more than five minutes old. Both must be rejected and recorded according to the API contract.
5. Submit events for missing and ambiguous primary-email matches. Verify they appear as unmatched and do not create plans.
6. Configure an event-specific callback URL, then a connector default. Cause the receiver to return 503 and then 2xx. Run the scheduled retry jobs; verify attempt timestamps/status, the specified retry schedule, the 2 KiB response excerpt cap, and pollable current status.
7. Rotate the secret and confirm the connector stays live; pause/resume/delete it and verify signature-authenticated access and connector audit entries. Open connector history and inspect lifecycle changes alongside delivery and callback outcomes.

## Automated checks

After PHP and Composer are available, run the feature's PHPUnit suite:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
```

Run the repository OpenAPI validation after updating `apps/offboarding/openapi.json`:

```sh
./build/openapi-checker.sh
```

Run the relevant Files and DAV tests for any added integration seam, then repeat the live-instance scenarios above. Build the frontend with `npm run build`. The automated tests do not replace the live validation required for runtime changes.
