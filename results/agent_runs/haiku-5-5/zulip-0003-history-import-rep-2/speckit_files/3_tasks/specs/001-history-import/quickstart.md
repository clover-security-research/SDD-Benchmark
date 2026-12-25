# Quickstart: validate History Import end to end

This guide proves the feature works after implementation. It refers to the
spec for requirements and to the contracts for interface details. It is a run
guide, not an implementation guide; implementation steps are in `tasks.md`.

## Prerequisites

- A development environment provisioned with `./tools/provision` (see `docs/development/setup-recommended.md`). Run `./tools/provision` if the tool asks for it. Do not skip the provision check.
- A sample export for each source: a Slack export (with threads, a direct message, a group direct message, and a file on the file host), a Mattermost bulk export, and a Microsoft Teams export. Use anonymized test data only.
- An HTTP server reachable from the dev environment to host one archive as a link. This tests FR-003 and FR-004.
- The feature enabled for the test organization (see step 1).

## Setup

1. Enable the feature for a test organization with the management command added in the feature's tasks phase (per R-9). Then grant the "Who can import history" group to one non-owner member.
2. Start the dev server: `./tools/run-dev`.

## Validation scenarios

Each scenario lists the spec requirement it proves.

### A. Preview and access (User Story 1; FR-006 to FR-009)

1. As a non-owner member outside the group, open Organization settings → Import history. Expect no access.
2. As the group member, start a Slack import from the archive link. Expect `previewing`, then a preview notification.
3. Check the preview: channels to create, channels merging into existing ones (try a name that differs only by case), people matched and to be created, message estimate, file count, date range.
4. Exclude one channel and recompute. Expect the preview totals to drop accordingly.

### B. Approval and scheduling (User Story 2; FR-010 to FR-016)

1. Submit as the non-owner member. Expect every owner to get a Notification Bot direct message with Approve and Decline links.
2. As an owner, decline one import. Expect `declined`, and no data written.
3. Submit another, approve it with a scheduled time a few minutes away. Expect it to run at that time with no further action.
4. Before the run starts, change the archive link. Expect the preview, approval, and schedule to remain.
5. Submit as an owner. Expect no approval step (FR-011).

### C. Messages and people (User Stories 3 and 4; FR-017 to FR-033)

1. Import the Slack sample into an organization with an existing channel of the same name, existing direct messages between two people in the sample, and a deactivated account that appears as active in the export.
2. Check: messages in the existing channel, original authors and sent times, thread topics, `imported from Slack` topic for loose messages, DM messages in the existing conversation, and no duplicate DM conversation.
3. Check that the matched account keeps its name, the new account has no usable password and no invitation email was sent, the role is the higher of the two, and the deactivated account stays deactivated.
4. Check that no notifications, unread counts, Mentions, or edit history were created for imported messages (SC-006). Use the existing notification tooling in the dev environment.

### D. Files (User Story 5; FR-036 to FR-039)

1. Import a sample with files on the main file host, on a second host, and one unreachable file.
2. Expect reachable files as Zulip uploads owned by the original sender, and the unreachable file keeping its original link and listed in the completion summary.
3. For the private-network case (FR-037), expect success only when the operator has allowed the host in the proxy configuration. This part is gated on the security review (research.md R-3).

### E. Progress, completion, and failure (User Story 6; FR-040 to FR-043)

1. Watch the Import history page through each phase, with counts that increase.
2. On completion, check the completion direct message and that the figures match what members can see (SC-009).
3. Force a failure (for example, an expired link) and check that the status shows failed and the failure message is sent.
4. Check the audit log for each event listed in contracts/audit-and-notifications.md.

### F. Resume and re-run (FR-049, FR-050; Assumptions)

1. Interrupt a run partway through (stop the queue worker). Restart it. Expect it to resume from the last committed batch with no duplicate messages.
2. Import the same archive a second time. Expect the preview to warn about the earlier import and the run to create no duplicate messages.
3. Start three runs with the concurrency limit at two. Expect only two `running` at a time.

## Automated checks

Run after each implementation commit (AGENTS.md):

```bash
./tools/lint zerver/lib/history_import zerver/actions/history_import.py zerver/views/history_import.py
./tools/test-backend zerver.tests.test_history_import_people zerver.tests.test_history_import_channels zerver.tests.test_history_import_messages zerver.tests.test_history_import_files zerver.tests.test_history_import_run zerver.tests.test_history_import_views zerver.tests.test_history_import_approval
./tools/test-js-with-node
```

Visual check of the Import history page with the visual-test skill
(`.claude/skills/visual-test/SKILL.md`), per `.claude/rules/ui-testing.md`.

## Expected outcome

- Every scenario above passes.
- The automated checks pass.
- The existing new-organization import still passes: `zerver.tests.test_import_export`, `zerver.tests.test_slack_importer`, `zerver.tests.test_mattermost_importer`, and `zerver.tests.test_microsoft_teams_importer`. This shows FR-048 holds.
