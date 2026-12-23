# Quickstart: Legal Hold and eDiscovery Validation

This guide describes end-to-end validation on a disposable Nextcloud 36 test instance. It does not replace the unit and integration tests required for implementation.

## Prerequisites

- A disposable Nextcloud 36 instance with cron/background jobs enabled and mail configured for notice checks.
- The `legalhold` app installed and enabled.
- Accounts for an instance administrator, case owner, case member, unrelated user, and custodian. Include a disabled test account for the disabled-custodian scenario.
- Files, Calendar, and Contacts test data for the custodian; a test WebDAV, S3-compatible, and Relativity destination as applicable.
- For destination tests, use controlled endpoints and credentials. Configure the instance's destination policy to allow only the test endpoints.

## Install and inspect

From the Nextcloud server root:

```sh
php occ app:enable legalhold
php occ background:cron
php occ app:list
```

Verify `legalhold` is enabled and the scheduled job mode is active. Open the Legal Hold app with the owner account and create a case. The owner should see the case; the unrelated account should not find or open it.

## Preserve a custodian's files

1. Create a file for the custodian and record its contents and checksum.
2. Add the custodian to the case. Verify the hold is active before testing file operations.
3. Overwrite the file, delete another held file, and allow a held file to enter its normal trash/version expiry window in the disposable instance.
4. Verify the custodian's overwrite and delete succeed normally. Verify an authorized case member can retrieve prior content and that its SHA-256 matches the recorded value.
5. Put the same custodian on a second case. Remove or close the first case hold and verify preservation continues. Release the second hold and run scheduled cleanup; verify preserved copies become eligible for deletion and ordinary expiry resumes on its next run.
6. Repeat with a disabled account and verify its preserved home data remains searchable/reviewable where the source supports it.

## Check notices and permissions

1. Add one custodian using a notified hold and another using a silent hold.
2. Verify in-app and email notice content and acknowledgement action for the notified hold. Verify acknowledgement state is visible to the case team.
3. In a test configuration with short reminder intervals, verify unacknowledged and acknowledged reminder scheduling. Restore the configured default values after the check.
4. Verify silent holds produce no custodian-facing notice, reminder, or UI indication.
5. Verify a member can manage holds, search, review, export, and destinations, but cannot modify membership, transfer ownership, close, or delete. Verify the owner and administrator permissions separately.

## Search and review

1. Run a background search across all three sources and across a selected custodian subset.
2. Verify result items have stable source/custodian/item references and capture-time properties.
3. Make a source unavailable or use a fixture that exceeds a source result cap; verify the affected custodian is marked incomplete with a reason while successful results remain available.
4. Open current items and inspect file versions/sharing, calendar/contact details, and case-specific tags. Delete a held file after search and verify its result still opens the preserved content.
5. Apply a review tag and verify the same item in a different case does not inherit that tag.

## Export and delivery

1. Export a tagged result set and a separate list of item references, including a request near the 50,000-reference limit.
2. Verify asynchronous status transitions and inspect the completed ZIP. Check native contents, every load-file SHA-256, required metadata fields, and the case-log CSV.
3. Submit malformed, duplicate, unknown, and inaccessible references. Verify invalid outcomes do not disclose inaccessible item details.
4. Test a valid destination and one controlled failure. Verify the response summary is at most 4 KB, retries use backoff, and attempts stop within 24 hours.
5. Verify a policy-approved private-network endpoint can be tested and used without following a redirect outside the configured policy.
6. Set a short export retention value in the disposable instance, expire an export, and verify package bytes are removed while the case log remains available.

## Case closure and audit

1. Close a case with active custodians. Verify it becomes read-only immediately and releases only its own holds.
2. Verify the case log records actor, action, time, and affected subject for the required case actions and remains accessible after closure.
3. Export the case and verify its log CSV. Attempt deletion of a case with activity and verify refusal; verify an empty case can be deleted by its owner or an administrator.
4. Inspect the administrative audit records for opening, closing, deletion/transfer where applicable, hold changes, export creation, and delivery.

## Automated checks

Run app tests during implementation using the repository's test runner, for example:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/legalhold/tests
```

Also run the applicable PHP and UI checks used by neighboring bundled apps. Every runtime behavior change must be exercised on the live test instance above before submission.
