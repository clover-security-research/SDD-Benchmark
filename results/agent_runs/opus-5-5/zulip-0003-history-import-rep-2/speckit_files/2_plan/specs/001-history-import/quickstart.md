# Quickstart: Validating History Import

**Feature**: `001-history-import` | **Plan**: [plan.md](./plan.md)

This is a validation guide. It lists the runnable checks that show the
feature works end to end, and what each should give. Endpoint and payload
details are in [contracts/](./contracts/). Entities and statuses are in
[data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`). Run
  `./tools/` commands inside Vagrant or Docker if that's what you use.
- In `zproject/dev_settings.py` (or `zproject/custom_dev_settings.py`):
  `HISTORY_IMPORT_ENABLED = True`.
- Test fixtures (added by the implementation):
  - `zerver/tests/fixtures/slack_fixtures/history_import/`
  - `zerver/tests/fixtures/mattermost_fixtures/history_import/`
  - `zerver/tests/fixtures/microsoft_teams_fixtures/history_import/`

  Each is a small export containing:
  - a channel matching an existing dev channel (`design` → `#design`);
  - a new channel (`ops`);
  - a private channel matching a public dev channel (`legal`);
  - a person matching `iago@zulip.com` with different capitalization;
  - a person matching a deactivated dev user;
  - a source-deleted person matching an active user;
  - a person with no match, and a person with no email;
  - one person per source role;
  - a thread, a DM, a group DM, a reaction and a custom emoji;
  - files on the vendor host, a public customer host, an erroring host
    and a private-network host.

## 1. Automated tests (the main validation)

```bash
./tools/test-backend zerver.tests.test_history_import_models \
                     zerver.tests.test_history_import_permissions \
                     zerver.tests.test_history_import_preview \
                     zerver.tests.test_history_import_run \
                     zerver.tests.test_history_import_outgoing \
                     zerver.tests.test_history_import_scheduler \
                     zerver.tests.test_history_import_api
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer \
                     zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export
./tools/test-backend zerver.tests.test_events zerver.tests.test_realm zerver.tests.test_openapi
./tools/test-js-with-node
./tools/lint
```

**Expected**: all pass. `./tools/test-backend --coverage` shows full
coverage for `zerver/lib/history_import/`,
`zerver/actions/history_imports.py`, `zerver/views/history_imports.py` and
`zerver/worker/history_imports.py`.

Tests that must exist, one per security outcome in SC-008, each with its
expected result:

| Scenario | Expected |
|----------|----------|
| Export lists a non-owner as Slack Primary Owner | Resulting role is Administrator. No `ROLE_REALM_OWNER` is assigned. |
| Export marks an active Zulip owner as deleted | The account is still active. |
| Export marks a deactivated Zulip user as active | The account is still deactivated, and their messages are attributed to it. |
| Private source `legal` and public `#legal` | A new private channel `legal (imported)` is created. `#legal` is unchanged. |
| Private `#hr` the creator can't administer | A new channel is created, and nobody is added to `#hr`. |
| Archive's central directory changes after approval | The run ends `failed` with `archive_changed`. Message count is unchanged. |
| File URL resolves to `169.254.169.254` or `10.0.0.5` | The request is refused (the test points the proxy at a stub Smokescreen, or uses a mocked `ProxyError`). The file failure is recorded. |
| File on `files.customer.example` | The request has no `Authorization` header and no token query. |
| `PRODUCTION` with no proxy configured | The system check reports an error, and the import session refuses requests. |
| Each final status | `encrypted_credentials IS NULL` and `archive_url IS NULL`. |

## 2. Manual walk-through in the dev server

```bash
./tools/run-dev
```

1. **Permission setting.** Log in as `desdemona@zulip.com` (owner). Go to
   **Organization settings → Organization permissions**.
   - *Expect*: **Who can import history** is shown, set to Administrators.
   - As `iago@zulip.com` (administrator), the control is read-only.
2. **Create (link mode).** As `iago`, open **Organization settings →
   Import history → Start import**. Choose Slack, enter a test token, and
   paste an https link. In development, use a local https fixture server,
   or mock it with `responses` in a shell.
   - *Expect*: status goes `setup` → `previewing` → `preview_ready`, and
     iago gets a Notification Bot DM saying the preview is ready.
   - A plain-http link is rejected with "Archive links must use https."
3. **Preview** ([data-model.md#preview-document](./data-model.md#preview-document-historyimportpreview)).
   - *Expect*:
     - `design → #design` with a new-subscriber count;
     - `legal` listed as not merged, under the name `legal (imported)`;
     - matched and new counts;
     - role raises listed by name;
     - the counter for conversations with earlier messages (research R1).
4. **Exclude** `random`, then **Submit** with a scheduled time 5 minutes
   from now.
   - *Expect*:
     - the status is `awaiting_approval`;
     - every owner has a DM with the summary and a link;
     - changing the exclusions now fails.
5. **Approve** as `desdemona`.
   - *Expect*: the status is `approved`, and nothing runs before the
     scheduled time.
   - Then run `./manage.py deliver_scheduled_history_imports` once (or
     wait for the loop).
   - *Expect*: `queued` → `running`, and the page shows the phase and
     counts.
6. **Run the worker**:
   `./manage.py process_queue --queue_name=history_imports`.
   - *Expect*:
     - the status is `completed`, and one summary DM was sent to iago and
       each owner;
     - `#ops` exists;
     - history is in `#design` under `imported from Slack`;
     - no unread badge or *Mentions* entry for imported messages;
     - no email in `/emails`.
7. **Resume.** Start another import, kill the worker during `writing`, and
   restart it.
   - *Expect*: it continues, and the message count equals the export's
     count, with no duplicates.
8. **Update link.** On an approved, not-yet-started import, give a link to
   the same archive at a different URL.
   - *Expect*: approval and schedule are kept.
   - With a different archive: the status goes back to `previewing`, and
     owners are notified.
9. **Feature off.** Set `HISTORY_IMPORT_ENABLED = False` and restart.
   - *Expect*: the settings section is gone, the API returns "History
     import is not enabled on this server.", and pending imports don't
     start.

## 3. UI checks

Use the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`) and the
checklist in `.claude/rules/ui-testing.md`. Cover the Import history list,
detail, preview, approval and progress states, in the light and dark
themes, at a narrow width, and with a long channel name.

## 4. Performance checks (SC-002, SC-005)

- **Preview of a link to a large archive**: use a generated 100 GB sparse
  zip served by an https range server.
  - *Expect*: the preview finishes in under 10 minutes, and the bytes
    fetched are on the order of the central directory plus the metadata
    files (they're logged in `progress.counts.bytes_fetched`).
- **1 M message write**: use the synthetic export generator
  (`zerver/tests/fixtures/history_import/generate_large_export.py`,
  development only).
  - *Expect*: the write phase runs at 1,000 messages per batch, and the
    whole run finishes in under 4 hours on reference hardware.
