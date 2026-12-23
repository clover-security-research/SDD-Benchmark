# Quickstart: Validate History Import

This guide describes the end-to-end checks expected after implementation. It uses the development server and targeted test suites; it does not alter the separate new-organization importer.

## Prerequisites

- Provisioned Zulip development environment and database.
- `HISTORY_IMPORTS_ENABLED = True` in the local development settings.
- A test organization with one owner, one administrator/import manager, ordinary members, an existing channel, and existing direct conversations.
- Test archives for Slack, Mattermost, and Microsoft Teams. Use generated/sanitized fixtures rather than production credentials or private archives.
- For URL tests, a local HTTPS fixture server reachable from the development environment and able to exercise redirects and an expired/replaced archive link.

## Automated validation

After the implementation adds the planned test modules, run:

```bash
./tools/test-backend zerver.tests.test_history_import
./tools/test-backend zerver.tests.test_slack_importer
./tools/test-backend zerver.tests.test_mattermost_importer
./tools/test-backend zerver.tests.test_microsoft_teams_importer
./tools/test-js-with-node
```

The history-import backend tests should cover authorization, group-setting changes, owner approval/decline/cancel, scheduled start, archive-link SSRF and digest validation, source credentials redaction/deletion, case-insensitive identity and channel matching, batch replay, partial failure, file retry summaries, and suppression of notifications/unread/Mentions/edit-history effects. Existing importer suites verify that adapting conversion output does not regress their current new-organization behavior. Frontend tests should cover preview, exclusion, mobile approval route state, phase progress, and terminal summaries.

## Manual end-to-end run

Start the development server and queues:

```bash
./tools/run-dev
```

For each source (Slack, Mattermost, Teams), open the existing organization's history-import page as an owner or import manager and complete this sequence:

1. Create a new import with the source's test archive. Exercise both tus upload and HTTPS URL input. Verify an over-limit upload is rejected with an archive-link option, while URL imports do not use the archive upload-size cap.
2. Wait for preparation. Verify the preview shows new and merged channels, matching and new accounts, message and file estimates, and the archive date range. Exclude a channel and confirm that its messages and membership changes are absent from the final import.
3. Submit as a non-owner manager for a future time. Confirm every owner receives a direct approval request with a summary. As an ordinary member, verify that the page and actions are denied. As an owner in a mobile browser viewport, open the approval link and approve it.
4. Replace an expired archive URL with a new URL to the identical archive. Verify that preview, exclusions, approval, and schedule remain. Point it at a different archive and verify that refresh is rejected as changed.
5. Let the scheduled time arrive. Follow progress through archive retrieval, conversion, file retrieval, and message writing. On completion, inspect the summary direct messages to the manager and all owners.

## Verify imported organization data

Check the target organization in the web app and database-backed tests:

- No second organization was created.
- Case-insensitive email matches reuse existing accounts; existing profiles and inactive state are preserved, new users receive mapped details without invitation emails, and role mappings only elevate matched roles.
- Case-insensitive channel matches keep Zulip settings; new channels use supported source metadata; excluded channels do not change membership or messages.
- Channel threads, unthreaded source topics, one-to-one DMs, and group DMs map to the expected Zulip destinations. Existing direct conversations are reused.
- Imported messages have mapped authors and original timestamps and sort with existing messages. Reactions and supported pin/star state are retained without replacing same-name organization emoji.
- Imported messages do not create email/push notifications, unread badges, Mentions entries, edit-history records, or an imported label.
- Downloadable files are copied and owned by mapped senders. A persistently unavailable file retains its source link, appears in the summary, and does not fail the rest of the import.
- A worker retry resumes after the committed checkpoint without duplicate messages or files. A forced mid-run failure reports the committed work so far.
- The welcome announcement is sent only after the manager explicitly chooses the action.

## Verify rollout behavior

- In Zulip Cloud settings, imports are enabled by default.
- On self-hosted 13.0 defaults, imports are disabled until the server opts in with `HISTORY_IMPORTS_ENABLED`.
- In 13.1 defaults, imports are enabled unless the server disables them.
- Vary `MAX_WEB_DATA_IMPORT_SIZE_MB` independently and verify it changes upload handling without disabling URL imports or changing the rollout flag.
