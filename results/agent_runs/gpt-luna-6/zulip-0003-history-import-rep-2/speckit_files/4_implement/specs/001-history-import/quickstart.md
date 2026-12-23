# Quickstart: Validate History Import into an Existing Organization

This guide is for implementation-time validation in a Zulip development environment. It does not run an import against a production organization. The import feature must be enabled by the server setting, and the development organization must have the history-import permission group configured.

## Prerequisites

- A provisioned Zulip development environment and a test organization with at least one owner and one import manager.
- `HISTORY_IMPORTS_ENABLED` enabled in development settings.
- Small Slack, Mattermost, and Microsoft Teams export fixtures from `zerver/tests/fixtures/` (use mocked provider credentials in automated tests; do not use personal tokens).
- Test data containing one matching and one new channel, one matching and one new user, threaded and non-threaded messages, a direct-message conversation, a retrievable file, and a missing file.

## Automated validation

Run the focused backend test collection after the history-import implementation and tests exist:

```bash
./tools/test-backend zerver.tests.test_history_import
```

The test collection should validate at least these scenarios:

1. An owner can prepare and submit an import without a second approval; an authorized non-owner submits an import that remains pending until an owner approves it; a non-owner cannot approve it.
2. A prepared preview reports merge/create channels, matched/new accounts, message/file estimates, and date range. Exclusions remove all content from the selected channel.
3. A same-name channel merges case-insensitively without changing target settings; a new channel keeps source description/privacy and current source members only.
4. Existing accounts match by case-insensitive real email and keep profile/settings and equal-or-higher role. New accounts have no password and trigger no invitation email; source-inactive people map to deactivated accounts, and no import reactivates an account.
5. Channel, threaded, non-threaded, and DM messages retain source author and timestamp, sorted order, expected topics, reactions, emoji/pins where supported, and the existing canonical DM recipient where available.
6. Imported messages create no ordinary unread, notification, mention, edit-history, or bot-trigger side effects.
7. Successful files use Zulip upload storage; unavailable files retain a source link and appear in the summary without failing the import.
8. A worker redelivery or restart resumes from persisted progress without duplicate messages, accounts, channel subscriptions, or files.
9. Approval, schedule changes, archive checksum refresh, cancellation-before-start, feature disablement, realm isolation, and role authorization reject stale or unauthorized operations.

Run the frontend unit suite and lint for changed implementation files:

```bash
./tools/test-js-with-node
./tools/lint path/to/changed/files
```

## Manual webapp walkthrough

1. Start the development server with `./tools/run-dev` and sign in to a test organization with imports enabled.
2. As an import manager, choose one source, upload a small fixture archive or provide a local HTTPS test link, and prepare the preview.
3. Confirm the preview shows expected channel/account mappings and counts. Exclude one channel and verify the preview changes.
4. Submit as a non-owner and confirm the import waits for approval. Sign in as an owner, review the summary, and approve it. Repeat with an owner-created import and verify no second approval is requested.
5. Schedule an approved import, update its schedule, refresh the archive link using the same archive bytes, and verify preview/approval/schedule are preserved. Confirm a different archive digest requires a new preview and approval.
6. Observe the import history page through conversion, file retrieval, and writing. Confirm phase counters advance and the terminal result lists matched/created records and unavailable files.
7. Open imported channel and DM history as an organization member. Confirm original author/time/topic, linked successful files, and no import-specific badge or unread/notification side effects.
8. Verify a member outside the configured permission group cannot list or retrieve import details, while owners can manage all imports.

## Expected outcome

The import finishes in the existing organization, merges matching channels and direct-message conversations, preserves existing account/channel settings, and leaves a durable progress/result record. A failed individual file fetch appears in the final summary and retains its source link. Replaying a committed batch does not duplicate content.
