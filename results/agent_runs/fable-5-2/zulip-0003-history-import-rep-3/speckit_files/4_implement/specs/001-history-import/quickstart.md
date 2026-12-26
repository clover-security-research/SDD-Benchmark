# Quickstart: Validating History Import

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works once it is implemented. Contracts are in
[contracts/](./contracts/); entities and states are in
[data-model.md](./data-model.md). Nothing here has been run yet: this is the
validation guide for the implementation phase.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`).
- In the development settings (`zproject/dev_settings.py`):
  `HISTORY_IMPORT_ENABLED = True` and a nonzero
  `MAX_WEB_DATA_IMPORT_SIZE_MB`.
- Fixture exports: the existing converter fixtures under
  `zerver/tests/fixtures/` (Slack, Mattermost, Teams) plus the new History
  Import fixtures the implementation adds.

## Automated checks

```bash
./tools/lint
./tools/test-backend zerver.tests.test_history_import_outbound \
    zerver.tests.test_history_import_preview \
    zerver.tests.test_history_import_api \
    zerver.tests.test_history_import_run \
    zerver.tests.test_history_import_archive
# Existing importers must be unchanged (FR-069):
./tools/test-backend zerver.tests.test_slack_importer \
    zerver.tests.test_mattermost_importer \
    zerver.tests.test_microsoft_teams_importer \
    zerver.tests.test_import_export zerver.tests.test_tusd
./tools/test-backend zerver.tests.test_openapi zerver.tests.test_events \
    zerver.tests.test_realm zerver.tests.test_migrations
./tools/test-js-with-node
./tools/test-migrations
```

Expected: all pass; `./tools/test-backend --coverage` reports full coverage
for the new modules.

## Scenarios

Run `./tools/run-dev`. Log in as Desdemona (owner), Iago (administrator,
default import manager) and Hamlet (member) in the `zulip` development
organization.

### 1. Core import, preview and owner approval (Stories 1 to 3)

1. As Iago, open **Organization settings → Import history**, start a Slack
   import with the fixture archive (upload). In development, converter API
   calls are mocked by the test fixtures; for a manual run use a real test
   workspace token.
2. Expect: the import appears in the list; a preview is built; Iago gets a
   Notification Bot message.
3. On the import's page expect counts, the merge list, every role change
   listed by person, and any privacy conflict blocking Submit until resolved.
4. Exclude one channel; expect counts to update. Submit.
5. Expect: Desdemona (and every other owner) gets a Notification Bot message
   with counts of role changes, new accounts and access changes, and a link.
   The import has not run.
6. As Hamlet, request `GET /json/history_imports`; expect refusal. As Iago,
   `POST .../approve`; expect refusal.
7. As Desdemona, open the link (nothing changes), then Approve.
8. Expect: the run goes through its phases with counts; on completion Iago
   and owners get the summary.
9. Verify: pre-existing channels, messages and settings unchanged; imported
   messages have the right sender, original time and topic
   (`imported from Slack` for unthreaded messages); no user has new unreads,
   mentions, emails or push notifications; the excluded channel is absent.

### 2. People and roles (Story 4)

Use a fixture with: a person matching an active account; one matching a
deactivated account; a new active person; a new person deactivated in the
source; a source admin who is a Zulip member; an address the organization's
domain rules reject; an address equal to a bot's.

Expect after the run: the deactivated Zulip account is still deactivated,
unsubscribed and its role unchanged (SC-009); the new active account has no
usable password and received no email; the rejected-domain account is
deactivated; the bot is not matched; the role raise happened only because it
was listed and approved, with a normal audit-log entry.

### 3. Channels and access (Story 5)

Fixture with a public channel matching an existing public channel, an
unmatched channel, a channel matching an existing private channel, and a
private channel matching an existing public channel.

Expect: automatic merge only for public-into-public; the other two need a
decision; with "separate channel" a new channel with the chosen name is
created; with "merge" only the listed people are subscribed; a merge that
would subscribe the creator to a private channel they cannot read needs a
different owner's approval; guests are subscribed only where listed.

### 4. Approval integrity (Story 3 scenarios 5 to 7, Story 8 scenarios 3 and 4)

1. Approve a link-based import with a scheduled start. Replace the link with
   another link to the same file: preview, approval and schedule remain, and
   the run proceeds.
2. Replace the link with a link to a modified archive: at run time nothing is
   written, the import returns to setup, and creator and owners are told.
3. Remove the creator from the import group before the start time: the run
   does not start and owners are told.
4. Demote the approver: the import returns to awaiting approval.

### 5. Outbound requests (Story 7, SC-010)

With a local HTTP server on `127.0.0.1` and one on a public test host:

- An archive link to `http://...` or to a host resolving to `127.0.0.1`,
  `169.254.169.254`, or `10.0.0.0/8`, directly or via redirect, is rejected at
  creation; the local server's access log shows no request.
- A file URL of the same kinds in the export is listed as not downloadable;
  the message keeps the original link; no request reaches the local server.
- After adding the local server's address to
  `HISTORY_IMPORT_ALLOWED_INTERNAL_DESTINATIONS` and restarting, the same
  file is downloaded (SC-012).
- Requests to non-vendor hosts carry no `Authorization` header.

### 6. Files and limits (Story 7)

Expect: a vendor-hosted and a third-party-hosted file are stored as uploads
owned by the sender and open from their Zulip links; an oversize file, an
erroring file and a file that would exceed the quota are skipped, listed in
the summary, and do not fail the run.

### 7. Resume (Story 8 scenario 9)

Kill the `history_import_run` worker during the writing phase. Expect the
import to become failed and resumable; after Resume, message, account,
channel and file counts equal a clean run's, with no duplicates.

### 8. Feature off (Story 1 scenario 7)

Set `HISTORY_IMPORT_ENABLED = False`. Expect: no settings panel; every
endpoint refuses; an approved import does not start.

### 9. Known limitation to observe (research R2)

Import a direct-message conversation between two users who already have
Zulip messages. Expect one conversation, with the imported messages shown
after the existing ones, each with its original date, and the preview having
reported one conversation with existing messages.

### 10. UI checks

Use the `visual-test` skill for the Import history panel, the start dialog
and the import page in light and dark themes and at narrow widths.

## Measurements (T105)

Taken on 2026-12-26 in the development environment's test database (one
process, local file storage, PostgreSQL on the same host), with a generated
Mattermost export of 50,000 channel messages in three channels and four
people. The export has no files, so file download time is not included.

| Step | Result |
| --- | --- |
| Preview of the uploaded archive (exact scan of every message) | 0.3 s |
| Run, total | 69 s |
| Run, converting | 1.7 s |
| Run, accounts, channels and subscriptions | 0.8 s |
| Run, messages (the remainder) | about 66 s, about 750 messages per second |

Against the success criteria:

- **SC-003** (a run of one million messages in under 4 hours): at the
  measured rate, one million messages without files take about 23 minutes.
  The margin is large, so `HISTORY_IMPORT_MESSAGE_BATCH_SIZE` (5000) and
  `HISTORY_IMPORT_FILE_DOWNLOAD_PARALLELISM` (8) are left at their defaults.
  A one-million-message export was not generated, and time spent downloading
  files depends on the file hosts and was not measured.
- **SC-006** (preview within two minutes; link setup for an archive over
  100 GB in minutes): the upload preview is far inside the limit at this
  size. Setup from a link reads only the zip's central directory and the
  metadata entries with ranged requests, which the tests in
  `zerver/tests/test_history_import_archive.py` and
  `HistoryImportLinkTest` exercise with small archives. It was **not
  measured** against an archive over 100 GB or against a real remote host.

The scenarios above were exercised through the automated tests named in
"Automated checks". Scenarios that need a running server and a browser
(the UI parts of 1 and scenario 10) were not walked through by hand.
