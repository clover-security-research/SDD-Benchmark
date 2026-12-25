# Quickstart: Validating History Import

**Feature**: [spec.md](./spec.md) | **API**: [contracts/rest-api.md](./contracts/rest-api.md) | **Operations**: [contracts/operations.md](./contracts/operations.md)

These checks show the feature works end to end. Test files named here are created during implementation.

## Setup

1. Run `./tools/provision`, then `./tools/run-dev`, which also starts `process_history_imports`.
2. In `zproject/dev_settings.py`, `HISTORY_IMPORT_ENABLED` is `True`.
3. Sign in at `http://localhost:9991` as Desdemona (owner), Iago (administrator) or Hamlet (member).

The development environment has no outgoing proxy, so **it cannot demonstrate blocking of internal addresses**. Use the automated tests and a production-like server for that.

Source services are mocked in automated tests. For manual tests, use a trial workspace.

## Automated checks

These are independent and can run at the same time:

```bash
./tools/test-backend zerver.tests.test_history_import_ordering
./tools/test-backend zerver.tests.test_history_import_access
./tools/test-backend zerver.tests.test_history_import_run
./tools/test-backend zerver.tests.test_history_import_outbound
./tools/test-js-with-node
```

Regression checks for changed code:

```bash
./tools/test-backend zerver.tests.test_message_fetch zerver.tests.test_soft_deactivation zerver.tests.test_digest
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer
./tools/test-backend zerver.tests.test_import_export zerver.tests.test_events
./tools/lint
```

## Scenarios

### 1. Basic import (US1)

As Desdemona, note a link to an existing message. Import a small Slack export with a `#Design` channel (Zulip has `#design`), a new channel, and direct messages between two members who already have a conversation.

**Expect**: one `#design` with unchanged settings; old and new messages interleaved by time, including across page loads when scrolling; the noted link opens the same message; one direct message conversation; no unread counts, mentions or emails.

### 2. Approval (US2)

As Iago, submit an export that makes Iago an owner.

**Expect**: Desdemona gets a direct message; opening its link changes nothing; Iago is listed with current and proposed roles, unchecked. Approve without checking: the import runs and Iago is still an administrator. Iago calling the approve endpoint directly is refused. Approving with an old `plan_hash` gives `HISTORY_IMPORT_PLAN_CHANGED`.

### 3. Links (US3)

Provide a link, schedule and approve. Then try each of these separately:

| Change | Expect |
|---|---|
| New link, same file | Approval and schedule kept |
| New link, different file | Approval withdrawn, new preview |
| File replaced behind the same link | Run stops before changing anything |
| Host without range support | Clear message; nothing saved |

During setup, no full copy appears in `IMPORT_TMPFILE_DIRECTORY`.

### 4. People (US4)

Import every combination of source status (active, deactivated) and Zulip status (active, deactivated, absent).

**Expect**: existing accounts keep their status and are never lowered in role; a deactivated new account **cannot** be reclaimed through sign-up; a new active member can sign in; two people sharing an email become two placeholders.

### 5. Private channels (US5)

For each combination of source and Zulip privacy, including channels with hidden history, record who can read what before and after.

**Expect**: matches SC-008. In particular:

- `#deals` (private in Slack, public in Zulip) becomes `#deals (Slack)`, private, and the import manager is neither a member nor an administrator of it.
- Someone who left the Zulip channel is not subscribed again.
- A long-idle Zulip member of a merged hidden-history channel cannot read imported messages, **including after they return and are soft-reactivated**.

### 6. Files (US6, on a production-like server)

Reference files on Slack's host, a public host, an allowed internal host, one that is not allowed, and a public host that redirects to an internal address. Capture requests at a test server.

**Expect**: the first three are stored; the last two are "not allowed", with no detail; the Slack token appears only in requests to Slack; links kept in messages have no tokens.

### 7. Interruption (US7)

Kill `run_history_import` during each phase, then let it resume.

**Expect**: the result is identical to an uninterrupted run (compare counts and content digests). Members can send messages throughout, and none of them fall inside the import's ID block.

### 8. Secrets

After each final state, check `HistoryImportSecret`, upload storage, the working directory, all logs, the audit log and API responses.

**Expect**: no token, link or message content anywhere it should not be.

## Scale checks

Run on production-like hardware with generated data. These gate release.

| Check | Target |
|---|---|
| Preview of a 118 GB archive by link | 95% within 2 minutes |
| 1 million messages | Median under 4 hours |
| 118 GB, 2,300 people, 3.1 million messages, 410,000 files | Under 48 hours |
| Loading messages in an organization with 5 import blocks: channel, topic, direct messages, combined feed, mentions, search | No more than twice today's time at the 95th percentile |
| Same, in an organization with no imports | Identical queries to today |
| Sending messages while a block is reserved and during writing | No errors; no visible delay |
