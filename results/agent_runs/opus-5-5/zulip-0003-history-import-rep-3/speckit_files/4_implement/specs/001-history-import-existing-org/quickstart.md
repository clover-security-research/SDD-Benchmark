# Quickstart: Validating History Import End to End

**Feature**: `001-history-import-existing-org` | **Plan**: [plan.md](./plan.md)

This guide shows how to prove the feature works in the Zulip development
environment. It describes **validation scenarios**. Implementation details
belong in `tasks.md`. API shapes are in [contracts/rest-api.md](./contracts/rest-api.md),
and states and JSON shapes in [data-model.md](./data-model.md).

## 0. Prerequisites

- Provisioned dev environment (`./tools/provision`). Run commands inside the
  Vagrant or Docker container if you use one.
- `HISTORY_IMPORT_ENABLED = True` in `zproject/dev_settings.py`, which the
  implementation sets.
- `zulip-secrets.conf` contains `history_import_encryption_key`. Re-run
  `./tools/provision`, or `scripts/setup/generate_secrets.py --development`,
  after pulling.
- Test archives: zip the existing fixture directories
  (`zerver/tests/fixtures/slack_fixtures/`, `mattermost_fixtures/`,
  `microsoft_teams_fixtures/`), or use the `zerver/tests/fixtures/history_import/`
  zips the implementation adds. For link-based scenarios, serve a zip over
  https with a pre-signed-style query string. For example, upload it to a dev
  S3 bucket, or run a local range-capable https server and add its address to
  the dev proxy allowlist.

## 1. Automated checks (must pass before manual validation)

```bash
./tools/lint zerver/lib/history_import zerver/views/history_imports.py zerver/worker/history_import.py web/src/settings_history_imports.ts
./tools/test-backend zerver.tests.test_history_import_permissions \
    zerver.tests.test_history_import_api zerver.tests.test_history_import_preview \
    zerver.tests.test_history_import_http zerver.tests.test_history_import_run \
    zerver.tests.test_history_import_scheduler
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer \
    zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export   # converters unchanged by default
./tools/test-backend zerver.tests.test_events zerver.tests.test_realm zerver.tests.test_openapi
./tools/test-backend --coverage zerver.tests.test_history_import_run   # no new uncovered lines
./tools/test-js-with-node
```

**Expected**: All tests pass, and `zerver/lib/history_import/*` keeps full
backend coverage.

## 2. Start the dev server

```bash
./tools/run-dev
```

**Expected**: `run-dev` also starts `deliver_scheduled_history_imports`, and
the queue workers include `history_import`.

## 3. Scenario walkthroughs

Log in as **Iago** (Administrator) and **Desdemona** (Owner) in separate
browser profiles. Before starting, note the message ids, channel settings and
user roles in the dev realm (SC-006, SC-008). For example, run
`./manage.py shell` and save `Message.objects.filter(realm=…).count()`, the
`#design`-style channel settings, and `UserProfile` roles and active states.

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| S1 | US8 | As Desdemona, open **Organization permissions**. Set "Who can import history" to a new group "Migration team" containing Hamlet. As Iago, try to change the setting. | The owner's change saves. Iago gets "Must be an organization owner". Hamlet now sees **Import history**. Iago doesn't, since he isn't in the group and isn't an owner. With `HISTORY_IMPORT_ENABLED = False`, the page and setting are hidden, and the API returns `HISTORY_IMPORT_DISABLED`. |
| S2 | US2 | As Hamlet, create a Slack import by upload. Use a fixture zip that contains a channel named like an existing dev channel (for example `Verona`, in a different case), a user whose email matches `othello@zulip.com`, and a private channel `denmark` (public in Zulip). | Hamlet gets a Notification Bot DM "preview is ready" within about 2 minutes. The preview shows `#verona → existing channel #Verona`, `denmark` under name conflicts as `denmark (imported from Slack)`, and correct matched/new/role/volume/date-range numbers. |
| S3 | US2 scenario 4 | Exclude one channel, then submit with "Start at time" set to 5 minutes from now. | Status `awaiting_approval`. Desdemona and the other owners each get the approval-request DM. It doesn't contain an archive link or token. |
| S4 | US3 | As Iago (not an owner), open the approval link and call `POST …/approve` with curl and Iago's API key. Then approve as Desdemona. | Iago's page shows no buttons, and the API returns the owner-required error. After Desdemona approves, the status is `approved` and Hamlet gets the "approved" DM. The run doesn't start before the scheduled time, then starts within about 1 minute after it. |
| S5 | US1, US4, US5, US7 | Watch the import page while the run is in progress. | Phases and counts update live. On completion, Hamlet and the owners get the summary DM, with counts matching the page. |
| S6 | US1 checks | After completion, inspect the realm (UI + `manage.py shell`). | All pre-existing message ids and contents are unchanged. Merged `#Verona` keeps its settings. New channels exist with the source descriptions and privacy. Unthreaded messages are in `imported from Slack`, and thread topics follow the converter rules. Imported messages have their original `date_sent`, `edit_history` is null, and they render normally. Imported messages in pre-existing DMs are chronological among themselves and listed after the pre-existing messages (research R1). No new unread counts or Mentions, and no emails or push notifications: check `/emails/` in dev and the `missedmessage_*` queue logs. The excluded channel and its messages are absent. |
| S7 | US4 | Inspect accounts. | `othello@zulip.com` (matched with different case) keeps its name, avatar and time zone. Its role was raised only if the mapped role is higher. New accounts have no password and got no emails. A deactivated Zulip account stays deactivated. A source-deactivated new person was created deactivated. The audit log shows `USER_CREATED`, `USER_ROLE_CHANGED` and `HISTORY_IMPORT_*` entries. |
| S8 | US5 | Use a fixture whose messages reference a file on the mocked Slack file host, one on an allowed extra host, and one returning 404. | The first two are Zulip uploads owned by the sender, and the messages link to `/user_uploads/…`. The third keeps its original link and is listed in the summary with reason `http_404`. With `responses`-based tests, confirm the `Authorization` header was sent only to `files.slack.com`. |
| S9 | US6 | Create a link-based import for a large zip, served with `Accept-Ranges`. | Preview within minutes. The server log and `IMPORT_TMPFILE_DIRECTORY` show only range reads and no full copy. Update the link to a new signed URL for the same object: approval and schedule stay. Update it to a different zip: the status goes back to `previewing`, and a new submit and approval are required. `http://…` and `https://127.0.0.1/…` (blocked by Smokescreen in production; simulated by proxy rejection in tests) are rejected with clear errors. |
| S10 | US7 scenario 3, FR-036 | During a run with many batches, stop the worker (`kill` the `history_import` worker process), then let supervisor or run-dev restart it. | The run resumes after `progress.last_written_batch`. The final message count equals the source count, with no duplicates: check `Message.objects.filter(realm=…, sending_client=<import client>).values("date_sent", "sender", "content").annotate(n=Count("id")).filter(n__gt=1)` against known duplicates in the source. |
| S11 | Edge cases | Queue three approved imports at once. | At most 2 are `queued`/`running`, and the third waits in order. The preview of a second import of the same workspace warns about the earlier import. |
| S12 | Security | Grep the logs (`var/log/*.log`, `/var/log/zulip` in production) for the Slack token and the signed query string. Check API responses as Iago (not the creator, not an owner). | No matches in the logs. `archive_url` is absent for Iago and present for Hamlet and Desdemona. Credentials never appear. After completion, `encrypted_credentials` is null. |

## 4. Failure scenarios

| Scenario | Expected |
|---|---|
| Archive isn't a valid export (random zip, path-traversal entry, 10× expansion bomb) | Preview fails: status `failed` with a human-readable reason. Creator gets a DM. Nothing is extracted outside `history-import-<id>/`. |
| Link expired at run time | Run fails before writing anything, with a reason saying the link has expired. An owner restarts it after the link is updated. No new approval is needed if the fingerprint is unchanged. |
| Owner declines | Status `declined`. No run. Credentials are wiped. |

## 5. Help center and docs

```bash
./tools/lint starlight_help/src/content/docs/import-history-into-existing-organization.mdx
# Build and view the help center locally, following docs/documentation/helpcenter.md
```

**Expected**: The new article renders. All four `import-from-*` articles link
to it instead of telling readers to email support.

## 6. Visual verification (UI)

Use the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`) on:

- the **Import history** list
- the create modal (all three sources)
- the preview/approval panel (owner vs. creator vs. other manager)
- running progress
- the completed summary, with a long list of failed files

Check light and dark themes, narrow (mobile-width) and wide windows, and a
long-string language such as German. Confirm the layout matches **Export
organization**.
