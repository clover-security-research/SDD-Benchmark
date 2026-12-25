# Quickstart: validating Compliance Export & eDiscovery

How to prove the feature works once it is implemented. This is a validation
guide, not an implementation guide. Request and response shapes are in
[contracts/rest-api.md](./contracts/rest-api.md); entities are in
[data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`).
- In `zproject/dev_settings.py` or a local override:
  `COMPLIANCE_EXPORT_ENABLED = True`.
- The development database's default users: Desdemona (owner), Iago
  (administrator), Hamlet, Othello, Cordelia (members), Polonius (guest).
- For manual delivery checks: an S3-compatible test store and an HTTPS
  request catcher reachable from the machine. The development server does
  not use the outgoing proxy, so proxy enforcement is validated by the
  automated tests and on a production-like install, not here.

## Automated validation

Run from the repository root:

```bash
./tools/lint
./tools/test-backend zerver.tests.test_compliance_role \
    zerver.tests.test_compliance_holds \
    zerver.tests.test_compliance_export \
    zerver.tests.test_compliance_jobs \
    zerver.tests.test_compliance_delivery \
    zerver.tests.test_compliance_tokens \
    zerver.tests.test_compliance_audit
./tools/test-backend zerver.tests.test_retention zerver.tests.test_attachments \
    zerver.tests.test_import_export zerver.tests.test_realm_export \
    zerver.tests.test_realm zerver.tests.test_openapi zerver.tests.test_audit_log
./tools/test-js-with-node
./tools/test-migrations
```

Expected: all pass, and backend coverage stays complete for the new files.
The second `test-backend` line is the regression set for the code this
feature changes.

What the new test modules must demonstrate, by user story:

| Module | Must show |
|---|---|
| `test_compliance_role` | Default is nobody; owner can set it, administrator cannot; named groups, subgroups, guests, and bots are rejected as values; an operator is refused on administrator endpoints; every compliance endpoint refuses when the server setting is off |
| `test_compliance_export` | Private channel and direct messages of non-consenting custodians are included; date range and channel set bound the result exactly; an unrelated private channel in the channel set contributes nothing and is reported; no forbidden field name anywhere in the bundle; non-custodians are stubs; the bundle imports into a fresh realm and the conversations are readable |
| `test_compliance_jobs` | Status transitions; another organization's job id behaves like a missing id for read, download, and delete; download link works once issued, fails after 5 minutes, after deletion, after expiry, and on another organization's host; a failed job offers no bundle; concurrency and daily limits |
| `test_compliance_holds` | Under hold: user deletion, moderator deletion, retention expiry, edit, attachment removal, deactivation with message deletion, and user deletion all leave the content exportable after the vacuum runs; without a hold: the vacuum deletes exactly what it deletes today; two holds, one released, still preserved; after the last release the vacuum removes it; API responses and events for the custodian are identical with and without a hold |
| `test_compliance_delivery` | Bucket push and signed notice succeed against mocks; non-HTTPS, loopback, link-local, private, and metadata addresses are rejected at save and at delivery; a redirect is not followed; temporary failures retry on the documented schedule and stop; failure text is a category only; credentials never appear in any response, audit row, or log line; a schedule's runs cover consecutive windows; a schedule suspends when its owner loses the role and resumes on take-over |
| `test_compliance_tokens` | Value shown once; works on the five job operations; rejected on every other URL pattern in `zproject/urls.py`; stops working on revocation, expiry, role loss, and deactivation; listed for operators and owners without its value |
| `test_compliance_audit` | One record per action with actor, time, matter, scope, and destination; token actions attributed to the minter and marked with the token; polling writes nothing; refused create and download are recorded; records survive deletion of the job, hold, schedule, and token; non-operators who are not owners are refused |

## Manual walkthrough

Start the server with `./tools/run-dev`. The examples use `curl` against
`http://zulip.zulipdev.com:9991/api/v1`, with each user's email and API key
(`./manage.py print_initial_password <email>` then fetch a key, or copy it
from the web app's settings).

### 1. Role (User Story 1)

1. As Iago, `GET /compliance/exports`. Expect an error with code
   `COMPLIANCE_OPERATOR_REQUIRED`.
2. As Iago, `PATCH /realm` with `can_manage_compliance_group` naming Hamlet.
   Expect the owner-required error.
3. As Desdemona, the same request. Expect success. In the web app,
   Organization settings → Organization permissions shows Hamlet in the new
   setting.
4. As Hamlet, `GET /compliance/exports`. Expect `{"exports": []}`.
5. As Hamlet, `PATCH /realm` with any other setting. Expect refusal.

### 2. Export and download (User Story 2)

1. As Othello and Cordelia, exchange a few direct messages and post in a
   private channel Hamlet is not in.
2. As Hamlet, `POST /compliance/exports` with Othello's and Cordelia's ids.
   Note the returned `id`.
3. Poll `GET /compliance/exports/{id}` until `status` is `completed`. The
   `result` counts should match what was sent.
4. `POST /compliance/exports/{id}/download`, then fetch the returned `url`
   within 5 minutes. Expect a `.tar.gz`.
5. Unpack it. Confirm the private channel and direct messages are present,
   and that `grep -ri -E '"(api_key|password)"'` over the JSON files finds
   nothing.
6. Wait 5 minutes and fetch the same `url` again. Expect `404`.
7. Import it: `./manage.py import compliance-check <unpacked directory>`,
   then open `http://compliance-check.zulipdev.com:9991` and read the
   conversations.
8. `DELETE /compliance/exports/{id}`; request a download again. Expect the
   "no bundle" error. `GET /compliance/audit_log` still shows the creation,
   link issue, and deletion.

### 3. Hold (User Story 3)

1. As Hamlet, `POST /compliance/holds` with a matter reference and Othello's
   id.
2. As Othello, delete one of his messages in the web app. It disappears as
   usual.
3. In `./manage.py shell`, age the archive and run the vacuum:
   set `timestamp` on the new `ArchiveTransaction` rows to 60 days ago, then
   call `zerver.lib.retention.clean_archived_data()`.
4. As Hamlet, export Othello again. The deleted message is in the bundle and
   its id is in `compliance_manifest.json` under `deleted_message_ids`.
5. As Othello, confirm nothing in the web app or in `POST /register` mentions
   a hold.
6. As Hamlet, `POST /compliance/holds/{id}/release`. Run
   `./manage.py process_compliance_exports`, then the vacuum again. A new
   export of Othello no longer contains the deleted message.

### 4. Delivery (User Story 4)

1. `POST /compliance/exports` with a `delivery` object of type `notice`
   pointing at the request catcher. Save `delivery_signing_secret`. When the
   job completes, the catcher shows one POST; verify the signature as in
   [contracts/completion-notice.md](./contracts/completion-notice.md), and
   confirm the body has no link that works without credentials.
2. `POST /compliance/exports` with type `s3` pointing at the test store.
   Expect `status` `delivered` and the object in the bucket.
3. `POST /compliance/exports` with `delivery.url` set to
   `https://127.0.0.1/`, `https://169.254.169.254/`, and `http://example.com/`.
   Expect `COMPLIANCE_DESTINATION_NOT_ALLOWED` each time and no new job.
4. `GET /compliance/exports/{id}` for the delivered jobs: `destination` shows
   address and bucket, never keys.
5. Create an export with `"schedule": {"frequency_days": 1}`. In the shell,
   set the schedule's `next_run_at` to the past and run
   `./manage.py process_compliance_exports`. Expect a new job whose date
   range starts where the previous run ended.
6. As Desdemona, remove Hamlet from the role; run the command again with
   `next_run_at` in the past. Expect no new job and the schedule `suspended`.

### 5. Token (User Story 6) and audit trail (User Story 5)

1. With Hamlet back in the role, `POST /compliance/tokens`. Save `token`.
2. `curl -H "Authorization: Bearer <token>" …/compliance/exports`. Expect
   the job list.
3. With the same header, `GET /messages`, `POST /compliance/holds`, and
   `POST /compliance/tokens`. Expect `401` each time.
4. Poll a job's status ten times with the token, then create and delete an
   export with it.
5. As Desdemona, `GET /compliance/audit_log`. Expect one record each for the
   token's create and delete, marked with `compliance_token_id` and
   attributed to Hamlet, and none for the polls.
6. As Desdemona, `DELETE /compliance/tokens/{id}`. Repeat step 2. Expect
   `401`.
7. As Iago, `GET /compliance/audit_log`. Expect refusal.

## Production-like checks

On a test install with Smokescreen running (the default):

- A notice URL whose DNS name resolves to a private address is rejected when
  saved, and a job whose destination starts resolving to a private address
  after being saved ends as `delivery_failed` with category `not_allowed`,
  with no connection in the internal service's logs.
- Adding the address to `[http_proxy] allow_addresses` and running
  `zulip-puppet-apply` makes the same destination work.
- `/var/log/zulip/` contains no access keys, signing secrets, token values,
  or download URLs after running the walkthrough.
