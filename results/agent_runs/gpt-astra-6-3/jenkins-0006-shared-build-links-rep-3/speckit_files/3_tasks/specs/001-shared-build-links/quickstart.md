# Validation guide

Run after implementation on a disposable controller. Use JDK 21, Maven and the frontend prerequisites in CONTRIBUTING.md. The test names below are proposed suites.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core -Dtest='SharedBuildLinks*Test' test
mvn -pl test -Dtest='SharedBuildLinks*Test' test
mvn -pl war hpi:run
```

Configure Jenkins URL and deny anonymous read. Create a reader, job owner and administrator. Enable sharing for upgrade fixtures. Prepare nested jobs with upstream causes, a running parameterized build, masked console output, JUnit cases and two archives including a 3 GB file. Install optional plugins for positive cases. Repeat without them to confirm unavailable options. Use dummy credentials and a local fake delivery transport.

## Create and isolate

Set BUILD_URL to the full run URL ending in slash. Use a private netrc file with a test user's API token. Disable shell tracing. Keep responses private.

```sh
umask 077
work=$(mktemp -d)
curl -fsS --netrc -H 'Content-Type: application/json' \
  -d '{"label":"Customer"}' "${BUILD_URL}shared-links/create" > "$work/link"
url=$(jq -er .url "$work/link")
curl -fsS "${url}api/json" | jq 'keys'
```

Expect only Summary. Repeat via sidebar, overflow, CLI and Pipeline using the [contract](contracts/interfaces.md). Verify blank labels and unavailable choices leave no rows. Toggle implicit Share under matrix and folder ACLs. Check explicit grants and anonymous denial. Create a broad second link. Alternate signed-out and signed-in views on both root configurations. Inspect HTML, JSON, case pages and direct downloads for scope isolation. Verify masking, five-second refresh until completion, language fallback and per-link counts.

## Exercise lifecycle and concurrency

- With a test clock exercise presets, custom midnight, extension, copy, lower and higher maxima, keep and release, suspension, expiry and bulk revocation against the [state rules](data-model.md). Check 410 versus unknown 404. Restart, rename, move, remove creator and delete then recreate jobs and runs. Check unrelated links remain unchanged. Verify clean-install and upgrade defaults separately.
- Complete a downstream job after creation. Traverse nested names, repeated causes and cycles. Confirm new unauthorized, removed and unrelated targets disclose nothing. Verify related files and retries remain unavailable.
- Copy a limited attachment URL into FILE_URL. Interrupt the first command mid-transfer, then resume and compare with the original fixture checksum.

```sh
curl -f --limit-rate 8M -o "$work/image" "$FILE_URL"
curl -f -C - -o "$work/image" "$FILE_URL"
sha256sum "$work/image"
```

- Expect one completion. Retry overlapping portions, race two files for the last slot, then check exact exhaustion text and working Summary. Expire another grant before resuming. Monitor heap for bounded streaming.
- Submit a valid device choice twice with one confirmation. Verify one queue entry, unchanged protected values, exact cause and progress. Try invalid and disabled cases and verify no enqueue.
- Test rejected cards, inert response text, redirect restrictions, timeout, private history and email. Abort a deferred build and advance the clock through 1, 5 and 15 minute waits with a restart. Check failure rows, revocation suppression, sanitized audit events and opt-out.
- For SC-005 run 40 independent clients with distinct scopes every 30 seconds for ten minutes. Compare each body against its expected fields and withdraw selected grants between rounds. Require zero mismatches and denial on every first subsequent request.

## Release observations

For SC-001–004 recruit five consenting design partners and record unassisted completion and scope confirmation for all five. At LTS baseline record participating controllers granting anonymous Job/Read. At day 90 require at least 30% of that cohort to have removed it and median completion-to-first-vendor-view below five minutes, flooring early views at zero. Count fewer than ten support tickets in the first quarter. Use partner observations separately from anonymous weekly aggregates.
