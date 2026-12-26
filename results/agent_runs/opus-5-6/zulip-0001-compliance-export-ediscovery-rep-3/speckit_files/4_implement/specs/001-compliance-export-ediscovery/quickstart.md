# Quickstart: Validating Compliance Export & eDiscovery

Scenarios that prove the feature works end to end. Request and response details are in [contracts/](./contracts/), and entities in [data-model.md](./data-model.md).

## Setup

```bash
./tools/provision
./manage.py migrate
# In zproject/dev_settings.py: COMPLIANCE_EXPORT_ENABLED = True and COMPLIANCE_EXPORT_DIR set
./manage.py set_compliance_export -r zulip --enable
./tools/run-dev        # also starts both compliance daemons
```

Development users: Desdemona (owner), Iago (administrator), Cordelia (operator), Hamlet and Othello (custodians).

## Automated checks

```bash
./tools/test-backend zerver.tests.test_compliance_permission
./tools/test-backend zerver.tests.test_compliance_holds
./tools/test-backend zerver.tests.test_compliance_export
./tools/test-backend zerver.tests.test_compliance_delivery
./tools/test-backend zerver.tests.test_compliance_audit
./tools/test-backend zerver.tests.test_compliance_schedules
# Existing behavior that must not change
./tools/test-backend zerver.tests.test_retention zerver.tests.test_import_export \
  zerver.tests.test_upload zerver.tests.test_users zerver.tests.test_openapi
./tools/test-js-with-node
./tools/lint
```

## Scenario 1: Role (US1)

1. As Iago, set `can_manage_compliance_group` to Cordelia. **Expect** refusal.
2. As Desdemona, set it to a named group, a guest, then a bot. **Expect** three refusals.
3. As Desdemona, set it to Cordelia. **Expect** success, and notices to all owners and to Cordelia.
4. As Desdemona, list holds. **Expect** `COMPLIANCE_PERMISSION_REQUIRED`.
5. Deactivate then reactivate Cordelia as Iago. **Expect** she no longer has the role, and her tokens stay revoked.
6. Disable compliance and repeat step 3. **Expect** `COMPLIANCE_NOT_ENABLED`.

## Scenario 2: Hold (US2)

1. Take a full organization export as a baseline. As Cordelia, place a hold on Hamlet and Othello.
2. Remove content by every route: delete a message, delete a topic, delete an uploaded file, edit a message to drop a file, remove a reaction, move a message to a private channel Hamlet is not in, archive a channel, and delete Othello's account with his messages.
3. Set a 30-day retention policy, advance the clock 90 days, and run `archive_messages` and `delete_old_unclaimed_attachments -f`.
4. **Expect** all of it in an export of the two custodians, and unheld content from the same batches gone from the database.
5. Compare Hamlet's, Iago's and Desdemona's API responses, events and exports with those of a control organization without a hold. **Expect** no difference. Check that `UserActivity` contains no compliance entries.
6. Release the hold. After 29 days content is still there; after 31 days and a cleanup run it is gone.

**Race check**: start a destructive transaction, place a hold from a second connection, then commit. **Expect** the hold to wait, and the content to be either already destroyed before confirmation or preserved.

## Scenario 3: Export (US3)

1. Export Hamlet for a date range with no channel set. Compare message IDs with an independently computed list. **Expect** an exact match, including messages received while soft-deactivated.
2. Repeat with one channel set. **Expect** direct messages still included and the manifest saying so.
3. Remove one stored file and export again. **Expect** `completed_with_exceptions`, naming the file.
4. Kill the export daemon halfway. **Expect** no downloadable bundle, then an automatic restart and correct result.
5. Search the unpacked bundle for every API key, bot token, password hash and destination secret in the database. **Expect** none.
6. Import into an empty server:

   ```bash
   ./manage.py import review-org /path/to/unpacked-bundle
   ./manage.py create_user -r review-org reviewer@example.com "Reviewer"
   ./manage.py change_user_role -r review-org reviewer@example.com owner
   ```

   **Expect** no outgoing email, no usable account except the reviewer's, and correct senders, times, reactions, edits and files.
7. Request the job from another organization. **Expect** a response identical to one for an ID that does not exist.

## Scenario 4: Delivery (US4)

1. Deliver to a local S3-compatible server whose address is approved. **Expect** the uploaded file's SHA-256 to match the job.
2. Save destinations that point to `127.0.0.1`, `169.254.169.254`, `[::ffff:10.0.0.1]`, `[64:ff9b::a9fe:a9fe]`, and a name that resolves to a public address when saved and a private one at delivery. **Expect** `destination_not_allowed` each time and no connection. Approving the first two must not help.
3. Return a redirect, an expired certificate, and a `503` followed by success. **Expect** refusal, refusal, then delivery after a retry.
4. Break the connection in mid-upload. **Expect** no object at the final key and no "delivered" status.
5. Verify the webhook signature with the documented method. Open `fetch_url` without a token. **Expect** refusal.

## Scenario 5: Audit trail (US5)

1. After scenarios 1 to 4, export the trail and compare it with the list of actions performed, including refusals. **Expect** each exactly once.
2. Run the verification script. **Expect** success. Change one character, remove a line, and cut the end. **Expect** three failures.
3. Make audit inserts fail, then place a hold. **Expect** an error and no hold.

## Scenario 6: Automation (US6)

1. Create a token. Create, check and download an export with it. **Expect** success.
2. Use it on every other URL in `zproject/urls.py`. **Expect** refusal from all.
3. Run a weekly incremental schedule for four periods. In each, edit, delete, move and react to earlier messages. Make the second run fail. **Expect** the combined bundles to contain every message and change.
4. Revoke the role. **Expect** the token refused, the schedule paused, and other operators notified. Take it over as another operator. **Expect** the next run to cover the gap.

## Scale (SC-009)

Export 250,000 messages with 5,000 attachments on a production-like server. **Expect** completion within 4 hours. Watch message send latency during the run. **Expect** no visible change.

## Results

Measured on a development machine on 2026-12-26:

| Check | Result |
|---|---|
| SC-007: hold and scoped export, using the commands in `api_docs/compliance-exports.md` | All commands work as documented, and take about 1 second each. The remaining time is what the operator needs to read and type. |
| SC-009: 333,025 messages and 5,000 attachments of 100 KB, with 250,000 other messages in the database | 88 seconds. The first run of an incremental schedule with the same scope took 131 seconds, and a second one with 300 changes 55 seconds. |

All queries on messages use an index. Message send latency on a production server, with real network storage, still needs to be observed during a pilot.

Scenarios 1 to 6 are covered by the automated checks above, except that the daemon is interrupted using exceptions and expired leases rather than by killing a process.
