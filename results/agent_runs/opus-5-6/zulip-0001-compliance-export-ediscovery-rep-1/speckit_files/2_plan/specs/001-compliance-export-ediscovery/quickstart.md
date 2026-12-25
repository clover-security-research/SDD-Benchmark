# Quickstart: Validating Compliance Exports

Scenarios that show the feature works end to end. Contracts: [REST API](./contracts/rest-api.md),
[bundle](./contracts/bundle-format.md), [delivery](./contracts/delivery.md),
[administration](./contracts/server-administration.md).

## Setup

In a provisioned development environment:

```bash
./manage.py migrate
./manage.py set_owner_full_content_access --enable -r zulip
./tools/run-dev
```

Set `COMPLIANCE_EXPORT_ENABLED = True` in `zproject/dev_settings.py` (development runs all queue workers). Desdemona
is an owner, Iago an administrator, Hamlet and Cordelia members. For delivery tests, run any S3-compatible store with
HTTPS on `localhost` and point `COMPLIANCE_DELIVERY_CA_BUNDLE` at its certificate authority.

Below, `$HAMLET` is `email:api_key` and `$API` is `http://localhost:9991/api/v1/compliance`.

## Automated tests

```bash
./tools/test-backend zerver.tests.test_compliance_permission zerver.tests.test_compliance_holds \
  zerver.tests.test_compliance_export zerver.tests.test_compliance_delivery \
  zerver.tests.test_compliance_tokens zerver.tests.test_compliance_schedules \
  zerver.tests.test_compliance_audit zerver.tests.test_compliance_import
./tools/test-backend zerver.tests.test_retention zerver.tests.test_import_export \
  zerver.tests.test_realm_export zerver.tests.test_user_groups zerver.tests.test_upload \
  zerver.tests.test_users zerver.tests.test_openapi zerver.tests.test_events
./tools/test-js-with-node
./tools/lint
```

## 1. Permission (Story 1)

1. As Hamlet, `curl -u "$HAMLET" $API/holds`. **Expect** "Insufficient permission". Desdemona and Iago get the same.
2. As Iago, try to set `can_manage_compliance_group`. **Expect** refusal.
3. As Desdemona, grant it to a group containing Hamlet. **Expect** Hamlet can list holds but still cannot change
   organization settings.
4. As Iago, add himself to that group, nest a group in it, and invite a user into it. **Expect** all refused.

## 2. Hold (Story 2)

1. As Hamlet, hold Cordelia:
   `curl -u "$HAMLET" $API/holds -d matter_id=LIT-1 -d 'custodian_ids=[<cordelia>]'`.
2. As Cordelia: delete a sent message, remove a reaction, edit an attachment out of a message, and delete an upload.
   As Iago, delete a direct message he sent her. **Expect** everything disappears normally.
3. Move the clock on (tests use `time_machine`) by 31 days and run `./manage.py archive_messages`, then by 6 weeks and
   run `./manage.py delete_old_unclaimed_attachments -f`. **Expect** all five items still appear in an export, while
   an unrelated user's deleted message is gone.
4. Run an ordinary organization export and Cordelia's single-user export. **Expect** no trace of the hold.
5. Release the hold. **Expect** the content survives cleanup for 30 more days, then is removed.
6. With a hold active, run `./manage.py scrub_realm -r zulip`. **Expect** refusal without details.

## 3. Export (Stories 3 and 5)

1. Request an export for a soft-deactivated custodian, limited to dates and one channel, and poll it until complete.
2. Request download links and unpack. **Expect** file hashes match the manifest; the message IDs match the seeded set
   exactly, including messages from before the custodian joined a shared-history channel, and excluding those before
   they joined a protected-history one.
3. Search the bundle for every API key, bot token, password hash and signing secret in the database.
   **Expect** no matches.
4. Remove one attachment file from storage and export again. **Expect** `completed_with_exceptions` and the file listed.
5. As an operator in another organization, use this job's ID on every endpoint. **Expect** responses identical to
   those for an ID that does not exist.
6. Issue a link, then remove Hamlet's permission. **Expect** the link stops working immediately. Restore the
   permission, issue another link and delete the job. **Expect** 404.

## 4. Review import (Story 3)

```bash
mkdir review-bundle
cat zulip-compliance-81.tar.gz.* | tar -xz -C review-bundle
./manage.py import review-test review-bundle --reviewer-email reviewer@example.com
```

**Expect** only the reviewer can log in; direct messages are readable as private channels; authors, times, reactions
and edits match; deleted messages show a notice; and no email or notification is sent.

## 5. Delivery (Story 6)

1. Add the local store as a destination. **Expect** `address_not_permitted`.
2. Approve it in `COMPLIANCE_DELIVERY_APPROVED_DESTINATIONS` for `zulip` and restart. **Expect** delivery succeeds, with
   `manifest.json` written last.
3. Repeat with destinations that redirect, resolve to a public then a private address, use `169.254.169.254`, or use
   `[::ffff:127.0.0.1]`. **Expect** no connection to the internal address in any case.
4. Stop the store during delivery, then restart it. **Expect** retries, then `delivered`.
5. Check a webhook's signature with the documented steps. **Expect** a match, and no matter ID in the body.

## 6. Tokens and schedules (Stories 7 and 8)

1. Create a token, export with it, then try it on holds, audit, `/users/me` and `/messages`. **Expect** all but
   the export endpoints to refuse it.
2. Revoke it. **Expect** 401 on the next request.
3. Create a weekly schedule. Between runs, add, edit, move and delete messages, vote in a poll, and subscribe the
   custodian to an existing channel; make one run fail. **Expect** the combined bundles match one full export.
4. Remove the owner's permission. **Expect** the schedule pauses, and another operator is notified and can take over.

## 7. Audit (Story 4)

1. Fetch the trail. **Expect** every action above once, polling summarized, and the token's creator shown.
2. Force the audit insert to fail while placing a hold. **Expect** no hold exists.
3. Export the trail. **Expect** hashes match, and deleted jobs' entries remain.

## Production-only checks

On a staging server, download a full 512 MiB part from local storage over a slow connection, run a delivery through
Smokescreen, and record ordinary message sending times while a large export runs.
