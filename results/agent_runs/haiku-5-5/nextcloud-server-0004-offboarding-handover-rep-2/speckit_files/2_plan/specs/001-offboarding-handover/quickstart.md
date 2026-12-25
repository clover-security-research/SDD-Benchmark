# Quickstart: validate Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/) | **Data**: [data-model.md](data-model.md)

This guide proves the feature works end to end on a live instance. It is a run guide: the rules are in the spec and the contracts, and the implementation is in the tasks. Use it for the manual validation AGENTS.md requires before a PR is opened, and again after each delivery slice (plan.md).

## 1. Prerequisites

- A Nextcloud 36 development instance from this checkout, on SQLite (fast) and once on PostgreSQL (migrations).
- PHP 8.3, Composer, Node.js for the frontend build.
- Accounts: `admin` (instance admin), `lead` (team lead of group `sales`), `leaver` (member of `sales` and `groupA`, admin of `groupA`), `successor` (enabled), `colleague` (member of `sales`), `outsider` (no shared group).
- One disabled account `old` for the refusal test.
- The `offboarding` app enabled.
- Two Nextcloud instances for the federated share check (optional, step 7).
- Mail configured to a local SMTP catcher (for notifications and the report).

## 2. Setup commands

```bash
# from the repository root
composer install
npm ci
npm run build
./occ app:enable offboarding
./occ offboarding:list
```

`./occ offboarding:list` on a fresh instance prints an empty table and exits `0` (contracts/cli.md).

Set the schedule for background jobs to run more often while testing:

```bash
./occ background:cron           # ensure cron mode, then run cron.php every minute
php -f cron.php
```

## 3. Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding
```

Both must pass. Run the autoloader check after adding any PHP file:

```bash
build/autoloaderchecker.sh
```

## 4. Scenario A: start a planned offboarding (US1)

1. As `lead`, open `leaver`'s account in the Users settings. Click "Start offboarding".
2. Choose last working day = 7 days from today, successor = `successor`, cutoff = default `18:00`. Save.
3. **Expect**: plan listed with status `scheduled`, source `manual`, cutoff 18:00 on the last working day.
4. **Expect**: `leaver` gets an in-app notification and an email. `successor` gets an in-app notification naming them as successor.
5. As `leaver`, open Personal settings, "My offboarding". **Expect**: date and successor shown.
6. As `outsider`, try `POST /ocs/v2.php/apps/offboarding/api/v1/plans` for `leaver`. **Expect**: `403`, no notification sent.
7. As `lead`, start again for `leaver` with a different successor. **Expect**: the same plan is updated, no second plan (FR-003).
8. As `lead`, set successor = `leaver`. **Expect**: `422`. Set successor = `old`. **Expect**: `422`.
9. Check `./occ offboarding:list`. **Expect**: one row with the updated successor.
10. Set `team_leads_can_start_offboarding` off in admin settings. As `lead`, try again. **Expect**: `403`. As `admin`, still allowed.

## 5. Scenario B: successor preview (US2)

1. Log in as `successor` on the web interface. **Expect**: folder "Handover from leaver" in the root of Files.
2. Open it. **Expect**: `leaver`'s current files and folders.
3. As `leaver`, add a file. Refresh as `successor`. **Expect**: the new file is visible without delay.
4. As `successor`, try to rename, move, edit, delete or restore an item in the preview (web and WebDAV, for example `curl --request MOVE` against the preview path). **Expect**: refused each time.
5. As `successor`, share an item from the preview with `colleague`. **Expect**: share created and recorded.
6. As `leaver`, delete a file. As `successor`, open the preview's deleted files area. **Expect**: the file is listed (see research R2 open item; if not listed, the gap is recorded and the feature is not complete).
7. As `outsider`, check Files root. **Expect**: no handover folder.
8. Cancel the plan as `lead`. As `successor`, refresh. **Expect**: preview folder gone.

## 6. Scenario C: personal folders (US4)

1. As `leaver`, mark a nested folder `Private/2026` as personal (API in contracts/web-api.md, or the Files context menu).
2. As `lead`, view the plan. **Expect**: only "1 personal folder, N bytes". No names.
3. As `successor`, view the plan. **Expect**: the same count and size only.
4. As `leaver`, download the ZIP. **Expect**: one ZIP containing the marked folder.
5. As `leaver`, add a note to a folder. As `successor`, open the matching folder in the preview. **Expect**: the note in the Files sidebar.
6. Simulate three days before cutoff. **Expect**: reminder sent to `leaver` (FR-020).

## 7. Scenario D: cutoff (US3, US5, US6)

Prepare: `leaver` has files, a public link, a user share, a group share, a mail share, a federated share (optional), an incoming share from `colleague` (group member) and one from `outsider` (not a group member).

1. Set the plan cutoff to a time in the past (or advance the clock), then wait for the next background run (about 5 minutes; with cron each minute, faster).
2. **Expect** after the run: `leaver` cannot log in; sessions, app passwords and remembered logins revoked (US3 scenario 1).
3. **Expect**: no files remain in `leaver`'s Files. Everything is under `successor`'s Files in "Handover from leaver (YYYY-MM-DD)". Personal folders are absent from the successor's Files, from `leaver`'s deleted files and from versions (SC-004).
4. **Expect**: each share still resolves for its recipient. The public link URL works unchanged. Shares now show `successor` as owner (SC-003).
5. **Expect**: the incoming share from `colleague` now belongs to `successor`. The share from `outsider` is unchanged, and `outsider` is notified with "Re-share with successor" (US3 scenario 5).
6. **Expect**: `successor` is in `sales` and `groupA` and is admin of `groupA`. `leaver` remains in both groups. `admin` is not handed over, and the report says so if `leaver` was an instance admin (US5).
7. Send an email to `leaver`. **Expect**: out-of-office reply naming `successor`, no end date (US3 scenario 6).
8. **Expect**: creator and successor each receive the report in-app and by email. Counts match the transfer (SC-009). Check via `GET /plans/{id}/report`.
9. **Expect**: `./occ offboarding:list` shows `completed`. The admin audit log has an entry for each step (FR-051, SC-010).

## 8. Scenario E: failure and retry (US3 scenario 8, 9)

1. Create a plan with a file the successor cannot receive (for example, make `successor` storage quota full), then run cutoff.
2. **Expect**: plan `failed`, failed step shown, later steps not run.
3. Free the quota. Run `./occ offboarding:retry <planId>`.
4. **Expect**: cutoff resumes from the failed step. Completed steps (disable, remote wipe, personal delete) are not repeated. No file is moved twice (check the file ID list in the step items). Report lists the step and its attempt count.

## 9. Scenario F: HR connector (US7)

Create a connector in the admin settings. Note its state (Setup) and secret (shown once).

1. Send `leaver.created` without a signature to the event URL. **Expect**: `202`, plan created labelled as from the connector.
2. Send the same `event_id` again. **Expect**: `200`, no second plan.
3. Send a `leaver.created` event with a valid signature. **Expect**: connector moves to Live.
4. In Live, send an event with a wrong signature. **Expect**: `401`, nothing stored as processed.
5. Send an event with a timestamp six minutes old and a valid signature. **Expect**: rejected.
6. Send an event with an unknown `successor_email`. **Expect**: stored as `unmatched`, shown in the delivery log, no plan changed.
7. Send `leaver.updated` for an open plan. **Expect**: date and successor updated.
8. Send `leaver.cancelled`. **Expect**: plan cancelled. A callback is posted to the callback URL (run a local receiver), and a failed receiver (return `500`) shows retries and then the `last_callback` result on `GET .../events/{eventId}`.
9. Pause the connector and send an event. **Expect**: refused (`403`), not processed.
10. Rotate the secret. **Expect**: connector remains Live. Events signed with the new secret are accepted; events signed with the old secret are rejected.
11. Send a test event from the admin view. **Expect**: processed through the same path, shown as a test in the delivery log.

## 10. Scenario G: delegated admin (US8)

1. As `admin`, delegate the Offboarding section to a group `hr-it`.
2. As a member of `hr-it` who is not an instance admin, open Administration settings. **Expect**: Offboarding section visible; unrelated admin settings not changeable.
3. Create a connector, send a test event, view the delivery log, and retry a failed plan. **Expect**: all succeed.

## 11. Live validation checklist for the PR

Record in the PR description (AGENTS.md disclosure applies):

- [ ] Scenario A passes on SQLite and PostgreSQL.
- [ ] Scenario B: preview read-only through web and WebDAV.
- [ ] Scenario C: personal folder rules and ZIP.
- [ ] Scenario D: cutoff end to end, counts match.
- [ ] Scenario E: failure and retry, no duplicate moves.
- [ ] Scenario F: connector signature, replay, callbacks.
- [ ] Scenario G: delegated section.
- [ ] Security review of the connector and callback paths completed before release (spec assumptions).
