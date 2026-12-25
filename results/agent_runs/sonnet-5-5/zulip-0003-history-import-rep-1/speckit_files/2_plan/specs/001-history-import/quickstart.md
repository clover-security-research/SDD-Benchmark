# Quickstart: Validating History Import

Run from the repository root in the provisioned dev environment (use `vagrant ssh -c '…'` or the container wrapper if applicable). Long commands should be run in the background.

## 0. Prerequisites

- `./tools/provision` is current; dev server via `./tools/run-dev`.
- Feature on for the dev realm: set `HISTORY_IMPORT_ENABLED = True` in `zproject/dev_settings.py` (dev default will be enabled by the implementation).
- Fixtures: the existing exports under `zerver/tests/fixtures/` (Slack zip fixture, Mattermost export, Teams fixture); for the partner-style scenario, generate a larger synthetic archive with the benchmark helper (to be added in tasks).
- Dev realm "Zulip Dev" (`zulip.localhost:9991`), owner `desdemona@zulip.com`, admin `iago@zulip.com` (put in `can_import_history_group` by default as an administrator), member `hamlet@zulip.com`.

## 1. Automated checks

```bash
./tools/lint zerver/lib/history_import zerver/actions/history_imports.py zerver/views/history_imports.py web/src/settings_history_import.ts
./tools/run-mypy
./tools/test-backend zerver.tests.test_history_import_safe_http zerver.tests.test_history_import_remote_archive \
  zerver.tests.test_history_import_matching zerver.tests.test_history_import_writer \
  zerver.tests.test_history_import_views zerver.tests.test_history_import_worker \
  zerver.tests.test_history_import_sources zerver.tests.test_openapi
./tools/test-js-with-node settings_history_import
```
Expected: all pass; coverage of new modules complete (`./tools/test-backend --coverage`).

## 2. Scenario validation (maps to spec)

| # | Scenario | Steps | Expected |
|---|---|---|---|
| A | US1: Slack merge as owner | Log in as desdemona → Organization settings → Import history → Start import → Slack, upload Slack fixture, bot token (test token stubbed) → review preview → Submit | No new realm; imported channels created or merged into existing `#design`-style channel with settings unchanged; messages chronological with existing ones; no "Imported" marker; no emails/push/unread/Mentions; no edit history |
| B | US1: Mattermost and Teams | Repeat with each fixture | Same invariants; Mattermost needs no credentials |
| C | US2: Preview | Create import, wait for notification DM | Preview lists creates/merges (`#x → existing #x`), people matched/new active/new deactivated, volume, role promotions, private-merge exclusions; exclude a channel → absent after run |
| D | US2-5: Bad inputs | Wrong-format archive; invalid token; expired link | Actionable error on the same import; fix without creating another |
| E | US3: Approval | As iago (non-owner) submit; check Notification Bot DMs to owners; approve as desdemona; try second decision | DM with summary+promotions+link; approve succeeds only for owners; second decision rejected showing the first |
| F | US3: Schedule | Schedule 2 minutes ahead, log out | Run starts via `dispatch_history_imports` unattended; schedule in the past at approval → not started, manager notified |
| G | US3-5/6: Update link | Change link to same archive vs. different archive | Same: preview/approval/schedule kept. Different: back to previewing, approval cleared |
| H | US4: People | Org with a deactivated user, a guest, a private channel; export containing them | Deactivated stays deactivated and unsubscribed; role = max(current, mapped); private target gets no new subscribers; placeholder accounts counted |
| I | US5: Files | Export with files on provider host and on a customer-hosted local test server; some missing/too large | Files become uploads owned by sender; token only sent to provider host (assert in test via recording server); failures listed, run completes |
| J | US5-5: Egress policy | Archive/file URLs at `127.0.0.1`, `169.254.169.254`, a redirect to either, and an allowlisted private host | Loopback/metadata always refused (incl. via redirect); private host works only when in `HISTORY_IMPORT_ALLOWED_PRIVATE_HOSTS` |
| K | US6: Progress & summary | Watch Import history page while running; force a failure | Phase counts and queue position; completion DM to manager+owners; failure DM; retry does not duplicate (compare message counts) |
| L | US7: Permissions | Owner, group member, non-member, guest, feature disabled | Matrix in spec FR-035 exactly; only owners change `can_import_history_group` |
| M | R1: Ordering | Realm with messages newer than import; and interleaved case | Order by original time in channel/topic and DM; old permalinks (`near/<old id>`) still resolve; read state preserved |
| N | Edge: crash/restart | Kill worker mid-run (between batches), restart | Retry resumes at next batch; no duplicates; credentials deleted at terminal state |
| O | Cleanup | Reach each terminal state | `credentials_ciphertext` null, archive blob and temp dirs gone; 30-day-old unsubmitted import cancelled by dispatcher |

## 3. Manual UI checks (`.claude/rules/ui-testing.md`, visual-test skill)

Import history page and modal steps in light/dark themes, narrow width, RTL, long channel names, empty/error states, masked link display, timezone display of schedule, group setting dropdown in Organization permissions.

## 4. Docs validation

`./tools/test-help-documentation` / `./tools/lint` pass; new help article rendered; the four `import-from-*` articles link to it and no longer say to email support; API docs examples exercised by `test_openapi`.
