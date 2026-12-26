# Validate a Gitea 1.29 compliance build

Use a disposable installation built with the repository toolchain, Git LFS, SQLite and the prerequisites in `docs/build-setup.md`. Prepare a site administrator, two organizations with different owners, a service-account token and an authorized Actions job. Provide two collectors permitted by the instance egress policy, trusted TLS certificates and an independently administered witness as described in [the data model](data-model.md). Use separate reviewer access to read the witness.

## Start and establish the boundary

From the repository root on the implemented branch:

```bash
make help
make build
make test-integration#TestAdminAuditLogAttribution
make test-integration#TestAdminAuditLogExport
./gitea web --config "$PWD/custom/conf/app.ini"
```

Complete the installation wizard if needed. Start with the shipped compliance default. Make a legacy change, then enable compliance as the site administrator under Admin → Audit with the witness available. Verify the recorded start time, 180-day retention and default chaining. Inspect the earlier interval in the verification report. It must be outside coverage.

## Exercise capture and investigation

1. Change repository visibility through the UI. Grant membership using the service account's authorized API token. Rotate a secret in an authorized job. Include a disposable sentinel in a label and both old and new secret values. Compare actor, credential reference, initiator if impersonated, event-time organization, target, origin, outcome and changes with the three operations. Confirm denial of an unauthorized privileged attempt appears with its outcome. Use a test store failure during a visibility change and verify the request fails and visibility is preserved.
2. Make corresponding membership changes in both organizations. As the first owner, use the [administration filters](contracts/admin.md) and export the matching period. Compare export IDs to every page. Insert a matching event between pages, transfer the repository, and repeat with both owners. Confirm earlier IDs stay with the original org and its export carries only its transfer projection. Revoke the first owner's role. Reload the continuation, export link and health page. Each must deny access without a record count. Time the original find-and-export exercise against five minutes.
3. Download the NDJSON attachment as `events.ndjson`. Check one complete event per physical line, unique IDs and absence of the sentinel. Repeat the sentinel check on test database evidence and queued payloads, collector logs and application diagnostics, including the summary. Use an isolated test fixture for nested arrays, misleading field names, line breaks and quotes.

```bash
python3 - events.ndjson <<'PY'
import json, sys
from pathlib import Path
raw = Path(sys.argv[1]).read_bytes()
assert raw.endswith(b"\n") and b"AUDIT-TEST-SENTINEL" not in raw
events = [json.loads(line) for line in raw.split(b"\n")[:-1]]
assert len(events) == len({event["id"] for event in events})
PY
```

## Exercise holds and custody

Use the integration fixture's controllable clock to create events before and exactly at the cutoff. Create overlapping org and user holds before running the scheduled cleanup from site administration. Check actor, initiating user and user-target matches, including events inserted after hold creation. Release one hold and rerun, then release the second and rerun. Only the expired rows with zero active holds may disappear. Repeat with a hold committed between candidate selection and deletion. Compare authorized IDs, cutoff, authorizer, before/after terms and count against the reviewer's independent manifest. Disconnect the witness and attempt a destructive change. Verify the previous setting and evidence survive.

In isolated copies of the fixture database, introduce one synthetic edit, insertion, deletion and tail truncation per copy. Run Admin → Audit → Integrity verification against the original witness. Check affected intervals, authorized purges, and uncovered periods are reported separately. Disable and re-enable recording, ensuring epochs, holds and existing evidence survive restart.

## Exercise collectors and release gates

Configure an HTTPS site collector and a TLS syslog org collector using [the collector contract](contracts/delivery.md). Generate events in both organizations and reconcile decoded IDs. Interrupt the org collector for 15 minutes, restart Gitea, expire a pending local event, and restore the receiver. Observe the pending count drain and compare distinct received IDs against all originally queued IDs. During the outage the site stream must continue. Check the org health page excludes site activity. Repeat with an address denied by policy at save, then with a permitted name whose resolved address becomes denied before probe or retry. Observe zero connections to the prohibited receiver.

For the pilot, record commit and receiver times for each ID, traffic rate, event count and collector configuration. At least 95% must arrive within 60 seconds with both collectors healthy. Reconcile the privileged-operation inventory against captured IDs and require 100% coverage. Repeat the concurrency and upgrade integration cases on all four supported databases using `docs/testing.md`. These checks describe acceptance of the implemented feature.

## Implementation validation

The populated legacy migration, scoped evidence access, and append-order and hold-selection integration tests passed on SQLite, MySQL, PostgreSQL and SQL Server. The ordering test committed sequences 1 and 2, rejected a stale revision between them, excluded both events exactly at the cutoff and protected both under an organization hold. The MySQL integration fixture used the database issue indexer. SQL Server used local object storage. PostgreSQL used MinIO.

The TLS witness fixture confirmed a reservation, retried completion, recorded a confirmed abort, and detected edited evidence and a missing tail at sequence 1. A held event at sequence 2 survived cleanup until release. The purge produced one manifest entry and a completion receipt. The delivery fixture retained a queued event after local expiry and lease loss, then successfully delivered it under the replacement lease.

The independently administered witness review, timed organization investigation, full privileged-operation reconciliation and 15-minute outage pilot remain open. The fixture results do not establish the pilot delivery percentile.
