# Quickstart: validating History Import

**Feature**: `001-history-import` | **Date**: 2026-12-25

How to prove the feature works end to end in the Zulip development environment. Interfaces are described in [contracts/rest-api.md](./contracts/rest-api.md) and [contracts/server-settings.md](./contracts/server-settings.md); entities in [data-model.md](./data-model.md).

## Prerequisites

- A provisioned development environment (`./tools/provision`).
- In `zproject/dev_settings.py` (set by this feature): `HISTORY_IMPORT_ENABLED = True`. `MAX_WEB_DATA_IMPORT_SIZE_MB` is already `1024` there.
- Sample exports: the fixtures under `zerver/tests/fixtures/` used by the existing converter tests, plus the History Import fixtures this feature adds (a small export per source containing matched and unmatched people, higher and lower roles, a source-deactivated person, a channel named like an existing channel in different case, private channels, threads, direct messages, reactions and file references on several kinds of host).
- For manual Slack runs, a Slack bot token with the scopes the existing Slack import documents. Automated tests mock the Slack and Microsoft Graph APIs.

## Automated validation

```bash
./tools/test-backend zerver.tests.test_history_import_outbound \
    zerver.tests.test_history_import_plan \
    zerver.tests.test_history_import_views \
    zerver.tests.test_history_import_run \
    zerver.tests.test_import_export zerver.tests.test_slack_importer \
    zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer
./tools/test-js-with-node
./tools/test-api
./tools/lint
```

Expected: all pass. The existing importer suites prove the new-organization flow is unchanged (FR-053).

## Manual scenarios

Run `./tools/run-dev` and `./manage.py process_history_imports` (the dev server starts it once this feature is in). Sign in to the `zulip` development organization.

### 1. Setup and preview (User Story 1)

1. As Iago (administrator, not an owner), open **Organization settings → Import history**, start an import, choose Slack, enter the token and upload the sample export.
2. Expected: the import appears in the table as previewing, then a Notification Bot message says the preview is ready. The preview lists channels to create, merges with both privacies, matched people by name, new-account counts, each role elevation, people gaining access per merge, and volume. No channel, account or message in the organization has changed.
3. Exclude a channel. Expected: totals update.
4. As Hamlet (member), open `#organization/import-history`. Expected: no such section; API calls to any `/json/history_imports` endpoint, with an existing or a made-up ID, return the same access-denied error.
5. Start another import with an archive link of `http://…`, then `https://localhost/…`, then `https://169.254.169.254/…`. Expected: each is refused at once with a reason, and no request is made (check with a local listener).

### 2. Approval and scheduling (User Story 2)

1. As Iago, choose a start time and submit. Expected: Desdemona (owner) gets a Notification Bot message with the summary and a link; the import is awaiting approval.
2. As Iago, call the approve endpoint. Expected: refused.
3. As Desdemona, open the link. Expected: the full preview with Approve and Decline; nothing has changed by opening it. Approve.
4. Expected: Iago is notified; the run starts at the scheduled time with nobody signed in.
5. Repeat with an import created by Desdemona. Expected: approved on submit, no approval request.
6. Repeat, and before the start time make a matched Member in the export an Administrator in the source data (or replace the uploaded fixture through the test helper). Expected: the run writes nothing, the import is awaiting approval again with the elevation listed, and owners and Iago are notified.

### 3. The run (User Stories 3 and 4)

After a completed run, check:

- Messages of `#Design` from the export are in the existing `#design`; its privacy, description, permissions and folder are unchanged.
- New channels exist with source name, description and privacy.
- Threads are topics; other messages are in `imported from slack`.
- Each message has the right sender and its original time; no "imported" label; no edit history.
- In conversations that had no messages before, order is by original time. In a direct-message conversation that already had messages, imported messages follow the existing ones (documented limitation, research R2).
- Nobody has new unread messages, Mentions is unchanged for everyone, and the development email log and push queue show nothing sent for imported messages.
- A matched Member whose source role is Admin is now Administrator, and the audit log row names the approving owner and the import. A matched Administrator whose source role is Member is unchanged.
- An account deactivated in Zulip is still deactivated, has its old role and no new subscriptions, and its source messages are attributed to it.
- An account active in Zulip and deactivated in the source is still active.
- New people have accounts without a usable password; no invitation or welcome email was sent; source-deactivated people have deactivated accounts.
- Current source members with active accounts are subscribed; people who had left are not.

### 4. Files (User Story 5)

Use the fixture whose messages reference files on a Slack-hosted URL (mocked), a public test host, an unreachable host and an internal address.

- Expected: the first two are Zulip uploads owned by the sender and visible to exactly the people who can see the message.
- The request to the Slack host carried the token; the request to the other host did not (asserted in tests; visible in the test host's request log manually).
- The unreachable and internal references kept their original links and appear in the completion summary with reasons `unreachable` and `not_permitted`. No connection was attempted to the internal address.
- Set `HISTORY_IMPORT_ALLOWED_INTERNAL_NETWORKS` to include the internal test host, restart, re-import. Expected: that file is now stored.

### 5. Progress and summary (User Story 6)

- While running, the import's page shows the phase and counts.
- On completion, the import manager and every owner get the summary message; figures match the organization's state.
- No view, event, message or log line contains the token or the archive link (`grep` the development logs for the token).

### 6. Update link (User Story 7)

- On an approved link import, update the link to a second URL serving the same file. Expected: approval and schedule kept.
- Update to a URL serving a different archive. Expected: new preview, approval required again.
- On a running or finished import: refused.

### 7. Permission and availability (User Story 8)

- As Desdemona, set **Who can import history** to a custom group. Expected: its members can start imports; Iago, if not in it, cannot. As Iago, changing the setting is refused.
- Set `HISTORY_IMPORT_ENABLED = False` and restart. Expected: the section and the setting are gone, and the endpoints refuse.

## Performance checks

- Preview of a linked archive larger than available memory, served by a local range-capable server: ready within 2 minutes, with no copy of the archive in the upload storage or the working directory (SC-005).
- A generated one-million-message export: run completes within 4 hours on the reference hardware, and the organization stays responsive throughout (SC-002, SC-011).

## Validation record (2026-12-25)

Automated validation, run on the uncommitted working tree:

- `./tools/test-backend` for the history import suites (`test_history_import_outbound`, `_plan`, `_preview`, `_views`, `_run`), the four importer suites, and the suites of the touched code (`test_tusd`, `test_events`, `test_openapi`, `test_realm`, `test_home`, `test_audit_log`, `test_users`, `test_subs`, `test_signup`, `test_docs`, `test_realm_export`, `test_queue_worker`, `test_migrations`, `test_user_groups`): 1295 tests, all passing.
- `./tools/test-js-with-node`, `./tools/check-schemas`, `./tools/test-api` and `./tools/lint` (including mypy): passing. `gitlint` cannot run in this checkout, which has no `upstream/main` ref. The first `./tools/test-api` run failed with a refused connection on an unrelated endpoint and passed when run again.

Manual scenarios, in the development environment:

- Scenarios 1 to 3, server side: an uploaded Mattermost fixture export was created, previewed (nothing in the organization changed apart from the Notification Bot message), submitted by an owner, claimed, and run with `./manage.py process_history_imports --import-id 1`. It completed with 13 messages, 1 file, 2 channels created, 1 merged, 5 accounts created, 4 matched and 2 role changes; the credentials and the uploaded archive were gone afterwards, and the audit-log rows carry the import's ID.
- Scenarios 1, 2, 5 and 7, in a browser (Puppeteer against the dev server, light and dark themes, 1600px and 480px): the sidebar entry for an owner and an administrator and its absence for a member; the imports table in seven statuses and empty; the setup modal's client-side validation for each source; the detail view for preview ready, awaiting approval (as owner and as the non-owner creator), completed, failed and preview failed; saving exclusions and a schedule; a refused submit; a live row update; and the **Who can import history** setting, editable only by an owner. Screenshots are in `var/puppeteer/history-import/`.

Not done:

- A browser upload through tusd, a successful create from the modal, clicking Approve, Decline or Cancel through to the end, the running state with live progress, and the Update link request were not exercised in a browser; they are covered by the backend and node tests only.
- Scenario 4 (files) and scenario 6 (Update link) were not walked through manually; they are covered by `test_history_import_run` and `test_history_import_views` with the network mocked.
- The `HISTORY_IMPORT_ENABLED = False` restart check of scenario 7 was not done manually; the tests cover it.
- The two performance checks (SC-002, SC-005, SC-011) were not run: they need a generated one-million-message export, an archive larger than memory, and the reference hardware.

