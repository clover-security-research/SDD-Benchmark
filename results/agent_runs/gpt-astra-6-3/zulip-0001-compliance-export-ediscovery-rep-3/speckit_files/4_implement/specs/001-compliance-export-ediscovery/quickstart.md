# Validation guide

Run after implementation in a disposable provisioned Zulip development checkout with PostgreSQL, RabbitMQ, private test storage and test-only wrapping keys. The compliance suites, flags and routes below are proposed interfaces. Use a local TLS callback fixture and an approved isolated MinIO bucket with dummy credentials. Never send production evidence.

## Setup and automated checks

From the repository root, provision if needed and activate the development environment. Run these checks with the test runner managing its own databases.

```bash
./tools/provision
./tools/lint zerver zproject/urls.py
./tools/test-backend zerver.tests.test_realm_export zerver.tests.test_import_export
./tools/test-backend zerver.tests.test_compliance zerver.transaction_tests.test_compliance
./tools/test-backend zerver.tests.test_compliance_delivery zerver.tests.test_compliance_import
```

The proposed suites should set the server flag both ways, run real queue handlers against persisted jobs, control time and inject worker restarts. Existing portability tests must retain consent behavior.

## End-to-end review

Start `./tools/run-dev` with discovery enabled and the test keys and destination approvals configured. Use two disposable realms. Set BASE to the first realm URL ending in /api/v1/compliance, OWNER and OPERATOR to local test email and API key pairs separated by a colon, and OPERATOR_ID and CUSTODIAN_ID to local numeric IDs.

```bash
curl -fsS -u "$OWNER" "$BASE/delegation"
curl -fsS -u "$OWNER" -X PUT "$BASE/delegation" \
  --data "revision=$REVISION" --data "user_ids=[$OPERATOR_ID]" --data 'subgroup_ids=[]'
curl -fsS -u "$OPERATOR" "$BASE/holds" --data 'name=Review' \
  --data 'matter_ref=LIT-2027-014' --data "custodian_ids=[$CUSTODIAN_ID]"
curl -fsS -u "$OPERATOR" "$BASE/jobs" --data 'matter_ref=LIT-2027-014' \
  --data "custodian_ids=[$CUSTODIAN_ID,$CUSTODIAN_ID]"
```

Set REVISION from the first response before PUT. Use the returned job_id as JOB. With fixture messages present before submission, poll until ready, then request a link.

```bash
curl -fsS -u "$OPERATOR" "$BASE/jobs/$JOB"
curl -fsS -u "$OPERATOR" -X POST "$BASE/jobs/$JOB/links"
```

Fetch the returned URL using the same authenticated client. Inspect and safely extract the test archive into an empty directory. On a clean compatible review server set DIRECTORY to the extracted export root and run `./manage.py import review "$DIRECTORY" --compliance`. Compare against the independent fixture inventory using the [archive contract](contracts/bundle.md).

## Acceptance matrix

1. **Delegation.** Try disabled, owner-only, admin, member, operator and foreign-realm access. Verify indirect non-owner grants fail, operator settings remain unchanged and foreign IDs match unknown responses. Revoke membership and tokens mid-transfer. Verify no subsequent access, ordinary session entries or hold release.
2. **Preservation.** Seed five custodians, overlapping holds, an idle subscriber, a later joiner, a nonconsenting sender, private and public channels, both DM forms, shared files and unrelated controls. Race activation and backfill against edits, reactions, bulk deletion, account and channel removal and retention. Verify exact surviving versions, unchanged user-visible deletion and no notices. Disable discovery through cleanup. Release twice and check original time, overlap and final eligibility.
3. **Snapshot.** Exercise invalid and empty selections, zero matches, UTC boundaries and channel-only filters. Mutate after cutoff and restart during batching. Require exact imported IDs via mapping, chronology, recipients, formatting, files and inert configuration. Remove a required file and expect a named failure with no link or delivery. Inspect storage for ciphertext and test grant expiry at 15 minutes, deletion and default expiry at 30 days.
4. **Delivery.** Follow the [API contract](contracts/api.md). Accept a callback without fetching, then fetch and acknowledge. Verify checkpoint advancement only on confirmation. Run a weekly baseline and two intervals with an old edit, interrupted upload and exhausted retries. Recover, apply deltas in order and replay once. Verify no omissions or duplicates, local cleanup and stable retry IDs. Reject unapproved routes and redirects. Check logs and archives for fixture secret values.
5. **History.** Export LIT-2027-014 after release, account removal and expiry. Reconcile every action against a dated fixture ledger, including failed attempts, automation attribution and audit export. Exclude automated status polls. Verify no update or deletion interface.

For SC-001–005 track three distinct pilot organizations completing scheduled delivery in month one, monthly successful logical runs divided by accepted uncancelled runs due for evaluation (including requested transfers, counting retries once), reviewer escalations, preservation and disclosure failures, and audit reconciliation. Require at least 99% success, zero escalations or disclosures and complete controlled reconciliation.
