# Validate the compliance workflow after implementation

Use disposable, provisioned same-version Zulip source and review servers with PostgreSQL, RabbitMQ, an encrypted private spool, an HTTPS callback receiver and an approved MinIO bucket. The commands below describe acceptance of the planned implementation. Supply a source realm URL in BASE (including /api/v1/compliance), an owner and operator in OWNER and OPERATOR (email:API-key), and same-realm integer IDs in OPERATOR_ID and CUSTODIAN_ID. Set COMPLIANCE_EXPORT_ENABLED in development settings, configure the deployment's approved endpoints and encryption, apply migrations, and start the normal web and worker processes.

```bash
./tools/provision
./manage.py migrate
./tools/run-dev
```

In another shell, first submit the job creation request below before assigning the operator and verify denial. Then grant membership and repeat.

```bash
curl --fail-with-body -u "$OWNER" -X PUT "$BASE/authority" \
  --data-urlencode "member_ids=[$OPERATOR_ID]"
curl --fail-with-body -u "$OPERATOR" "$BASE/holds" \
  --data-urlencode 'matter=LIT-2027-014' --data-urlencode "custodian_ids=[$CUSTODIAN_ID]"
curl --fail-with-body -u "$OPERATOR" "$BASE/jobs" \
  --data-urlencode 'matter=LIT-2027-014' --data-urlencode "custodian_ids=[$CUSTODIAN_ID]"
```

Set JOB_ID to the returned identifier. Poll until ready, issue a link and fetch the archive. Use a private temporary directory. On the clean review server, set BUNDLE to the downloaded file and EXTRACTED to its extracted top-level directory.

```bash
curl --fail-with-body -u "$OPERATOR" "$BASE/jobs/$JOB_ID"
FETCH_URL=$(curl -fsS -u "$OPERATOR" -X POST "$BASE/jobs/$JOB_ID/links" | jq -er .url)
curl --fail --output evidence.tar.gz "$FETCH_URL"
review_dir=$(mktemp -d)
tar -xzf "$BUNDLE" -C "$review_dir"
./manage.py import review "$EXTRACTED"
```

| Exercise | Observable result |
|---|---|
| Seed known public/private channel messages before joining, while subscribed and after leaving; include an independently authored message, 1:1 and group DMs, overlapping custodians, a nonconsenting participant, a custom emoji, edits, a historical file and an unrelated DM. Export unfiltered, with explicit channels, and at exact UTC bounds. | Reconcile original source IDs, participants, settings, versions, reactions, linked bytes and manifest counts against the independent seed inventory after import. No unrelated conversations. Channel filter excludes DMs. Empty valid scope result imports with zero messages. |
| Reject an empty custodian list, explicit empty channels, equal/reversed bounds and foreign IDs. Try a foreign and a nonexistent job, hold and grant. | No partial writes; indistinguishable foreign/missing outcomes. |
| Hold five custodians including one in a second matter. Edit and delete messages, expire retention, run archive and unclaimed-file cleanup, then delete an account. Interleave hold activation with a destructive transaction in both commit orders. Release holds one at a time. | Ordinary users see normal deletion and receive no notice. Evidence present at activation survives with attribution, including files after cleanup. Final release restores ordinary disposal eligibility. |
| Pause worker after snapshot acquisition; edit a message, replace a file and restart workers before and after sealing. Remove access to one required blob in a separate fixture. | One consistent snapshot or explicit failure. Missing bytes identify the item, with no downloadable partial result. |
| Create a callback destination and submit a job. Acknowledge its notice, interrupt one fetch and finish another. Compare with manual-only download and an unused grant. | Only completed callback fetch confirms delivery and removes local access. Manual-only fetch keeps the bundle ready. Logs distinguish issuance, interruption and actual completion. Expiry or deletion invalidates all grants. |
| Create a weekly schedule to approved MinIO. Fail a transfer, advance the test clock, edit and delete older responsive messages, simulate lost acknowledgement, then resume and run the next interval. Test an unapproved origin and a redirect. | Backoff is visible, failed interval is retried once logically, remote checksum matches, next confirmed cutoff has no gaps. Changes to older messages are reviewable. Unauthorized routes receive no traffic or credentials. |
| Issue a token, poll, revoke and repeat using a second token after removing membership. Disable the feature during a hold and a scheduled job. Compare two realms' audit exports after local expiry. | Token cannot call unrelated APIs. Owner outside the group is denied. Old sessions, grants and tokens lose compliance access; schedules suspend and holds persist. Each realm's trail reconstructs actions and actors without confidential entries in ordinary listings or secrets in logs. |

Run existing regressions and the proposed feature suite on the provisioned checkout. Include migration coverage for existing realms and OpenAPI example validation. Spot-check the original portability consent behavior and support-assisted export.

```bash
./tools/test-backend zerver.tests.test_realm_export zerver.tests.test_import_export zerver.tests.test_retention zerver.tests.test_outgoing_http
./tools/test-backend zerver.tests.test_compliance_export
./tools/lint
```

For acceptance, compare the import with [the bundle contract](contracts/bundle.md), including excluded records. Rehearse partner-sized data under concurrent ordinary traffic and record request latency, maximum worker memory, lock waits, bytes staged and cleanup time before enabling the first partner.

### Repeat the MinIO transport test

Start a disposable MinIO server with HTTPS and create a test bucket. Set
`ZULIP_TEST_COMPLIANCE_MINIO` to a private JSON file containing the server
`url`, pinned `address`, trusted `ca_file`, `region`, `bucket`, `access_key`
and `secret_key`. The test uploads under a unique `zulip-test/` prefix.
Use credentials scoped to the disposable bucket and remove the bucket after
the rehearsal.

```bash
./tools/test-backend zerver.tests.test_compliance_delivery.ComplianceDeliveryTest.test_minio_multipart_lost_acknowledgement
```

The test transfers a multipart object, discards the first acknowledgement and
checks that the retry confirms the same object's size and checksum.
