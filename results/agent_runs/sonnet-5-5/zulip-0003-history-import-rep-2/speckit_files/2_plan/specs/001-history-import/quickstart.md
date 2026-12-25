# Quickstart: Validating History Import

## Prerequisites
- A provisioned dev environment (`./tools/provision`).
- A dev realm with some channels, users and messages. Use `zulip` (Zulip Dev) with the standard dev users: `iago` is an owner, `hamlet` a member.
- The existing importer fixtures under `zerver/tests/fixtures/` (Slack, Mattermost, Teams). Extra fixtures are added for the cases listed below.
- Dev settings enable the feature (`HISTORY_IMPORT_ENABLED = True`).

## Automated validation
```bash
./tools/test-backend zerver.tests.test_history_import_views \
  zerver.tests.test_history_import_actions zerver.tests.test_history_import_people \
  zerver.tests.test_history_import_channels zerver.tests.test_history_import_merge \
  zerver.tests.test_history_import_downloads zerver.tests.test_history_import_worker
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer \
  zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export   # FR-038: unchanged
./tools/test-js-with-node settings_history_import
./tools/lint
```

## Manual end-to-end scenarios (`./tools/run-dev`)
Each scenario maps to a user story in [spec.md](spec.md). Data shapes are in [data-model.md](data-model.md) and the endpoints in [contracts/history-import-api.md](contracts/history-import-api.md).

1. **Merge (US1)**: As an import manager, import the Slack fixture. Confirm that `#design` merges into the existing channel with its settings unchanged, that new channels are created, that DM history joins existing conversations, that timestamps are original, and that there are no emails, push notifications, unread counts, Mentions entries or edit history.
2. **Preview and approval (US2)**: As a non-owner, submit and check that every owner gets the DM, that nothing is written before approval, and that approve and decline work from the link. Repeat as an owner, which needs no approval.
3. **Schedule (US3)**: Approve with a future start, change the link and the time, and check it runs at the new time. Check that changes and cancel are refused while it is running.
4. **People (US4)**: Use fixtures with a case-differing email match, a deactivated match, no match, a source-deactivated person, admin and guest roles, and an ambiguous or missing email. Check that deactivated accounts stay deactivated, that roles are never lowered, and that elevations appear in the preview.
5. **Files (US5)**: Serve fixture files from a local HTTP server, including a dead URL, and check that the Zulip copy is linked and the failure is listed. Check that a URL to `127.0.0.1` or `169.254.169.254` is refused unless allowlisted, and that credentials are not sent to a non-vendor host.
6. **Progress and resume (US6)**: Kill the worker mid-run, restart it, and check there are no duplicate messages and the summary DM is correct.
7. **Admin and audit (US7)**: Change the group setting as an owner (and fail as an admin), disable the server switch, and check the audit log entries.

## Expected outcomes
All automated suites pass, the manual scenarios behave as described, and the existing new-organization import tests are unchanged (FR-038).
