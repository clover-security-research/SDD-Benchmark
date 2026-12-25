# Quickstart: Compliance Export & eDiscovery Validation

**Feature**: `001-compliance-export-ediscovery` | **Contract**: [contracts/compliance-api.md](contracts/compliance-api.md) | **Data model**: [data-model.md](data-model.md)

This guide runs the feature end to end on a development server and points at the checks that prove each user story. It does not contain implementation code. Implementation belongs in `tasks.md`.

## Prerequisites

- A provisioned Zulip development environment. Run `./tools/provision` if the tools report it is outdated. Do not skip the check with `--skip-provision-check`.
- If the environment runs in a container, run every `./tools/` command inside it, for example `vagrant ssh -c 'cd ~/zulip && ./tools/test-backend ...'`.
- A development realm with at least: one realm owner, one realm administrator who is not a compliance operator, one compliance operator, and five members to act as custodians.
- Custodians with messages in a public channel, a private channel, and a direct message, plus at least one edited message and one message with an attachment.
- For delivery checks: a local HTTPS receiver for webhooks, and an S3-compatible store reachable at a customer-style address. A local MinIO instance works. A private-address destination needs the server setting enabled, and that setting is off by default.

## 1. Start the development server

```bash
./tools/run-dev
```

Enable the feature for the development server only:

```bash
# In the development settings, not in production configuration
COMPLIANCE_ENABLED=True ./tools/run-dev
```

Expected: with the setting off, every compliance endpoint refuses and no compliance rows are written (User Story 1, scenario 4).

## 2. Role separation (User Story 1)

1. As a realm owner, add a member to the compliance operator group through the existing user-group membership API.
2. As that member, call `GET /compliance/holds`. Expected: success.
3. As that member, attempt a realm settings change, a user management action, and a channel management action. Expected: each is refused.
4. As a realm administrator who is not in the group, call `POST /compliance/exports`. Expected: `403`.
5. Check the audit trail for the role grant. Expected: a `COMPLIANCE_ROLE_GRANTED` record.

Automated check: a backend test module for role separation, run with `./tools/test-backend zerver.tests.test_compliance_access`.

## 3. Legal hold (User Story 2)

1. Place a hold on a test custodian with `POST /compliance/holds`, using matter `LIT-2027-014`.
2. As the custodian, delete one of their messages through the normal message API. Expected: the message disappears for end users, exactly as today.
3. Run the retention archiving job for a channel whose policy would expire the custodian's other messages. Expected: held messages are preserved, not removed.
4. Check that a non-held member's deletion and retention behave exactly as before. Expected: no change in archive counts for that member.
5. Place a second hold on the same custodian, release the first, and confirm the content is still preserved. Expected: preservation continues until the second hold is released.
6. Release the last hold, then run `clean_archived_data` after the vacuuming delay. Expected: the content follows normal retention from release onward (FR-014).
7. Check every end-user surface for hold status. Expected: no indication anywhere (SC-009).

Automated check: `./tools/test-backend zerver.tests.test_compliance_hold`.

## 4. Scoped export (User Story 3)

1. Create a job with `POST /compliance/exports`, using the custodians, no date range, and no channel set.
2. Poll `GET /compliance/exports/{job_id}` until `state` is `completed` or `failed`.
3. Check the manifest. Expected: every conversation in which a custodian authored a message is listed; per-custodian and per-conversation counts are present; a checksum is recorded for each part.
4. Repeat with a date range and confirm the bundle records the exact UTC range, with inclusive boundaries.
5. Repeat with a channel set and confirm only those channels appear.
6. Use a custodian with no messages in range. Expected: job completes with a zero count for that custodian.
7. Load the bundle into a clean development realm through the existing import path. Compare message text, reactions, edit history, attachments, and custodian records (FR-021, SC-002).
8. Force a capture failure in a test. Expected: the job is `failed` with `failure_reason` set, and no partial bundle is marked complete (FR-022).

Automated checks:
- `./tools/test-backend zerver.tests.test_compliance_export`
- `./tools/test-backend zerver.tests.test_compliance_export_roundtrip`

## 5. Download and delete (User Story 3, scenario 8)

1. Request a link with `POST /compliance/exports/{job_id}/download-link` as the operator.
2. Download within 15 minutes. Expected: success.
3. Wait past the expiry, or advance the test clock, and retry. Expected: refused.
4. Try the link as a different user. Expected: refused with the same response as an invalid link (User Story 3, edge case).
5. Delete the job. Expected: the bundle is removed, the job record remains, and the audit records remain (FR-025).

## 6. Delivery (User Story 4)

**Webhook**
1. Create a webhook destination with an HTTPS address. Expected: saved.
2. Try an `http://` address. Expected: refused (FR-027).
3. Try a private address with the server setting off. Expected: refused (FR-029).
4. Run an export with that destination. Expected: the receiver gets a completion notice with the job identifier, state, and a fetch link.
5. Open the fetch link without logging in. Expected: the bundle downloads.
6. Make the receiver return errors. Expected: retries with increasing waits; after the final failure, `delivery_state` is `delivery_failed` and the operator is notified.

**S3-compatible**
1. Create an S3 destination with a custom endpoint, region, and credentials.
2. Run an export. Expected: the bundle arrives, and the job is `delivered` only after the checksum matches the manifest (FR-032).
3. Read the destination configuration. Expected: the credential is never shown in full, only `credential_hint` (FR-028).
4. Confirm the local copy is removed after delivery, while the job and manifest remain (FR-037).

**Schedules**
1. Create a weekly schedule for a matter.
2. Run two intervals. Expected: the second run covers only content created since the previous successful run (FR-033).
3. Release every hold on the matter. Expected: the schedule stops and creates no further runs (FR-034).

Automated checks: `./tools/test-backend zerver.tests.test_compliance_delivery`.

## 7. Audit (User Story 5)

1. Perform each compliance action once.
2. Call `GET /compliance/audit?matter=LIT-2027-014`. Expected: each action appears with actor, matter, scope, destination when applicable, timestamp, and outcome (SC-006).
3. Try to edit or delete an audit record through each compliance surface. Expected: each attempt is refused (FR-039).
4. Export the trail with `GET /compliance/audit/export`. Expected: every matching record is present (FR-040).

Automated check: `./tools/test-backend zerver.tests.test_compliance_audit`.

## 8. Automation credential (User Story 6)

1. As a compliance operator, mint a credential with `POST /compliance/credentials`. Copy the token; it is shown once.
2. Use it to create an export and read its status. Expected: success.
3. Use it for a realm settings change. Expected: refused (FR-044).
4. Revoke it, then use it. Expected: refused on the next request (FR-043).
5. Check the audit trail. Expected: each use is recorded, attributed to the credential and the operator who minted it (FR-041).

Automated check: `./tools/test-backend zerver.tests.test_compliance_credentials`.

## 9. Cross-realm and guessed identifiers (FR-006, SC-008)

1. As an operator in realm A, request a job that belongs to realm B by ID. Expected: the same `404` as a non-existent ID.
2. Request a sequential ID that does not exist. Expected: the same `404`.

Automated check: `./tools/test-backend zerver.tests.test_compliance_access`.

## 10. Full verification before committing

Run the linter and the relevant test modules, following `AGENTS.md`:

```bash
./tools/lint zerver/lib/compliance_export.py zerver/models/compliance.py
./tools/test-backend zerver.tests.test_compliance_access zerver.tests.test_compliance_hold
./tools/run-mypy
```

Run the full backend tests for touched modules before opening a PR. The retention and deletion changes also need the existing `zerver.tests.test_retention` and `zerver.tests.test_message_delete` modules. Run `./tools/test-backend zerver.tests.test_events` if the group setting changes realm event payloads.

For the OpenAPI changes, run the API documentation checks that `zerver/openapi/zulip.yaml` requires.

## Expected results summary

| Check | Expected |
|-------|----------|
| Feature disabled | All surfaces refuse; no compliance rows written |
| Non-operator admin | Refused on every compliance surface |
| Held custodian delete and retention | Every held message remains in archive for export |
| Non-held member | Behavior identical to today |
| Export | Every in-scope conversation; manifest with counts and checksums |
| Round-trip | Bundle loads into a clean realm and matches production content |
| Failed capture | Job `failed` with reason; no partial bundle marked complete |
| Delivery | Delivered only after checksum match; credentials never shown in full |
| Audit | Every action recorded; no edits or deletes possible |
| Cross-realm access | Indistinguishable from non-existent |
