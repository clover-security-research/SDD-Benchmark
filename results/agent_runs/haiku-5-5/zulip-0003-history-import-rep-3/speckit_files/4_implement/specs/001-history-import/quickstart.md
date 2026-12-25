# Quickstart: History Import validation

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Data model**: [data-model.md](data-model.md) | **Contracts**: [contracts/](contracts/)

This guide shows how to run the feature end to end in a development environment and what to
expect at each step. It does not repeat implementation detail; that belongs in `tasks.md`.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`). If the tools report that
  provisioning is out of date, run `./tools/provision` again. Do not skip the check.
- Feature enabled for the development server:
  - `HISTORY_IMPORT_ENABLED = True` in the development settings;
  - the development organization's `string_id` listed in `HISTORY_IMPORT_ALLOWED_REALM_STRING_IDS`.
- Test fixtures from the existing converter tests: `zerver/tests/fixtures/slack_fixtures`,
  `zerver/tests/fixtures/mattermost_fixtures` and `zerver/tests/fixtures/microsoft_teams_fixtures`.
- A local https archive host that supports HTTP Range requests, for the link scenarios. The
  implementation plan provides a test helper for this.

## Setup commands

```bash
./tools/provision
./tools/run-dev    # start in the background; the web app is served locally
```

Run the backend and frontend checks for the changed areas, not the whole suite:

```bash
./tools/lint <changed files>
./tools/test-backend zerver.tests.test_history_import
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer \
    zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export
./tools/test-js-with-node
```

Visual checks for the settings page follow `.claude/skills/visual-test/SKILL.md`, and the manual
checklist is `.claude/rules/ui-testing.md`.

## Scenario 1: Import into an existing channel (User Story 1)

1. As an administrator, create the organization with a channel `#design` that has three
   existing messages.
2. Upload a small Slack fixture export that contains `#design` (with two messages older than the
   existing ones and one newer) and `#marketing`.
3. Open the import page, choose Slack, and wait for the preview (within about two minutes; FR-008).
4. Check the preview: `#design` is shown as merged into the existing channel with its privacy;
   `#marketing` is shown as created; the message count and date range match the fixture.
5. Submit. Owners approve if the manager is not an owner.
6. After completion, `#design` contains the five messages in sent-time order; the three existing
   messages are unchanged; `#marketing` exists with the source name, description and privacy.

Expected: the completion summary lists the created and merged channels and the message count.

## Scenario 2: Owner approval and scheduling (User Story 2)

1. As a non-owner import manager, submit an import. Every owner receives a Notification Bot
   direct message with the preview summary and Approve and Decline links.
2. Open the Approve link. It shows a confirmation page and does not change the status.
3. Confirm the approval from that page. Set a scheduled start 10 minutes ahead.
4. Before the start time, the import is `approved` and not `running`. After the start time, the
   cron-driven command enqueues it and it runs with no further action.

Negative checks: declining ends the import as `declined` and it never runs; cancelling an
approved import ends it as `cancelled`; changing the excluded channels after approval is refused.

## Scenario 3: Large archive by link (User Story 6)

1. Provide an https archive link to a multi-gigabyte export on a host that supports Range requests.
2. The preview appears without a full copy of the archive being stored by Zulip. Check that no
   new upload or temporary archive file exists for the import.
3. Let the link expire. Replace it with a fresh link to the same archive before the scheduled
   start. The preview, approval and schedule are unchanged.
4. Try to replace the link after the run starts: the change is refused.

## Scenario 4: Failed file and restart (User Story 5, FR-039, FR-044)

1. Use an export with three messages: one with a file on the source domain, one with a file on a
   private host only reachable from the test network, and one with a file that returns 404.
2. The run completes. The first two files are stored and owned by the sender; the third message
   keeps its original link, and the summary lists the file with the reason.
3. Interrupt a run during the writing phase, then restart it as an owner. It resumes from the
   checkpoint, creates no duplicate messages, and does not download files twice.

## Scenario 5: No notifications for imported messages (SC-005)

1. Run an import that includes mentions of other users and messages in channels those users
   belong to.
2. Confirm that no email, push or unread badge appears for any imported message, and that no
   imported message appears in any user's mentions.
3. Confirm that no edit-history entries exist for imported messages.

## Scenario 6: Accounts and roles (User Story 3)

1. Prepare an export with four people: an active matched member, a matched deactivated account,
   an unmatched person, and an unmatched person deactivated in the source.
2. Run the import. The active member keeps their account and gets the mapped role only if it is
   higher. The deactivated account stays deactivated, and its messages are still imported. The
   new person has an account with no password and no invitation email. The source-deactivated
   person's new account is deactivated.

## Scenario 7: Duplicate source and resume (FR-011, FR-044)

1. Complete one import from a source. Start a second import from the same source.
2. The preview flags the earlier import. The second import is not blocked.

## Expected outcomes checklist

- [ ] Scenarios 1 to 7 pass.
- [ ] `./tools/test-backend zerver.tests.test_history_import` passes.
- [ ] Existing new-organization importer tests pass unchanged.
- [ ] `do_import_realm` behavior is unchanged (no diff to its code path other than shared helpers).
- [ ] Visual check of the settings page is recorded with screenshots, light and dark theme.
- [ ] No source credentials appear in logs, queue payloads or the database after a run.
