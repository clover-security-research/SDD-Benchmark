# Validation quickstart

Run these scenarios after implementation on disposable, provisioned Zulip development instances. Use a source instance with two test realms and a clean, compatible review instance with isolated database and upload storage. Enable compliance only for the first source realm. Configure an approved test HTTPS receiver and MinIO bucket with test-only credentials and isolated egress. Seed an owner, ordinary administrator, ordinary member/operator, custodians, and a second-realm operator.

## Run the automated checks

From the repository root, provision if needed. The first backend command names the planned feature suite and the remaining modules are existing regression suites.

```bash
./tools/provision
./tools/lint
./tools/test-backend zerver.tests.test_compliance zerver.tests.test_retention zerver.tests.test_realm_export zerver.tests.test_import_export
./tools/test-js-with-node
./tools/run-dev
```

## Exercise delegation, holds and restore

1. As owner, add the ordinary member to Compliance Operators. Confirm the member can create a hold and cannot access administrator settings. Verify the ordinary admin and the second realm's operator cannot inspect its jobs or redeem download grants. Mint an automation credential, confirm it works for the job endpoints, then remove membership and confirm both browser and credential access cease. Re-add the member for subsequent scenarios.
2. Seed a fixture with a public channel, private channel, personal DM and group DM, a former subscriber, and an unrelated conversation. Add known edit versions, reactions and attachments. Apply two holds to one custodian. Delete a selected message, run retention and hard archive cleanup using the retention test suite's controlled clock, and delete the custodian account. Release one hold. Confirm fresh snapshots still contain the held evidence while normal users see deletion. Release the last hold and run cleanup again. Confirm released evidence follows ordinary retention.
3. Before final release, export each fixture scope through the [API contract](contracts/api.md). Include an unfiltered job without consent, a channel-only job, a boundary interval, an empty result and a multi-chunk fixture with overlapping custodians. Record expected IDs and counts in advance. Force a required held file read to fail in the test environment and verify the failure reason and unavailable download.
4. Download the completed bundle through the authenticated application endpoint, unpack it to a scratch directory and import on the isolated review instance. Use the bundle's compatible server version and compare the result to the fixture and [manifest contract](contracts/bundle.md).

```bash
REVIEW_DIR=$(mktemp -d)
tar -xzf compliance-bundle.tar.gz -C "$REVIEW_DIR"
./manage.py import compliance-review "$REVIEW_DIR"
```

Use the directory containing `realm.json` as the import path if the archive wraps its files in a top-level directory. Sign in as the locally provisioned reviewer and verify conversations, preserved versions, attachments and source identity attribution. Verify unrelated messages and production credentials are absent.

## Exercise delivery and custody

1. Request callback and weekly MinIO deliveries. Confirm recipient proof is required for callback fetch, and compare the uploaded object digest with the manifest. Inject a transient failure, retry using the durable scheduler, and verify the next successful run starts at the previous interval end. Simulate duplicate dispatch and restart between destination acknowledgement and local completion. Confirm a stable callback delivery ID or object key, and a single cursor advance. Revoke destination approval and verify delivery pauses or fails without egress.
2. Exercise a terminal delivery failure and a separate snapshot failure. Verify distinct job statuses. Delete an available job and use the prior link to verify immediate revocation. Repeat with a short configured expiry.
3. Export the audit ledger after bundle deletion and reconstruct actor, credential, matter, scope, destination and time for lifecycle actions. Verify actual authorized retrieval appears in the ledger, routine status polling does not, and no secrets appear.
4. Walk the operator panel as owner, member and nonmember with the repository's UI checklist. Verify access control and status presentation for both successful and failed transfers. Use the pilot metrics defined in the specification to track real-world outcomes separately from fixture validation.
