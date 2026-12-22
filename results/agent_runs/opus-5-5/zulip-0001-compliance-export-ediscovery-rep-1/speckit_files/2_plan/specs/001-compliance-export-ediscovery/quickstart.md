# Quickstart & Validation Guide: Compliance Export & eDiscovery

**Feature**: `001-compliance-export-ediscovery` | Contracts: [rest-api.md](contracts/rest-api.md), [webhook-notice.md](contracts/webhook-notice.md), [bundle-format.md](contracts/bundle-format.md), [server-configuration.md](contracts/server-configuration.md) | Model: [data-model.md](data-model.md)

This guide shows that the feature works from end to end in the Zulip
development environment. It is a validation guide, not an
implementation guide.

## Prerequisites

- A provisioned Zulip dev environment (`./tools/provision`), with the
  `zulip` (dev) realm populated.
- In `zproject/dev_settings.py` (or a local settings override):
  `COMPLIANCE_EXPORTS_ENABLED = True`.
- The `compliance_encryption_key` secret, which `./tools/provision`
  generates in `zproject/dev-secrets.conf`.
- For delivery scenarios, a local MinIO container, and a webhook receiver
  such as a small `python -m http.server`-style script that prints
  headers. The dev environment doesn't run Smokescreen, so dev uses
  `COMPLIANCE_DELIVERY_ALLOW_DEV_LOOPBACK = True` (dev and test only, and
  ignored when `PRODUCTION=True`) so that local receivers work.
- Dev users: `desdemona` (owner), `iago` (admin), `hamlet` (member, to
  become the operator), `cordelia` and `othello` (custodians), and
  `polonius` (guest).

```bash
./tools/run-dev
# API calls below use: curl -u EMAIL:KEY http://zulip.zulipdev.com:9991/api/v1/...
# Fetch API keys from /devtools or `./manage.py print_initial_password`.
```

## Automated test suites (main gate)

```bash
./tools/lint zerver/models/compliance.py zerver/lib/compliance/ zerver/actions/compliance.py zerver/views/compliance.py
./tools/test-backend zerver.tests.test_compliance_permission \
                     zerver.tests.test_compliance_holds \
                     zerver.tests.test_compliance_preservation \
                     zerver.tests.test_compliance_export \
                     zerver.tests.test_compliance_delivery \
                     zerver.tests.test_compliance_credentials \
                     zerver.tests.test_compliance_audit \
                     zerver.tests.test_compliance_schedules
./tools/test-backend zerver.tests.test_retention zerver.tests.test_attachments \
                     zerver.tests.test_import_export zerver.tests.test_realm \
                     zerver.tests.test_users zerver.tests.test_openapi
./tools/test-js-with-node
./tools/test-backend --coverage   # the new modules must reach 100% coverage, as zerver code does
```

Expected result: all tests pass, and coverage of the new files is
complete.

## Scenario 1: Owner designates an operator (US1)

1. As `hamlet`, call `GET /compliance/holds`. **Expected**: `403` "Insufficient permission".
2. As `iago` (admin), call `PATCH /realm can_manage_compliance_group={"direct_members":[hamlet_id],"direct_subgroups":[]}`.
   **Expected**: `OrganizationOwnerRequiredError`.
3. As `desdemona`, make the same call. **Expected**: success. A
   `COMPLIANCE_PERMISSION_GRANTED` entry exists with `acting_user=desdemona`.
4. Try setting the value to a named group ID, to a subgroup, to
   `polonius` (guest), or to a bot. **Expected**: each one is rejected.
5. As `hamlet`, call `GET /compliance/holds`. **Expected**: success.
   `PATCH /realm` with any setting, or `PATCH /users/{id}`. **Expected**:
   refused, just as before he was granted access.
6. As `desdemona` (not an operator herself), call `GET /compliance/holds`.
   **Expected**: `403` (FR-006).
7. In the web app, open Organization settings → Organization permissions.
   **Expected**: owners see an editable "Who can manage compliance holds
   and exports" widget that accepts users only, and members see it
   read-only. Check light and dark themes and a narrow width with the
   `visual-test` skill.

## Scenario 2: Hold preserves deleted and expired content (US2)

1. As `hamlet`, call `POST /compliance/holds matter_id=LIT-1 custodian_ids=[cordelia_id]`.
2. As `cordelia`, send a DM to `othello` and a message to `#Verona`, then
   delete both through the UI. **Expected**: both disappear for everyone.
3. Set a realm retention policy and let it run on a message `cordelia`
   sent earlier, then simulate the vacuum delay passing:
   ```bash
   ./manage.py shell -c "from zerver.lib.retention import archive_messages, clean_archived_data; archive_messages()"
   # advance time in a test, or set ARCHIVED_DATA_VACUUMING_DELAY_DAYS=0 for this check
   ./manage.py shell -c "from zerver.lib.retention import clean_archived_data; clean_archived_data()"
   ```
   **Expected**: the held `ArchivedMessage` rows still exist, under an
   `ArchiveTransaction` with `protect_from_deletion=True` and the
   original timestamp. Messages from other users that are not held are
   gone.
4. Run `./manage.py delete_user cordelia@zulip.com`. **Expected**: it is
   refused with the preservation message, and a
   `SCRUB_BLOCKED_BY_LEGAL_HOLD` audit entry is written.
5. As `cordelia`, compare the `/register` response with and without the
   hold. **Expected**: identical, and no events were received when the
   hold was created (FR-014).
6. Run `POST /compliance/holds/{id}/release`, then `clean_archived_data()`.
   **Expected**: preserved rows whose original timestamp is past the
   vacuum delay are removed in that run, not earlier.
7. Repeat with two holds on `cordelia` and release one. **Expected**:
   the content is still preserved.

## Scenario 3: Scoped, complete export (US3)

1. Seed `cordelia` with: a private channel message, a group DM, a 1:1
   DM, an edited message that was moved to a new topic, a message with
   reactions, a message with an attachment, and a message deleted under
   the hold. Set `allow_private_data_export=False` for her.
2. Delete one attachment file from `LOCAL_UPLOADS_DIR` to create an
   exception.
3. Call `POST /compliance/exports matter_id=LIT-1 custodian_ids=[cordelia_id]`.
   Poll `GET /compliance/exports/{id}` until it finishes.
   **Expected**: `status=completed_with_exceptions` and
   `exception_count=1`.
4. Call `POST /compliance/exports/{id}/download_url`, then download with
   `curl` within 15 minutes. **Expected**: a `.tar.gz` whose layout
   matches [bundle-format.md](contracts/bundle-format.md). The
   checksums in `manifest.files` match. The deleted message appears in
   `message_status.jsonl` with `status=deleted`. Edit history includes
   the topic move. The missing attachment is listed in `exceptions`.
5. Grep the extracted bundle for `cordelia`'s API key, the password
   hash, and a TOTP seed (set these beforehand). **Expected**: no
   matches (FR-025).
6. Use the same URL after 16 minutes. **Expected**: `403`.
7. Repeat the export with `channel_ids=[verona_id]` and
   `include_direct_messages=false`, and with a date range.
   **Expected**: only the matching messages, and the date endpoints are
   inclusive.
8. Import the bundle into a fresh dev realm with
   `./manage.py import --compliance-review review /tmp/bundle`. Set a
   password on the imported `cordelia` and log in. **Expected**: the
   conversations are browsable. Logging in with the original password or
   API key fails. Check the dev email log (`/emails`): no email was sent
   to the original addresses.

## Scenario 4: Audit trail (US4)

1. Perform every action from FR-040, once with a session and once with a
   compliance credential.
2. Call `GET /compliance/audit_log?start=…&end=…&format=jsonl`.
   **Expected**: one entry per action, each with every FR-041 field, and
   `credential_type` and `credential_id` set correctly. An
   `AUDIT_LOG_EXPORTED` entry exists for this request.
3. Confirm there's no API for editing or deleting entries. In
   `./manage.py dbshell`, an `UPDATE zerver_complianceauditlog ...`
   statement fails because of the trigger.

## Scenario 5: Delivery (US5)

1. Create an S3 destination pointing at the local MinIO, and a webhook
   destination pointing at the local receiver. Record the
   `signing_secret` that is returned.
2. Run an export with each destination. **Expected**: the bundle and
   `manifest.json` appear in MinIO with a matching checksum. The webhook
   receiver gets a body that matches
   [webhook-notice.md](contracts/webhook-notice.md), and its HMAC checks
   out with the secret. The body has no bundle URL that works without
   authentication.
3. Point the webhook at `https://169.254.169.254/` and at
   `https://127.0.0.1/`, with the dev loopback exception off.
   **Expected**: `"Destination address is not allowed."` both when
   saving and when delivering.
4. Stop MinIO and run an export. **Expected**: the delivery retries with
   backoff (shown by `attempt_count` and `next_attempt_at`). In a test
   that fakes time past 24 hours, it ends `failed`, the reason is
   visible, and the bundle can still be downloaded.
5. Call `GET /compliance/destinations/{id}`. **Expected**: no secrets,
   only `has_credentials: true`. Grep the server logs and the audit log
   for the MinIO secret key. **Expected**: no matches.

## Scenario 6: Credentials and schedules (US6)

1. As `hamlet`, call `POST /compliance/credentials name=gov-platform`.
   **Expected**: the secret appears once, and a later `GET` doesn't show
   it.
2. Use the credential (`curl -u hamlet@zulip.com:zulipcompliance_…`) on
   `/compliance/exports`. **Expected**: works. On `/messages`, `/users`,
   `/register`, and `PATCH /settings`. **Expected**: refused.
3. As `desdemona`, call `GET /compliance/credentials`. **Expected**: the
   credential is listed with its creator and last-used time. She can
   revoke it.
4. Call `POST /compliance/schedules cadence=weekly ...`, then run
   `./manage.py process_compliance_exports` with time moved past
   `next_run_at`. **Expected**: a job is created whose
   `incremental_since` equals the previous successful run's
   `snapshot_time`. Make one run fail, and confirm the next run still
   uses the older watermark.
5. Remove `hamlet` from the compliance permission. **Expected**: his
   credential stops working immediately and is revoked with reason
   `CREATOR_LOST_PERMISSION`. His schedule becomes `suspended` at its
   next due time. Another operator can resume it.

## Scenario 7: Feature disabled after use (FR-017)

Set `COMPLIANCE_EXPORTS_ENABLED = False` and restart. **Expected**: every
`/compliance/*` endpoint returns the "not enabled" error. The realm
setting is hidden. Running `clean_archived_data()` still preserves held
content.

## Performance check (SC-004)

Use `./manage.py populate_db` with extra message volume, or a dedicated
fixture script, to create about 500,000 messages across 5 custodians
over one year. Time one export plus S3 delivery. **Expected**: under 2
hours on hardware similar to production. Record the timing in the PR
description.
