# Quickstart: Compliance Export & eDiscovery validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contract**: [contracts/compliance-api.md](./contracts/compliance-api.md)

This guide lists the runnable checks that show the feature works end to end. It does not repeat the design; see the linked documents. Commands run from the repository root unless noted.

## Prerequisites

- A provisioned development environment: `./tools/provision` has been run, and the test database works.
- For delivery checks: a local S3-compatible store (for example MinIO) reachable over HTTPS with a dev certificate, and a local HTTPS webhook receiver. These are needed only for scenarios 7–8.
- `COMPLIANCE_EXPORT_ENABLED = True` in the dev settings (default is `False`).

## Setup commands

```bash
./tools/provision
./tools/run-dev
```

Seed a realm with one custodian who has messages in a public channel, a private channel, and a DM, and who has **not** set `allow_private_data_export`. Create:
- one owner (not in the compliance group),
- one administrator (not in the compliance group),
- one regular member in the compliance group (`can_manage_compliance_group`).

## Validation scenarios

Each scenario lists the spec requirements it proves.

### 1. Role separation (FR-001 to FR-006; spec US1)

- As the owner, grant the group to the regular member.
- As the regular member: create a hold (allowed); attempt to change a realm setting, add a user, or create a channel (each refused, nothing changed).
- As the owner and as the administrator, not in the group: attempt a hold and an export (each refused).
- Revoke membership; the former operator's next request is refused.

Tests: `./tools/test-backend zerver.tests.test_compliance_permissions`

### 2. Hold preserves deleted content (FR-007, FR-008, FR-009; SC-005)

- Place a hold on the custodian.
- As the custodian, delete one of their messages in a public channel.
- Confirm the message is still returned by the export builder (scenario 4), and that the custodian's own message view behaves as before (the message is absent from their view).
- Confirm no endpoint returned to the custodian mentions the hold (FR-010).

Tests: `./tools/test-backend zerver.tests.test_compliance_holds`

### 3. Retention cannot expire held content (FR-008; SC-005)

- Set a realm `message_retention_days` short enough that the custodian's old messages are expired.
- Run `./manage.py archive_messages` (the existing command) and confirm held messages remain in `zerver_message`.
- Release the hold; run again; confirm the messages are then archived under normal rules (FR-013).

Tests: `./tools/test-backend zerver.tests.test_retention` (held-message cases added there)

### 4. Complete scoped export (FR-015 to FR-021; SC-002, SC-003)

- Create a job for the custodian with no channel filter.
- Confirm the job reaches `completed` and the bundle contains public, private, and DM content, including content from the consent-less custodian (FR-018).
- Create a second job with `date_from` and `date_to` set to the first and last day of a range that contains known messages; confirm both boundary days are included and days just outside are not (FR-019).
- Create a third job with `channel_ids` set; confirm channel messages are limited and DMs remain, and that the manifest contains the channel scope statement (FR-017).

Tests: `./tools/test-backend zerver.tests.test_compliance_export`

### 5. Load into a clean organization (FR-022; SC-003)

- Decrypt the bundle with the dev key (`./tools/compliance-bundle-decrypt`, added in tasks).
- Import it into a fresh dev realm with the existing import path (`zerver/lib/import_realm.py`).
- Confirm messages, senders, timestamps, edits, reactions and attachments match the source for the sampled messages.

This step also settles spike S-3 in `research.md`.

### 6. Manifest, counts and fingerprint (FR-023, FR-025; spec US3-7, US3-8)

- View the job's manifest.
- Confirm: export start time, scope, per-custodian and per-channel counts, and fingerprint.
- Recompute the SHA-256 of the plaintext tar stream with the decrypt tool and confirm it matches the manifest.
- Add a custodian with no messages in range; confirm they appear in the manifest with `messages: 0`.

### 7. Delivery to S3 and webhook (FR-032 to FR-038; SC-007)

- Create an S3 destination (HTTPS endpoint) and a webhook destination (HTTPS URL).
- Run an export with each. Confirm the bundle arrives in the bucket, the webhook receives a notice with the job ID and fetch link, and both outcomes are recorded.
- Save an `http://` endpoint or URL; confirm it is refused (FR-035).
- Read back the destination; confirm credentials are not present (FR-036).
- Point a destination at an unreachable host; confirm retries with increasing waits and final `delivery_failed` with a reason, and that the export status is still `completed` (FR-037, FR-038).

Tests: `./tools/test-backend zerver.tests.test_compliance_delivery`

### 8. Scheduled incremental export (FR-039, FR-040)

- Create a weekly schedule. Run `./manage.py run_compliance_schedules` (added in tasks) with a forced clock.
- Confirm the second successful run covers only the period after the first run's end, and that the manifest states it.
- Turn the feature switch off; confirm scheduled runs do nothing and the schedule still exists (FR-040).

### 9. Audit trail (FR-041 to FR-046; SC-001)

- Perform one of each: place hold, release hold, create export, deliver export, download bundle, delete bundle.
- As an auditor, request `GET /json/compliance/audit` for the date range. Confirm one record per action, with actor, matter, scope, destination (no credentials) and time.
- Attempt to modify or delete a record directly in the database; confirm the trigger refuses it.
- Delete the operator's account; confirm their records remain (FR-045).

Tests: `./tools/test-backend zerver.tests.test_compliance_audit`

### 10. Compliance-export token (FR-047 to FR-050; spec US6)

- Mint a token; confirm it is shown once and the list shows only the prefix.
- Use it to create and check an export (allowed).
- Use it on an administrative endpoint, such as changing realm settings (refused).
- Revoke it; confirm the next request is refused (FR-049).
- Poll the status endpoint repeatedly; confirm those routine calls are excluded from `GET /json/compliance/audit` by default, and included with `include_routine=true`.

Tests: `./tools/test-backend zerver.tests.test_compliance_token`

### 11. Failure is never silent (FR-024; SC-004)

- Inject a failure during export (for example, an unreadable attachment file in the fixture).
- Confirm the job becomes `partial` or `failed` with a reason, and no bundle is shown as `completed`.
- Confirm the job's `status` is never `completed` when the completeness check fails.

Tests: `./tools/test-backend zerver.tests.test_compliance_export`

### 12. Feature switch (FR-006; spec US1-5)

- Turn `COMPLIANCE_EXPORT_ENABLED` off.
- Confirm every compliance endpoint refuses and that existing holds, jobs, destinations and audit records still exist (query the database).

## Quality gates before review

```bash
./tools/lint <changed files>
./tools/test-backend zerver.tests.test_compliance_holds zerver.tests.test_compliance_export \
  zerver.tests.test_compliance_delivery zerver.tests.test_compliance_audit \
  zerver.tests.test_compliance_token zerver.tests.test_compliance_permissions \
  zerver.tests.test_retention zerver.tests.test_openapi
./tools/test-js-with-node    # if web app files changed
```

For web app changes, follow `.claude/rules/ui-testing.md` and the visual-test skill before review.
