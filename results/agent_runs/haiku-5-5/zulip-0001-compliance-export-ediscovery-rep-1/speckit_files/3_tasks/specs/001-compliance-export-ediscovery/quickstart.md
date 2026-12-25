# Quickstart: Compliance Export & eDiscovery Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contract**: [contracts/compliance-api.md](./contracts/compliance-api.md) | **Data model**: [data-model.md](./data-model.md)

This is a validation guide: it lists the scenarios that prove the feature works end to end. Implementation details belong in tasks.md.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`), started with `./tools/run-dev`. If the environment runs in a container, run `./tools/` commands inside it.
- Server setting `COMPLIANCE_EXPORT_ENABLED` set to true for the development server.
- At least one realm owner, one ordinary member who will be the operator, and five member custodians with messages in a public channel, a private channel, and a group DM.
- An S3-compatible store for testing. Either a local MinIO-style container, or the test fixtures used by the backend test suite.
- A webhook receiver that accepts HTTPS POSTs (for example, a local HTTPS test server).

## Setup commands

```bash
./tools/provision
./tools/run-dev
./tools/test-backend zerver.tests.test_compliance_permissions   # after implementation
```

## Scenario 1: Operator role (User Story 1)

1. As the owner, grant the role to the member.
2. As the member, call `GET /json/compliance/operators`. Expect success.
3. As the owner, call `GET /json/compliance/operators`. Expect the uniform refusal (owners hold no implicit capability).
4. As the operator, attempt an administrative action such as changing a channel setting through the normal admin endpoint. Expect refusal and no change.
5. As the owner, revoke the role. As the former operator, call any compliance endpoint. Expect the uniform refusal.

**Expected**: Each refusal creates an audit entry with the attempted action and reason (FR-047).

## Scenario 2: Legal hold preserves content (User Story 2)

1. As the operator, `POST /json/compliance/holds` with `matter_id = "LIT-2027-014"` and custodian A.
2. As custodian A, delete one of their own messages through the normal delete endpoint.
3. Run the retention sweep for the realm (the existing retention management path, with a short retention window configured for the test realm).
4. As the operator, run an export for custodian A. Expect the deleted message and all held messages to be included.
5. As custodian A, inspect own profile, settings, and API responses. Expect no hold indication anywhere (FR-010).
6. Release the hold. Confirm no content was removed at release (FR-012). Run retention again; the content now follows the normal rules.

**Expected**: A non-held member's content is deleted under the normal rules at step 3 (FR-014).

## Scenario 3: Complete scoped export (User Story 3)

1. Seed a realm with a custodian who has messages in a public channel, a private channel, and a group DM, including an edit, a reaction, and an attachment.
2. As the operator, create an export with no date range and no conversation filter. Expect `state = completed` and `omitted_count = 0`.
3. Verify `included_count` equals the number of in-scope messages, including non-custodian messages in the same conversations (FR-021).
4. Create a second export with `date_from` and `date_to` set inclusively to the timestamps of two messages. Expect both endpoints included and nothing outside the range (FR-020).
5. Create a third export with a conversation set containing only the public channel. Expect nothing from other conversations (FR-019).
6. Remove an attachment's stored object in a test environment. Re-run. Expect `state = incomplete` with one omission listing the reason (FR-025).
7. Create an export whose scope matches nothing. Expect `state = completed` with `included_count = 0` (User Story 3, scenario 8).
8. Load a completed bundle into a clean instance via the existing import path (`do_import_realm` in the import tests). Compare senders, timestamps, conversations, reactions, and edits with the source (FR-024, SC-002).

**Expected**: Consent is irrelevant. Set a custodian's `allow_private_data_export` to false and confirm their private and DM content is still included (FR-016, SC-003).

## Scenario 4: Delivery (User Story 4)

1. Create a webhook destination with an HTTPS URL. Create an S3-compatible destination pointing at a self-hosted endpoint.
2. Run one export to each. Expect the webhook to receive a completion notice containing a fetch link, and the bucket to contain the bundle with a matching checksum (FR-031, FR-032).
3. Make the webhook return 503 for the first attempts. Expect retries at 1, 2, 4 minutes, and so on, up to 8 attempts total (FR-033).
4. Keep the webhook failing. Expect `state = delivery_failed`, the last error shown, `delivered_at` unset, and the bundle still downloadable until expiry (FR-034).
5. Create a webhook destination with an `http://` URL. Expect the request to be refused.
6. Enter S3 credentials, then view the destination. Expect credentials not shown. Search audit entries and the bundle for the secret string. Expect no match (FR-036).

## Scenario 5: Job management and download (User Story 5)

1. Create two exports as two different operators. As a third operator, list jobs. Expect both jobs with state, creator, and scope (FR-037).
2. Request a download link. Wait longer than 5 minutes and redeem it. Expect refusal (FR-039).
3. As a non-operator, request status, download, and delete for an existing job and a nonexistent job. Expect identical responses (SC-007).
4. Delete a job. Expect the bundle removed, the job `deleted`, and audit entries retained (FR-041).
5. Set the retention window to a short value in the test. Let an undelivered bundle pass it. Expect `state = expired` (FR-043). Confirm a bundle with a delivery in progress does not expire (FR-044).

## Scenario 6: Audit trail (User Story 6)

1. Perform each of the six actions once for one matter: place a hold, release it, create an export, deliver it, download the bundle, delete the job.
2. As the operator, `GET /json/compliance/audit?matter_id=LIT-2027-014`. Expect one complete entry per action, in order, each with actor, matter, scope, destination kind where applicable, and timestamp (FR-045, FR-046, SC-005).
3. Attempt to update or delete an audit row directly through the database. Expect the trigger to reject it (FR-048).

## Scenario 7: Tokens (User Story 7)

1. As the operator, mint a `compliance_export` token. Expect the secret shown once only (FR-050).
2. Use the token to create a hold and an export. Expect success. Use it for an administrative action. Expect refusal (FR-051).
3. Confirm the token does not appear in session or device listings (FR-053). Confirm its actions appear in the compliance audit trail marked as token activity (FR-054, SC-008).
4. Pause the operator's role. Confirm the token is refused while the minter holds no grant (decision 3 in plan.md). Re-grant. Confirm the token works again. Confirm revoking the role did not set `revoked_at` (FR-055).
5. Revoke the token. Confirm the next request is refused (FR-052).

## Scenario 8: Schedules (User Story 8)

1. Create a weekly schedule for one custodian with a webhook destination.
2. Advance time in the test harness by one period. Expect one job with `schedule_id` set, covering messages up to the watermark (FR-056).
3. Send new messages, advance another period. Expect the second run to contain only messages after the first run's watermark and none sent before it (FR-057).
4. Pause the schedule. Advance time. Expect no new run (FR-059). Resume, then cancel. Expect no runs after cancel.
5. Simulate a sweeper outage across two periods, then restart it. Expect both missed runs to execute in order without skipping coverage (FR-058).

## Scenario 9: Feature gate and rollout

1. Set `COMPLIANCE_EXPORT_ENABLED` to false. Expect every compliance endpoint to return the uniform refusal (FR-060).
2. With the gate off, confirm an existing hold still prevents deletion and retention removal of held content (FR-061).
3. With the gate off, confirm the sweeper creates no new export, delivery, or schedule runs (FR-061).

## Scale check

Run an export over at least 10,000 seeded messages for the verification run in SC-001. Record elapsed time and confirm progress updates appear during the run. Measure throughput to confirm the 1,000,000-message target is plausible; record the figure in the plan's Open Decisions if it changes the target (FR-027).

## Automated checks before merge

```bash
./tools/lint <changed files>
./tools/run-mypy
./tools/test-backend zerver.tests.test_compliance_permissions zerver.tests.test_compliance_holds \
  zerver.tests.test_compliance_retention_hold zerver.tests.test_compliance_export_scope \
  zerver.tests.test_compliance_export_roundtrip zerver.tests.test_compliance_bundle_crypto \
  zerver.tests.test_compliance_delivery zerver.tests.test_compliance_tokens \
  zerver.tests.test_compliance_audit zerver.tests.test_compliance_schedule
```

Plus the OpenAPI consistency tests for the new endpoints, and the coverage check for changed modules (`fix-backend-coverage` skill if needed).
