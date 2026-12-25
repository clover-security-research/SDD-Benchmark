# Quickstart: Validating the Feature

Scenarios that show the feature works end to end. Request and response details are in [contracts/](./contracts/); models are in [data-model.md](./data-model.md).

## Setup

Requires a provisioned Zulip development environment (`./tools/provision`).

1. In `zproject/dev_settings.py`, the implementation enables the feature, with storage and working directories under `var/`. Development has no `zulip.conf`, so this replaces the server switch.
2. Apply migrations and start the server:

   ```bash
   ./manage.py migrate
   ./tools/run-dev
   ```

3. Enable the organization:

   ```bash
   ./manage.py set_compliance_export_enabled -r zulip --enable
   ```

4. As Desdemona (owner), assign the role to Hamlet under **Organization settings**.

Test users: Desdemona is an owner, Iago an administrator, Hamlet the operator, and Cordelia and Othello custodians.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_compliance_permissions zerver.tests.test_compliance_holds \
    zerver.tests.test_compliance_responsive zerver.tests.test_compliance_exports \
    zerver.tests.test_compliance_delivery zerver.tests.test_compliance_schedules \
    zerver.tests.test_compliance_tokens zerver.tests.test_compliance_audit
./tools/test-backend zerver.transaction_tests.test_compliance_concurrency

# Existing behavior that this feature touches
./tools/test-backend zerver.tests.test_retention zerver.tests.test_delete_unclaimed_attachments \
    zerver.tests.test_import_export zerver.tests.test_realm_export zerver.tests.test_user_groups \
    zerver.tests.test_users zerver.tests.test_realm zerver.tests.test_openapi

./tools/test-js-with-node
./tools/lint
```

## Scenarios

### 1. Role (US1)

| Do | Expect |
|---|---|
| Before assigning the role, list holds as Desdemona | Refused |
| As Iago, set the role, or add himself to a group that holds it | Refused |
| Set the role to the Administrators group as Desdemona | Refused |
| As Hamlet, list holds; then change an organization setting | First works, second is refused |
| Deactivate and reactivate Hamlet as Iago, then list holds as Hamlet | Refused until an owner reassigns the role |

### 2. Holds (US2)

1. As Hamlet, create a hold on Cordelia.
2. Remove content in each way: delete a message Cordelia sent and one she received, edit out an attachment, delete an upload, remove a reaction, move a message to a channel she cannot access, and delete her account.
3. Advance time past the recovery period and run `./manage.py archive_messages` and `./manage.py delete_old_unclaimed_attachments -f`.

**Expect**: a new export contains everything from step 2, with deletions marked and Cordelia's original identity. Messages unrelated to her are gone. An ordinary full export, and everything Iago can see, contain no trace of the hold.

4. Try `./manage.py delete_realm -r zulip`. **Expect**: refused, naming the hold.
5. Release the hold. **Expect**: content is still recoverable for the standard period from the release, then removed.

### 3. Export and import (US3, US4)

1. Export Cordelia and Othello, with private data export turned off for both.
2. Get a download link, download and unpack the bundle, then run `sha256sum -c compliance/SHA256SUMS`.
3. Import it: `./manage.py import compliance-review <unpacked directory>`.

**Expect**: checksums match; imported counts equal the manifest; no account is active; no email or request to an outside service was made.

4. Search the bundle for the API keys and password hashes of all users. **Expect**: none.
5. Remove one attachment file from storage and export again. **Expect**: completed, with a `missing_file` exception.
6. Delete the job. **Expect**: a link issued earlier no longer works.
7. Request the job as an operator in another organization. **Expect**: the same response as for a job that does not exist.

### 4. Delivery (US5)

| Destination | Expect |
|---|---|
| Local S3-compatible service with TLS, address approved | Bundle and manifest arrive; checksum matches |
| The same, not approved | `COMPLIANCE_DESTINATION_NOT_ALLOWED`; no connection |
| `169.254.169.254`, even if approved | Refused |
| Name that resolves to a public address when saved, then to `127.0.0.1` | Delivery fails; no connection |
| Webhook that redirects to an internal address | Delivery fails; redirect not followed |
| Webhook that fails twice, then succeeds | Delivered on the third attempt, with a valid signature each time |

### 5. Audit trail (US6)

Export the trail after the scenarios above. **Expect**: every action is present with actor, matter, scope and outcome; `sha256sum -c SHA256SUMS` passes; and deleting Cordelia's account did not alter her entries.

### 6. Tokens and schedules (US7)

1. Create a token. **Expect**: it can create, view and download exports, and every other compliance or Zulip endpoint refuses it.
2. Poll a job ten times. **Expect**: hidden by default, shown as one summarized entry with `include_routine`.
3. Create a weekly schedule, make its second run fail, and before the third edit an old message, remove a reaction and delete a message. **Expect**: the third run contains all three changes and everything from the failed period.
4. Remove Hamlet's role. **Expect**: the token stops at once, the next run pauses the schedule, and remaining operators get an email.

### 7. Hold and cleanup at the same time

Covered by `test_compliance_concurrency`, because it needs two database connections. It pauses a purge mid-batch, creates a hold, and confirms that the hold waits and nothing it covers is removed after confirmation.

## Before release

- Run a preservation and export test on production-scale data. The performance goals in the plan are targets and have not been measured.
- Test storage delivery against at least AWS S3 and MinIO, since S3-compatible services differ on checksums and encryption.
- Test downloads and local storage on a production-style install, since nginx is not used in development.
