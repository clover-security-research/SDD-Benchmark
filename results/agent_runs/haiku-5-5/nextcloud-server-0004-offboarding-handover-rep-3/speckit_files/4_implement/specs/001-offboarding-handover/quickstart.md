# Quickstart: validating Offboarding and Handover

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [hr-connector-api.md](contracts/hr-connector-api.md), [occ-commands.md](contracts/occ-commands.md)

This guide proves the feature works end to end on a live Nextcloud 36 instance. It lists the setup, the commands, and the expected outcome of each scenario. Behaviour details are in the spec; this guide does not repeat them.

Run these steps after the implementation is merged, or on a development branch. Each scenario maps to a user story in the spec.

## Prerequisites

- A Nextcloud 36 instance from this repository, on SQLite for quick runs and PostgreSQL for a full run.
- PHP 8.3 or later, Node.js and npm, and Composer for the app dependencies.
- The `offboarding` app installed and enabled. The mail reply check (scenario 6) also needs the Mail app on the same instance.
- The `admin_audit` app enabled, so audit entries can be checked.
- A system cron, or a manual `php cron.php` run, to trigger the background jobs. Cutoff runs in a 5-minute background job (plan.md Performance Goals).
- Test accounts (create with `occ user:add`):

```bash
sudo -u www-data php occ group:add Sales-North
sudo -u www-data php occ user:add --display-name="Team Lead" --group="Sales-North" lead
sudo -u www-data php occ group:adminuser Sales-North lead
sudo -u www-data php occ user:add --display-name="Leaver Person" --group="Sales-North" leaver
sudo -u www-data php occ user:add --display-name="Successor Person" --group="Sales-North" successor
sudo -u www-data php occ user:add --display-name="Outsider" outsider
```

`lead` is a team lead (group admin of `Sales-North`), `leaver` is a member of that group, and `successor` is another member.

Put some content in the leaver's Files before you start, so the transfer has something to move:

- A folder `Projects/` with two files.
- A folder `Private/` that you will mark personal in scenario 4.
- A file shared with the leaver by `outsider`, for scenario 5.
- A public link on one of the leaver's files, for scenario 3.

## Setup-time check

```bash
sudo -u www-data php occ app:list | grep offboarding
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding
build/autoloaderchecker.sh
```

**Expected**: the app is listed as enabled; the unit and integration tests pass; the autoloader checker reports no missing classes.

## Scenario 1: start and manage a plan (User Story 1)

1. Log in as `lead` in the web interface. Open the leaver's details and start an offboarding plan. Choose `successor` and set the last working day to a date at least two days away. Leave the cutoff time at its default of 18:00.
2. Save the plan.

**Expected**: the plan shows status `scheduled`, the chosen date and successor, and the time 18:00 in the instance time zone. `leaver` receives an in-app notification and an email that contains `lead`'s message, if one was written.

3. Log in as `outsider` and try to start a plan for `leaver`.

**Expected**: refused. No plan is created. (Permission check runs before the save.)

4. As `lead`, save the plan again with a different date.

**Expected**: the same plan is updated. `occ offboarding:plan:list` shows one open plan for `leaver`, not two.

5. As `lead`, cancel the plan.

**Expected**: the plan disappears from the open list. `leaver`'s account is still enabled.

6. Set the team-lead switch "team leads can start offboarding" to off in the Offboarding admin section. Log in as `lead` and try to start a plan.

**Expected**: refused. Turn the switch back on afterwards.

## Scenario 2: cutoff hands over the account (User Story 2)

1. Start a plan for `leaver` with `successor` as successor and a last working day of today. A plan due today or earlier goes to cutoff on the next run (FR-005).
2. Run the background jobs:

```bash
sudo -u www-data php cron.php
```

3. Check the results:

```bash
sudo -u www-data php occ user:info leaver
sudo -u www-data php occ offboarding:plan:list --status=completed
```

**Expected**:
- `leaver` is disabled and cannot log in. Any open session, app password and remembered login has been ended.
- The leaver's `Projects/` folder appears in `successor`'s Files under a folder named `Handover from Leaver Person (<today's date>)`.
- The `Handover from Leaver Person` preview folder is gone from `successor`'s Files.
- `successor` and `lead` each receive the handover report in-app and by email.
- The admin audit log contains one entry per step, with the actor.

4. To test retry, repeat scenario 2 with a successor whose storage quota is full (set with `occ user:setting successor files quota 1KB`). Run the cron job.

**Expected**: the plan is `failed`, with `failed_step` set to the file step and a reason. After the quota is restored, run:

```bash
sudo -u www-data php occ offboarding:plan:retry <planId>
sudo -u www-data php cron.php
```

**Expected**: the plan completes. Steps completed before the failure are not repeated (their audit entries are not duplicated).

## Scenario 3: shares and public links (User Story 2, scenario 3)

Before cutoff, `leaver` has created a public link on a file and a user share with `outsider`. After cutoff:

**Expected**: the public link keeps the same URL, password and expiry date, and still returns the same content. The user share still works for `outsider`. A share whose recipient is the successor is dropped and listed in the report.

## Scenario 4: successor preview and personal folders (User Stories 3 and 4)

1. Save a plan naming `successor`. Log in as `successor` in the web interface and open Files.

**Expected**: a read-only folder named `Handover from Leaver Person` appears in the root within one minute. Desktop and mobile clients show the same folder after a sync.

2. As `leaver`, mark `Private/` as personal, then add a nested folder under it, and mark the nested folder too.

**Expected**: `Private/` disappears from the preview as soon as it is marked (FR-016). As `successor` and `lead`, the plan view shows a count and total size of personal folders only, never their names (FR-019).

3. As `successor`, try to rename, move, edit or delete a file in the preview.

**Expected**: each attempt is refused.

4. As `successor`, share a preview item with a colleague. Then try to create a public link on a preview item.

**Expected**: the user share is created. Creating a public link is refused (Assumptions).

5. As `leaver`, write a note on `Projects/`. As `successor`, open `Projects/` in the preview.

**Expected**: the note appears in the Files sidebar for that folder.

6. Run cutoff (scenario 2) and check: `Private/` and its nested folder are gone from the leaver's storage, including their deleted files and versions, and are not in any trash (FR-018).

**Known gap**: trash and versions in the preview depend on research item R-03. If the trash and versions of non-personal files are not shown in the preview, record this in the test result. It is a planned follow-up, not a regression.

## Scenario 5: re-share with successor (User Story 5)

1. `outsider` shared a file with `leaver` (not in their group). Run cutoff.

**Expected**: `outsider` receives a "Re-share with successor" notification. `leaver`'s access to the file has ended, and the notification remains until dismissed.

2. As `outsider`, choose "Re-share with successor".

**Expected**: `successor` receives the same file with the permissions `outsider` originally gave `leaver`, in one step.

3. Before choosing, check the notification remains after a day, and the leaver's access still ends at cutoff.

## Scenario 6: out-of-office reply (User Story 2, scenario 6)

This check depends on research item R-08(a): the reply is sent by the Mail app, not by this repository.

1. Send an email to `leaver` from `outsider` (or any external test sender) after cutoff.

**Expected**: the sender receives an out-of-office reply that names `successor` as the replacement, with no end date.

If the reply is not sent to a disabled account, record the result. The out-of-office step itself can still be verified in the Absence settings of the leaver's account.

## Scenario 7: HR connector (User Story 6)

1. As an instance admin, open the Offboarding section and create a connector. Copy the event URL and the secret (shown once).
2. In **Setup**, send an unsigned `leaver.created` event with the matching leaver and successor emails, using the `curl` example in [hr-connector-api.md](contracts/hr-connector-api.md) without the signature headers.

**Expected**: the event is accepted with `202` and a plan ID. The plan is labelled with the connector as its source and flagged unverified. The plan does not run cutoff until an admin confirms it (FR-043).

3. Send the same `event_id` again.

**Expected**: `200`, nothing changes, no second plan.

4. Send a signed `leaver.updated` with a new date.

**Expected**: the connector moves to **Live** (FR-044). The plan's date is updated.

5. Send an event with a timestamp six minutes old.

**Expected**: `401` in Live. Nothing is stored as processed.

6. Pause the connector and send an event.

**Expected**: `503`. Plans already created keep running.

7. Send a signed `leaver.cancelled`.

**Expected**: the plan is cancelled. The connector remains in its state.

## Scenario 8: callbacks and polling (User Story 7)

1. Create an HR-sourced plan with a callback URL pointing to a test receiver you control, such as a local HTTP listener. Signed events are required for the callback URL to be honoured (FR-048).

**Expected**: the receiver gets a POST on each status change, with `event_id`, `plan_id`, `status`, `step` and `message`.

2. Make the receiver return `500`.

**Expected**: retries at about 1, 5 and 15 minutes, then hourly, for 24 hours (FR-049). Check the last attempt in the delivery log.

3. Call the status URL for the event with a valid signature.

**Expected**: the same data as a callback, plus the time, HTTP status and first 2 KB of the response body of the last attempt (FR-050).

## Scenario 9: administration and audit (User Story 8)

1. Delegate the Offboarding section to a group. Log in as a member of that group.

**Expected**: the member can manage plans, connectors and the delivery log, but not other administration settings (FR-051).

2. Check the admin audit log after any plan change, cutoff step, or connector action.

**Expected**: each entry names the actor or the connector (FR-053, SC-010).

## Cleanup

```bash
sudo -u www-data php occ user:delete leaver
sudo -u www-data php occ user:delete successor
sudo -u www-data php occ user:delete lead
sudo -u www-data php occ user:delete outsider
sudo -u www-data php occ group:delete Sales-North
```

## What this guide does not cover

- Load and performance at scale (SC-002, SC-007). These need a separate load test.
- Telemetry (FR-055). The mechanism is an open item (research R-11).
- Groupware data (Mail, Calendar, Contacts, Deck, Talk) other than the out-of-office reply. It is out of scope for this release (spec Scope).
