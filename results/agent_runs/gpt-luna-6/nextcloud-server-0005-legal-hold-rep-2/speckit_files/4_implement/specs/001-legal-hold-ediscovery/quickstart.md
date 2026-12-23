# Quickstart: Legal Hold and eDiscovery Validation

This guide is for implementation validation after the `legal_hold` app and its lifecycle integrations are available. It covers the independent acceptance flows from [spec.md](spec.md). Use a disposable Nextcloud instance: the scenarios deliberately delete and expire test files.

## Prerequisites

- A development Nextcloud Server checkout with the `legal_hold` app built and enabled.
- A test instance administrator, an eDiscovery manager, a case member, an unrelated eDiscovery manager, and an unrelated user.
- One active custodian with files and one disabled account with a home folder and files. Enable guest accounts if guest case membership is being validated.
- `files`, `files_trashbin`, `files_versions`, and `dav` enabled. Configure the file full-text search provider only if testing content search.
- A second open case for overlapping-hold validation, and an approved test WebDAV/S3-compatible/Relativity endpoint for delivery checks.

## Run the app tests

From the repository root, run the app's PHP tests and the related existing lifecycle suites:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests/Listener/FileEventsListenerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin/tests/TrashbinTest.php
```

Run the feature's frontend tests with the repository's Vitest setup:

```sh
npm test -- apps/legal_hold/src
```

Use the instance's configured database instead of `sqlite` when reproducing production database behavior.

## Validate case access and administration

1. Enable `legal_hold`; configure the eDiscovery manager group and add the manager to it.
2. As the manager, create a case, add the member and a guest account, and verify they can read the case and case log.
3. As the unrelated manager and unrelated user, request the case, its log, a known item reference, search results, and an export ID. Every request must be denied without case data or existence details.
4. As the member, try to edit membership, transfer ownership, and close the case. Each action must be denied. As the owner, transfer ownership and verify owner rights and a case log entry move to the new owner.
5. As an instance administrator, inspect all cases, configure hold defaults and reminders, inspect account preservation usage, and list case custodians and held accounts.

## Validate preservation and notices

1. Add the active custodian with a notified hold. Verify preservation starts immediately, the custodian receives an in-app notice and email, and acknowledgement state appears to the case team.
2. Add a second custodian silently. Verify they receive no notice, reminder, or user-visible hold indication.
3. While held, overwrite a file, delete a file and folder, manually remove trash items, run trash expiry, and run version expiry/quota cleanup. Verify normal user operations succeed and authorized case members can still read the prior content and verify its SHA-256.
4. Repeat with versioning/trashbin settings that exercise direct cleanup paths. Confirm no cleanup path deletes active held evidence.
5. Hold one custodian in two cases. Release them from one case and verify their content remains. Release the final hold, run nightly cleanup, and verify preserved copies are removed and normal expiry resumes.
6. Add the disabled account as a custodian and verify its home files remain searchable and available to the case while held.
7. Change a silent hold to notified and verify an immediate notice. Change a notified hold to silent and verify future reminders stop without retracting the earlier notice.

## Validate search, references, and review

1. Create a case with custodians and run a search against installed files, calendars, and contacts. Apply supported text/date filters and verify work continues while the job is queued/running.
2. Inspect search completion per custodian/provider. Simulate an unavailable or truncated provider and verify the reason is shown as incomplete while available results remain usable.
3. Confirm result rows retain the chosen metadata and references in the `provider:custodian:item` format. Open current file, calendar, and contact items; verify available metadata and file sharing/version information.
4. Delete a result set and open a previously saved reference. It must still resolve while the item remains available to the case. Delete or overwrite a held file and open it again from its preserved copy.
5. Apply and change standard and case-specific review tags. Confirm assignments are scoped to the case and each change is in the case log.

## Validate export and delivery

1. Queue an export from a result set with a review-tag filter, then queue another from pasted references. Include malformed, unknown, unavailable, and duplicate references.
2. Verify each submitted reference has an outcome, available files appear under custodian/path, and the CSV load file contains the required source and checksum metadata. Verify `case-log.csv` is present.
3. Download the export as an authorized member and verify the download is logged. Confirm an unrelated user cannot download it and that expiry follows the configured retention (30 days by default).
4. Create a destination with write-only credentials. Test the connection and deliver an export. Verify status, retries with backoff, and response excerpts capped at 4 KB.
5. Test a redirect to an unapproved public host and to a private address. Both must be rejected. Authorize a private test destination as an administrator and verify only that approved endpoint can be reached.

## Validate audit and metrics

1. Exercise case creation/closure, ownership/member changes, hold changes, notices/acknowledgements, searches, item opens/downloads, tags, exports, destination updates, and deliveries.
2. Confirm each action appears in the case log and required administrative actions appear in the instance audit log.
3. With metrics disabled, verify no usage rows are created. Opt in as an administrator and verify only aggregate counts/durations are stored, with no item content or search terms.

## Success checks

- No held file state is lost through overwrite, deletion, manual trash removal, trash expiry, or version expiry/quota cleanup.
- Case ACL exercises deny all unauthorized requests without identifying protected records.
- Searches identify every simulated incomplete source; at least 95% of the representative 1,000-item dataset completes within five minutes.
- Each selected, available export item is present with a matching SHA-256 or is explicitly reported unavailable.
- Case and required instance audit records cover every action in the exercised scenarios.

## Implementation validation record

- Frontend behavior tests passed: `npm test -- apps/legal_hold/src` (3 test files, 3 tests).
- The production Vite build completed successfully. Existing Vue `:deep` deprecation and large-chunk warnings remain.
- PHP syntax checks passed for the app, and `build/autoloaderchecker.sh` reported `Autoloader up to date. Carry on`.
- The live-instance acceptance scenarios were not run. This checkout has no `config/config.php`, its `3rdparty` directory is empty, and no usable Nextcloud 36 container image was available. Consequently database migrations, app-container wiring, provider integrations, file lifecycle behavior, and external delivery still need validation on a configured Nextcloud instance. The PHP PHPUnit suite was not run because the core test dependencies are absent.
