# Quickstart: Validate History Import

This guide describes end-to-end validation scenarios for implementation. It assumes the feature has been implemented in a Zulip development environment with its database, worker queues, and browser assets provisioned.

## Prerequisites

- A running Zulip development server and high-latency worker.
- History Import enabled for the test environment.
- An organization with at least one owner, an Administrators group, and a second test user who can be added to the history-import permission group.
- Small representative Slack, Mattermost, and Microsoft Teams exports containing channels, users, threads, DMs, reactions, and attachments.
- A test HTTPS archive endpoint and file endpoint that can return success, expire a signed URL, redirect, or return an unavailable file. Do not use production source credentials or archives.

## Prepare and review an import

1. Sign in as an owner or configured import manager and open **Organization settings → History imports**.
2. Create a Slack import from an uploaded archive. Repeat with Mattermost and Teams fixture exports.
3. Wait for preparation to finish and confirm the preview shows channel merge/create counts, matched/new/unresolved people, message/file counts, and date range.
4. Confirm an existing channel whose name differs only by case is shown as a merge. Exclude one source channel and submit the reviewed selection.
5. Verify a source identity without a usable email blocks submission and is displayed as unresolved.

**Expected**: Preparation is asynchronous and tied to a content fingerprint. The destination organization still exists as before; no destination history is changed by preview. The submitted exclusions and mappings match the preview.

## Approval, schedule, and authorization

1. As a non-owner import manager, submit a reviewed import for immediate start and verify every owner receives a Notification Bot direct message with an authenticated approval link.
2. As an owner, decline one request and approve another. Verify the recorded actor and decision time, and that only the approved import can proceed.
3. Approve a third import for a future time, change its schedule as an authorized manager, then cancel it as an owner before it starts.
4. Attempt to cancel an already-running import and verify it remains running or reaches its real terminal outcome, never `cancelled`.
5. Remove a test user from the configured manager group and verify they can no longer list or manage imports. Verify owners retain access.

**Expected**: The database state remains authoritative across worker restart. A due scheduled import starts without user action; cancellation and approval decisions are not duplicated by queue redelivery.

## Verify imported history in an existing organization

1. Import a fixture with a matched channel, an unmatched channel, matched and new users, a threaded conversation, a group DM, and reactions.
2. Keep a test member active in Zulip while the import runs and send an ordinary Zulip message during the run.
3. After completion, inspect the existing channel and the newly created channel, direct messages, users, memberships, topics, reaction state, and timestamps.
4. Check the new account has no password and received no invitation email. Check a matched user's display name, avatar, timezone, settings, and higher existing role remain unchanged.
5. Check the imported messages caused no notifications, mentions, unread flags, or edit-history rows. Confirm the ordinary message sent during the import still behaves normally.

**Expected**: The existing channel keeps its settings; source members who are current are subscribed; excluded channel content and membership changes are absent; imported messages are attributed to mapped users and retain source times.

## Verify file retrieval, resume, and reporting

1. Run a fixture with a retrievable attachment and a second attachment that remains unavailable after the configured retry bound.
2. Interrupt or redeliver a worker event during a large fixture import, then allow the worker to resume.
3. Refresh an expired archive link to the same content before the run and repeat with a different archive fingerprint.

**Expected**: A retrieved file opens from its Zulip copy and is attributed to its sender. An unavailable file retains its original link, appears in the completion summary, and does not fail the rest of the import. Redelivery does not duplicate messages, memberships, or file copies. A matching archive fingerprint retains the reviewed preview, approval, and schedule; a different fingerprint requires a new review and submission.

## Automated checks

Run the targeted backend tests added for this feature and affected importers, then the web client suite:

```bash
./tools/test-backend zerver.tests.test_history_import
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer
./tools/test-js-with-node
```

For changed Python and TypeScript files, run the repository lint/type checks. For the settings UI, also complete the visual and manual UI checks required by `.claude/rules/ui-testing.md`, including small viewport, keyboard, error, loading, and terminal-status states.

**Expected**: Import tests cover transitions and side effects; source importer regression suites remain green; web tests and lint/type checks pass; manual review confirms an authorized manager can complete the workflow and an unauthorized member cannot read or mutate import state.
