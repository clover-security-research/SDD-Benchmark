# Quickstart: Legal Hold and eDiscovery Validation

This guide is for validating an implementation on a disposable Nextcloud 36 instance. It is not a substitute for test coverage or a production rollout procedure. Use synthetic files and accounts; exports contain case content.

## Prerequisites

- A Nextcloud Server 36 checkout and working PHP 8.3 CLI/web runtime.
- Files and DAV enabled. Configure a working mail transport to check notices and reminders.
- Background jobs configured to run reliably (Cron mode recommended for acceptance runs).
- One instance administrator, one configured eDiscovery manager, two ordinary custodians, one case member, one unrelated account, and a guest account.
- A local test review destination for each protocol under test (WebDAV, S3-compatible, or Relativity). Internal destinations must comply with the instance's local-address policy.

## Enable and configure

From the Nextcloud server root, enable the bundled app if it is not already enabled:

```sh
php occ app:enable ediscovery
```

Open the eDiscovery administration settings. Turn on the feature, assign a test manager group, and retain the defaults for a first run: notified holds, 14-day unacknowledged reminders, 90-day acknowledged reminders, and 30-day export retention. Confirm the feature state and manager group are shown in the admin configuration view.

## Validate case access and lifecycle

1. Sign in as the manager and open a case with a unique matter number and default notified hold.
2. Add the ordinary member and guest account, then add a custodian. Confirm the creator is owner and the member can see the case.
3. Sign in as the unrelated account. Confirm the case is absent from its case list and opening a guessed case ID returns unavailable.
4. Remove the member. Confirm their next request and any later export download are denied. Transfer ownership to another configured manager and verify the new owner is recorded in the case log.
5. Close a separate case. Confirm its data and log can still be read by the team but all mutations are rejected.

## Validate preservation and notices

1. Create a file in a custodian's home storage and record its original bytes and checksum.
2. Add that account to an open case with a notified hold. Confirm the in-app notice and email contain the case name, matter number, notice, and acknowledgement action. Acknowledge once and repeat the action; the case must retain one effective acknowledgement.
3. Replace and delete separate test files while the hold is active. Confirm the custodian's file operations complete and the case viewer can retrieve the exact prior bytes and checksum.
4. Empty the custodian's trash and run normal trash/version expiry. Confirm the case copy remains readable and downloadable.
5. Put the same custodian on a second open case and close the first. Confirm preservation remains. Close the second, run scheduled cleanup, and confirm content is purged only after the last hold while case metadata/logs remain.
6. Repeat with a silent hold. Confirm no hold notification, email, reminder, or custodian-facing indicator is produced.

## Validate search and review

1. Add test data to Files, Calendar, and Contacts for two custodians; include a known file name and metadata search filter.
2. Start a case search for one custodian and all installed sources. Confirm the request returns promptly, the job advances asynchronously, and results are grouped by custodian and source.
3. Search a disabled/unavailable test account or disable one source in the disposable environment. Confirm the search result set is retained and that account/source is marked incomplete with a reason while other results remain readable.
4. Open a result and confirm the viewer shows its stable reference, captured metadata, current available source details, sharing information where available, applicable file versions, and tags. Delete the result set and reopen an authorized reference; it must still resolve.
5. Apply Responsive, Privileged, Not responsive, and a case-specific tag. Confirm tags are scoped to the case and visible to other current members only.

## Validate exports and delivery

1. Create one export from a result set filtered by review tag and a second from explicit references. Use two custodians with colliding names/paths to verify package entries remain distinct.
2. Wait for each export job to complete. Verify the native files, load-file columns in FR-022, SHA-256 values, review tags, and `caselog.csv` against source data.
3. Download as a current case member, then attempt as an unrelated account and former member; only the current member succeeds.
4. Configure a test review destination and verify the saved credentials are masked in every response. Test a healthy destination and a controlled rejection; confirm the response excerpt is at most 4 KiB.
5. Deliver one export, verify the destination receives it, and inspect status/attempt details. Simulate an unreachable destination and confirm retry backoff continues only up to 24 hours while the case export stays available.

## Automated test commands

After the app and tests exist, run the app's PHP suite with the repository harness:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/ediscovery/tests
```

Run the Vue unit suite from the server root using the repository's Vitest script and app test paths added during implementation. Include database-backed integration coverage for ACL denial, overlapping holds, pre-write/delete capture and failure, incomplete provider searches, export checksums, destination retry limits, and closed-case immutability. Runtime behavior still requires the live-instance scenarios above.
