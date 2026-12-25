# Quickstart: Validating History Import into an Existing Organization

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contract**: [contracts/history-import-api.md](contracts/history-import-api.md)

This is a validation guide. It lists setup, the commands to run, and the expected outcomes for each user story. It does not contain implementation code. The commands assume the repository's development environment is provisioned.

## Prerequisites

- Development environment provisioned: `./tools/provision` (do not skip the provision check).
- `HISTORY_IMPORT_ENABLED` enabled in development settings (plan.md, research D10).
- A test organization with:
  - Channels `Design` and `general`, and an existing channel `design` (case-only difference; spec US5).
  - A member whose email differs only in letter case from an export person (spec US4).
  - A deactivated member whose email appears in the export (spec US4 scenario 2).
  - One owner and one administrator who can start imports.
- Sample exports for Slack, Mattermost and Microsoft Teams. Use fixtures under `zerver/tests/fixtures/` where they exist. Use a sample with: a thread, a non-thread message, a DM pair that already exists in Zulip, a group DM, a file on a vendor domain, a file on a customer domain, and an unreachable file.
- An https archive link to the sample export, and a local upload.

## Run the automated checks

```bash
./tools/lint zerver/lib/history_import zerver/actions/history_import.py zerver/models/history_imports.py zerver/views/history_import.py
./tools/test-backend zerver.tests.test_history_import_preview zerver.tests.test_history_import_people zerver.tests.test_history_import_channels zerver.tests.test_history_import_approval zerver.tests.test_history_import_outbound
./tools/test-js-with-node
```

Run `./tools/test-backend zerver.tests.test_history_import_write zerver.tests.test_history_import_files` only after the message-write phase is unblocked (research D1).

Run long commands in the background, per AGENTS.md.

## Scenario 1: Start and preview (US1, FR-008 to FR-013)

1. Sign in as the import manager. Open Organization settings → Import history.
2. Start an import with the sample Slack archive as an upload.
3. **Expect**: The import appears with status `previewing`, then `awaiting_approval` (non-owner) and a preview notification.
4. **Expect in preview**: `Design` is listed as merged into `design`, and `general` as merged into `general`. The count of channels to create matches the sample. People counts show matched and new. Estimated message count, files and date range match the sample.
5. Exclude one channel and submit.
6. **Expect**: The excluded channel does not appear in any later result (US5 scenario 4).
7. Check that no message exists in the organization yet. Preview must not write messages (US1 independent test).

## Scenario 2: Approval (US2, FR-014 to FR-021)

1. As a non-owner import manager, submit an import with a future scheduled start.
2. **Expect**: Every owner receives a DM with the preview summary and Approve / Decline.
3. As an owner, approve. **Expect**: approver and time recorded; audit entry `history_import_approved`; run queued for the scheduled start.
4. Change the scheduled start before it begins. **Expect**: approval is kept (US2 scenario 5).
5. Decline a different import. **Expect**: status `declined`; no messages, users or channels created (FR-020).
6. As an owner, start an import. **Expect**: no approval step (FR-015).

## Scenario 3: Access (FR-002)

1. Sign in as a member who is not in `can_import_history_group` and not an owner.
2. **Expect**: The Import history page does not appear, and every endpoint refuses access (US1 scenario 5).

## Scenario 4: People (US4, FR-022 to FR-027)

After the run (or, before the message-write phase is unblocked, after the people-only phase if it is delivered alone):

1. Matched active person (case-different email): **expect** no new account; name, avatar, time zone and settings unchanged.
2. Matched deactivated person: **expect** still deactivated (SC-004).
3. Unmatched person: **expect** a new active account with no password, and no invitation email sent (check the mail outbox in development).
4. Source administrator matched to a member: **expect** role becomes administrator (after approval only).
5. Zulip administrator with a source member role: **expect** role stays administrator (FR-025).

## Scenario 5: Channels and messages (US3, US5, FR-028 to FR-037)

Blocked on research D1 for the ordering check. Run the rest:

1. Merged channel keeps its privacy and settings (US5 scenario 2).
2. Unmatched source channel is created with its name, description and privacy (US5 scenario 3).
3. After the run, notifications, emails, push messages and unread counts are unchanged for imported messages (SC-005; US3 scenario 6). Check the notification queue is empty for the run's message ids.
4. Imported messages have no "Imported" label in the web app (FR-035).

## Scenario 6: Files and outbound policy (US6, FR-038 to FR-042, research D5)

1. A file on the vendor domain is copied into Zulip and owned by the sender (US6 scenario 1).
2. A file on a customer private host is copied (US6 scenario 2). Run this only in a development network that has such a host.
3. An unreachable file does not fail the run and is listed in the summary with its reason (US6 scenario 3; SC-007).
4. Outbound policy checks (`./tools/test-backend zerver.tests.test_history_import_outbound`):
   - A `http://` archive link is refused.
   - A link-local address (for example `169.254.169.254`) is refused, including after a redirect.
   - A loopback address is refused.
   - A host name that resolves to a refused address is refused (DNS rebinding case).

## Scenario 7: Progress, resume and failure (US7, US8, FR-043 to FR-046)

1. Watch the page during a run. **Expect**: phase and counts update without a reload.
2. Force an expired archive link partway through (use a test fixture that fails at batch 2). **Expect**: run stops at its last committed batch, status `failed`, both the import manager and owners notified.
3. Replace the link with a new one (PATCH) and resume. **Expect**: no message written twice (FR-046; check `HistoryImportSourceRecord` uniqueness).
4. Completion summary counts match the organization afterward (SC-003).

## Scenario 8: Feature flags and existing flow (FR-049 to FR-052)

1. Turn `HISTORY_IMPORT_ENABLED` off. **Expect**: the page and endpoints are unavailable.
2. Run the self-serve new-organization import test suite (`./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer`). **Expect**: unchanged results (FR-052).

## Web UI checks

For any change under `web/`, follow `.claude/rules/ui-testing.md` and use the visual-test skill for the Import history page at desktop and narrow widths, in light and dark themes.

## Done when

- All automated checks pass.
- Each scenario that is not blocked by research D1 has been run and its expected outcome recorded.
- Security review of research D5 is complete before any file or archive download code is enabled outside development.
