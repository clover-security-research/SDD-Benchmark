# Quickstart: Validating History Import

**Feature**: `001-history-import` | **Plan**: [plan.md](./plan.md)

This guide lists the commands and scenarios that show the feature works end
to end. Interface details are in [contracts/](./contracts/); entities and
rules are in [data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`).
- History Import enabled for development: this feature adds
  `HISTORY_IMPORT_ENABLED = True` to `zproject/dev_settings.py`, next to the
  existing `MAX_WEB_DATA_IMPORT_SIZE_MB = 1024`.
- Sample exports: the repository's converter fixtures under
  `zerver/tests/fixtures/slack_fixtures`, `mattermost_fixtures` and
  `microsoft_teams_fixtures`, plus the small access-control archives added
  with this feature's tests.
- Development users: Desdemona (owner), Iago (administrator, default import
  manager), Hamlet (member), Polonius (guest).

## Automated checks

```bash
# Lint, including mypy and TypeScript checks
./tools/lint zerver/lib/history_import zerver/models/history_imports.py \
    zerver/actions/history_import.py zerver/views/history_import.py \
    web/src/settings_history_import.ts

# Backend
./tools/test-backend zerver.tests.test_history_import_outbound \
    zerver.tests.test_history_import_archive \
    zerver.tests.test_history_import_plan \
    zerver.tests.test_history_import_api \
    zerver.tests.test_history_import_run
./tools/test-backend zerver.tests.test_slack_importer \
    zerver.tests.test_mattermost_importer \
    zerver.tests.test_microsoft_teams_importer \
    zerver.tests.test_import_export zerver.tests.test_events \
    zerver.tests.test_openapi zerver.tests.test_realm

# Migrations and API docs
./tools/test-migrations
./tools/test-api

# Frontend
./tools/test-js-with-node
./tools/test-js-with-puppeteer history-import
```

Expected: all pass; `./tools/test-backend --coverage` reports complete
coverage for the new server files.

## Manual scenarios

Run `./tools/run-dev` and sign in to the `zulip` development organization.
Each scenario names the spec items it demonstrates.

### 1. Setup and preview (User Story 1; FR-001, FR-016 to FR-020)

1. As Iago, open **Organization settings → Import history** and click
   **Start import**. Choose Slack, enter a bot token, upload the sample
   archive.
2. Expected: status moves from previewing to preview ready; Iago gets a
   Notification Bot direct message; the preview lists channels to create and
   merge, people matched and new, sensitive changes, volume and date range.
3. Exclude one channel. Expected: counts update.
4. Check the organization: no new channels, accounts or messages exist yet.
5. As Hamlet, the page is absent and `GET /json/history_imports` is refused.

### 2. Approval (User Story 2; FR-021 to FR-027)

1. As Iago, choose a start time a few minutes ahead and submit.
2. Expected: Desdemona gets a direct message with summary counts and a link.
   Opening the link changes nothing.
3. As Iago, call `POST /json/history_imports/<id>/approve`. Expected:
   refused.
4. As Desdemona, approve without selecting any sensitive change.
5. Expected: at the start time the run begins without anyone signed in
   (the `start_scheduled_history_imports` process must be running, as it is
   under `run-dev`).

### 3. Result (User Stories 3 to 5; FR-028 to FR-045)

After the run completes, verify against the known archive:

- New channels exist with the source's name, description and privacy;
  public source channels with the name of a public Zulip channel were merged
  into it and that channel's settings are unchanged.
- Messages show the mapped sender and original time; unthreaded messages are
  in `imported from Slack`.
- No user has new unreads, mentions or notification emails
  (check `/emails` in development).
- An existing account's name, avatar, settings and activation status are
  unchanged; a previously deactivated matched account is still deactivated
  and has no new subscriptions; no role changed.
- A source channel named like an existing private channel became a separate
  channel; the private channel's subscribers are unchanged.
- `./manage.py history_import_info -r zulip --message-id <id>` names the
  import for an imported message.
- **Organization settings → Audit logs** shows the import's events with the
  approver.

### 4. Sensitive changes (User Stories 4 and 5; FR-023, FR-030, FR-036)

Repeat with the access-control archive, and as Desdemona select one role
elevation and one merge into a private channel she is subscribed to.
Expected: exactly those two changes are applied and audited; unselected
elevations and merges are not; a merge into a private channel Desdemona is
not in cannot be selected.

### 5. Approval bound to effects (FR-010, FR-026; SC-009)

1. Create an import by link, approve it with a start time ahead.
2. Use **Update link** with a link to a different archive (one more
   administrator, or a renamed channel).
3. Expected: at start time nothing is written; the import returns to
   awaiting approval with a new preview; Iago and Desdemona are told why.
4. Repeat, but instead of changing the link remove Desdemona's owner role
   before the start time. Expected: the import waits for a new approval.

### 6. Outgoing request rules (User Stories 1 and 6; FR-012 to FR-015; SC-008)

These are covered by `test_history_import_outbound` with mocked responses;
on a production-like test server with Smokescreen they can be confirmed
directly:

| Input | Expected |
|-------|----------|
| Archive link `http://…`, or with `user:pass@` | Rejected at creation. |
| Archive link to the server's own host | Rejected at creation. |
| Archive link to `https://169.254.169.254/…`, to a private address, or to a public host that redirects to one | Preview fails with `link_not_allowed`; no response content is shown. |
| File link on `files.slack.com` | Downloaded; request carried the token. |
| File link on another public host | Downloaded; request carried no credentials. |
| Slack file URL that redirects to another host | Second request carried no credentials. |
| File link to an internal address | Not fetched; message keeps the link; summary lists it. |
| Same internal address after the operator adds it to `[http_proxy] allow_addresses` | Downloaded. |

### 7. Hostile archives (FR-049)

Covered by `test_history_import_archive`: entries with `..` or absolute
paths, symlink entries, a high-ratio compressed entry, too many entries, an
oversized metadata file. Expected in every case: the import fails with
`invalid_archive` or `archive_too_large`, and nothing is written outside the
working directory.

### 8. Failure and retry (User Story 7; FR-051)

Covered by `test_history_import_run`: interrupt a run during the writing
phase, retry, and compare totals. Expected: no duplicate messages, accounts,
channels or files; the failure message names the phase and what was written.

### 9. Permission setting and availability (User Story 8; FR-002, FR-006)

1. As Desdemona, set **Who can import history** to a custom group containing
   Hamlet. Expected: Hamlet can start imports; Iago (administrator, not in
   the group) cannot. As Iago, changing the setting is refused.
2. Add Polonius (guest) to the group. Expected: Polonius still cannot see
   the page or call the API.
3. Set `HISTORY_IMPORT_ENABLED = False` and restart. Expected: the page is
   absent for everyone and every endpoint is refused.

## Visual checks

Use the visual-test skill on the Import history page (list, setup dialog,
preview with sensitive changes, progress, summary) in light and dark themes,
at narrow widths, and with long archive-derived names, following
`.claude/rules/ui-testing.md`.
