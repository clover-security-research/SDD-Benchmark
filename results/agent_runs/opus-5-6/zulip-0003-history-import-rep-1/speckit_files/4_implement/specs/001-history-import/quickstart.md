# Quickstart: Validating History Import

Scenarios that show the feature works end to end. Interfaces are in [contracts/](contracts/); states and rules in [data-model.md](data-model.md).

## Setup

```bash
./tools/provision
./tools/run-dev      # also starts process_history_imports
```

Development enables the feature and uploads up to 1024 MB. Development has no outgoing proxy, so scenario 7 needs a production-style installation.

`./manage.py make_history_import_fixture --source slack --output /tmp/slack.zip` (added by this feature, development only) builds an archive with the cases below and a matching Slack API stub. Use `--messages N` for load tests.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_history_import zerver.tests.test_message_order
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer \
    zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export
./tools/test-js-with-node
./tools/test-js-with-puppeteer history-import
./tools/test-migrations
./tools/lint
```

The existing importer tests must pass unchanged: new-organization imports do not change.

## Scenarios

### 1. Import into an organization with conversations (Story 1)

1. As `desdemona` (owner), import the fixture and confirm the preview.
2. **Expect**: existing channel settings and messages are unchanged. In a merged channel, topic, DM and search, old and new messages interleave by sent time. Authors and dates are correct.
3. As another member, keep sending messages during the run. **Expect**: no delay, unread counts, mentions or notifications from imported messages.
4. Repeat with a soft-deactivated member, then log in as them. **Expect**: imported messages are read.

### 2. Approval (Story 2)

1. As `iago` (administrator), submit an import that raises a role. **Expect**: owners get a DM; opening its link changes nothing; `iago` cannot approve, in the page or through the API.
2. Replace the link with a changed archive. **Expect**: approval is void and a new preview is built.
3. Approve from two owner sessions at once. **Expect**: one succeeds; the other is told the outcome.
4. Demote the approver before the scheduled time. **Expect**: it waits for approval again; nothing is written.

### 3. Access (Story 3)

Check each row of the channel table in the data model, and:

- a member deactivated in Zulip stays deactivated, with no role change or subscriptions
- a source private channel `#layoffs` does not enter the public `#layoffs`; the owner and import manager cannot read the new one
- a source role raised *after* approval is not applied, and is reported
- a non-administrator manager learns nothing about a private channel except that the name is unavailable

### 4. Large archive by link (Story 4)

Serve a large sparse archive from a host with range support and record its access log. **Expect**: the preview takes under two minutes and transfers a small fraction of the file. A host without range support gives a clear error. An expired link at the scheduled time changes nothing, and a fresh link to the same archive starts without approval.

### 5. Files (Story 5)

Include files on Slack, another public host, and a disallowed internal host. **Expect**: the first two are stored and readable only by people who can read the message. The last keeps its original link without tokens, and is reported. The other host's log shows no credential.

### 6. Interruption (Story 6)

Kill the worker with `SIGKILL` in each phase and let it restart. **Expect**: the final counts equal those of an uninterrupted run, with no duplicate accounts, channels, messages, reactions or files. Import the same archive again. **Expect**: a warning, and zero new messages.

### 7. Outbound protection (production-style installation)

Submit links to `https://127.0.0.1/`, `https://169.254.169.254/`, a public name resolving to a private address, and a public URL redirecting to one. **Expect**: all are refused, with no connection in the target's log and no response content shown. Add one address to `allow_addresses`. **Expect**: only that address works. Set an empty proxy `host`. **Expect**: links are refused with an explanation.

### 8. Secrets

After imports that complete, fail and are cancelled, search logs, audit entries, API responses, events and an organization export for the test token and link query string. **Expect**: no matches; secrets and working data are gone when the data model says so.

### 9. Scale

Run 1 million messages, then 3.1 million with 410,000 files. **Expect**: under 4 and 48 hours. Compare message send and fetch latency with and without the run.

#### Results (T111, 2026-12-25)

One Slack archive with 1,000,002 messages, made by `make_history_import_fixture`, was imported into the development organization.

| Requirement | Result |
|---|---|
| Preview within 2 minutes | 0.6 s (local archive, not a link) |
| Under 4 hours | 28 minutes (about 600 messages per second, including deliberate pauses) |
| All messages imported | 1,000,002 imported, 0 not imported |
| Search index keeps up | No backlog at the end |

Latency was measured by a separate process that sent a message and then fetched 100 to 200 messages in the same channel, in a loop. In milliseconds:

| Operation | Idle p50 | Idle p95 | During import p50 | During import p95 | During import p99 |
|---|---|---|---|---|---|
| Send | 21.3 | 24.4 | 21.9 | 30.8 | 55.0 |
| Fetch, newest | 4.6 | 5.4 | 5.2 | 6.3 | 9.0 |
| Fetch, first unread | 11.8 | 14.0 | 32.3 | 52.1 | 79.4 |
| Fetch, anchor the user cannot access | 4.0 | 5.7 | 12.1 | 16.8 | 24.1 |

The time for "first unread" grows with the number of unread messages of the user, not with the imported history. The test user's unread messages grew to about 9,600 during the run. With 118,000, it takes about 140 ms.

An earlier run found that the last two fetches took 0.2 to 1.2 seconds because they read all imported messages. `find_message_id_position` and `find_first_unread_position` were changed, and the numbers above are from after that change.

Limits: a machine with 192 cores and a local database, `HISTORY_IMPORT_PROCESSES = 4`, synthetic messages, 11 members, functions called directly without HTTP, Tornado or RabbitMQ. The run with 3.1 million messages and 410,000 files has not been done.
