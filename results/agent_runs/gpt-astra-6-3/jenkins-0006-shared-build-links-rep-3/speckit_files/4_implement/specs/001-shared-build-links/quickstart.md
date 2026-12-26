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

## Pipeline creation

Bind a Jenkins username and API token as a username/password credential on a trusted agent. Keep the response outside the workspace and pass it only to the intended recipient through a private channel. Do not echo the URL, archive the response or interpolate credentials in Groovy.

```groovy
withCredentials([usernamePassword(credentialsId: 'share-api', usernameVariable: 'SHARE_USER', passwordVariable: 'SHARE_TOKEN')]) {
    sh '''
      set +x
      set -eu
      umask 077
      work=$(mktemp -d)
      trap 'rm -rf "$work"' EXIT
      printf 'user = "%s:%s"\\n' "$SHARE_USER" "$SHARE_TOKEN" > "$work/auth"
      curl -fsS --config "$work/auth" -H 'Content-Type: application/json' \\
        -d '{"label":"Release review","days":7}' \\
        "${BUILD_URL}shared-links/create" > "$work/response"
      jq -er .url "$work/response" > "$work/private-url"
      # Consume the file here using the approved private delivery mechanism.
    '''
}
```

## Operational privacy

Treat the full URL as a bearer credential. Anyone receiving a forwarded copy has the same rights until withdrawal or expiry. Disable access logging on the context-relative /share/ prefix on both hosts or replace the entire matching request target with /share/[redacted] before recording it. Apply the same rule to upstream traces, error logs, analytics and Referer fields. Never record request or response bodies. Review the console before sharing because secrets already printed without masking remain visible.

Delivery is at least once. A controller crash after acceptance but before acknowledgement can cause a duplicate message on recovery. After a download disconnect, resume with the same attachment URL. A crash can require retransmission of the last uncommitted portion.

## Automated acceptance fixtures

Run the normal suites above on each JDK. The long tests are opt-in to avoid adding ten minutes or multiple gigabytes of I/O to every ordinary core change.

```sh
mvn -pl test -Dsharing.load=true -Dtest=SharedBuildLinksLoadTest test
mvn -pl test -Dsharing.large=true -Dtest=SharedBuildLinksLargeArchiveTest test
```

The load fixture issues 40 concurrent requests every 30 seconds from minute zero through minute ten. It checks each response label and console visibility and revokes eight links before the midpoint requests. The archive fixture streams a sparse 3 GiB file in two ranges and verifies the boundary, final byte and completion count. The delivery fixture injects local transport failures and reloads XML between attempts. It does not contact a real recipient.

The implementation uses the run action for sidebar and overflow navigation and a standalone holder renderer in ShareProjection. Holder responses bypass Jenkins page layout and use local webpack bundles. Store mutations use the controller store monitor to serialize policy changes and grant commits. File streaming and delivery transport run outside that monitor.
