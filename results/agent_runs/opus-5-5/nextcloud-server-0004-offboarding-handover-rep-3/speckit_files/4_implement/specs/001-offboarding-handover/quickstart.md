# Quickstart: Validating Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature end to end on a local development instance. It does not replace the automated tests. Every runtime change must also be validated on a live instance by the human contributor (AGENTS.md).

## Prerequisites

- A Nextcloud 36 development checkout (this repository) with dependencies installed (`composer install`, `npm ci`), and a working instance (SQLite is fine. Use PostgreSQL for the concurrency checks).
- The **notifications** app installed (for in-app notifications) and a mail catcher (for example Mailpit) configured as SMTP.
- System cron, or run `php cron.php` manually after waiting for cutoff times.
- `curl`, `openssl` and `jq` for the HR connector checks.

## Setup

```sh
npm run build                              # builds apps/offboarding/src entries
php occ app:enable offboarding
php occ background-job:list | grep -i offboarding   # CutoffSchedulerJob, PersonalReminderJob, CallbackDeliveryJob

# Test accounts
for u in ana ben carla dave; do OC_PASS=Test-Pass-123 php occ user:add --password-from-env --email "$u@example.com" "$u"; done
php occ group:add sales-north && php occ group:add sales-south && php occ group:add lecturers-c
php occ group:adduser sales-north ana && php occ group:adduser sales-north ben
php occ group:adduser sales-south ben
# make ana group admin of sales-north (provisioning API; there is no occ command for this)
curl -s -u admin:"$ADMIN_PASS" -H 'OCS-APIRequest: true' -X POST \
  http://localhost/ocs/v2.php/cloud/users/ana/subadmins -d groupid=sales-north
php occ group:adduser sales-north carla       # carla shares with ben from inside his group
                                              # dave is outside ben's groups
```

Log in once as each user so the home folders exist (the transfer needs it when encryption is enabled).

## Automated tests

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php
npx vitest run apps/offboarding
cd build/integration && ./run.sh offboarding_features
build/autoloaderchecker.sh && build/openapi-checker.sh
```

Expected: all green. `OwnershipTransferServiceTest` still passes unchanged for the default parameters (non-goal: command behaviour unchanged).

## Scenario 1 – Team lead plan and full cutoff (US1, US4)

1. As **ben**: upload files to `Projects/`, create a public link on `Projects/report.pdf`, share `Projects/` with **dave**. As **carla** and **dave**, each share a file with **ben**.
2. As **ana**, go to **Accounts**, then choose **Start offboarding** on **ben**. Pick today as the last working day, successor *Me*, and add a message.
   - Expected: plan `in_handover`, source `manual` (`GET /ocs/v2.php/apps/offboarding/api/v1/plans/by-leaver/ben`). Ben gets a notification and an email. Ana gets "named as successor".
3. Negative: as **ana**, try `POST /plans` for **admin** or for a user outside `sales-north` → `403`, and no row in `oc_offboarding_plan`. Try it for **ana** herself → `400 self_offboarding`.
4. Re-submit the plan for ben with another date → `200`, same plan ID (one open plan).
5. Run `php cron.php` twice (the scheduler queues, then the run executes), or `php occ background-job:execute <id> --force-execute`.
   - Expected: ben is disabled, and his browser session is logged out. `GET /plans/{id}` shows every step `done` in order. Ana's Files has *Handover from ben (YYYY-MM-DD)*. The public link from step 1 still serves the file. Dave still sees `Projects/`, now shared by ana. Carla's share now targets ana. Dave received a *Re-share with successor* notification. Ana is a member of `sales-north` and `sales-south` only if she administers them (`sales-south` is listed under "not handed over" because a team lead created the plan). Ben keeps his memberships. Ben's out-of-office (`/ocs/v2.php/apps/dav/api/v1/outOfOffice/ben/now`) names ana. Ana received the report (in-app, email, PDF or print view).
6. Click **Re-share with successor** as dave → a new share to ana exists.
7. `php occ offboarding:plan:list` shows the plan `completed`. `data/nextcloud.log` / `audit.log` has plan-created, cutoff-started and per-step entries without secrets or folder names.

## Scenario 2 – Personal folders (US2)

1. Create a new plan for **carla** (successor **ana**, last working day in 10 days).
2. As **carla**: in Files, use **Mark as personal** on `Private/` and on `Projects/2019 personal review/`. Try it on a folder shared with her → refused.
3. Delete a file inside `Private/`, then rename `Private/` to `Private2/`.
4. As **ana** (successor) and as admin: `GET /plans/{id}` shows only `personalSummary: {count: 2, totalSize: …}`. Browse the preview, *Deleted files*, search and versions. Nothing from `Private2/` or `2019 personal review` is visible. `GET` on a guessed path returns `404`.
5. As **carla**: **My offboarding** → **Download personal folders** gives a ZIP with both folders.
6. Set the cutoff to now (`PUT /plans/{id}` `lastWorkingDay=today`) and run cron. Expected: the personal folders, the deleted file and their versions are gone from carla's storage and trash. They are not in ana's handover folder. Mark, unmark and ZIP now return `409`.
7. Reminder: create a plan with the last working day in 2 days → the leaver gets the reminder immediately (or at the next `PersonalReminderJob` run).

## Scenario 3 – Preview and notes (US3)

1. With an open plan (leaver **ben**, successor **ana**), ben writes a note on `Projects/`.
2. As **ana**: the *Handover from ben* folder is in the root on web and over WebDAV (`PROPFIND /remote.php/dav/files/ana/`). It reflects a new upload by ben. `PUT`/`MKCOL`/`DELETE`/`MOVE` inside it return `403`. The sidebar of `Projects/` shows the note as plain text (try `<b>x</b>`: rendered literally).
3. Share `Projects/` from the preview with **dave** → created. A public link or mail share → refused with the internal-shares message.
4. Change the successor to **carla** → ana's preview and dave's share from it disappear. Carla now has the preview.
5. Run cutoff → the preview is gone, and *Handover from ben (date)* is in carla's root, with any preview shares carla made still active.

## Scenario 4 – HR connector (US6)

1. As admin (or a member of the delegated offboarding admin group): **Administration → Offboarding → HR connectors → Add**. Copy the secret (shown once) and the event URL (`…/api/v1/hr/<publicId>/events`). The state is **Setup**.
2. Unsigned event in Setup:
   ```sh
   curl -s -X POST "$EVENT_URL" -H 'Content-Type: application/json' --data '{"event_id":"x1","type":"leaver.created","employee":{"email":"dave@example.com"},"last_working_day":"2030-01-01","successor":{"email":"ana@example.com"}}'
   ```
   Expected: `202 {"status":"unverified"}`, the delivery log shows it as unverified, and no plan exists for dave.
3. Signed event (see the signing example in [contracts/hr-connector-api.md](./contracts/hr-connector-api.md)) → `202` with `plan_id`. The connector is **Live**. The plan is labelled *From HR (<product>)*. Resend the same `event_id` → `200 duplicate`.
4. Unsigned event while Live → `401`. Signed with a timestamp 10 minutes old → `401`, and the log reason is `timestamp_skew`.
5. Callbacks: set the default callback URL to a request-bin on an allowed https host. Change the plan's date → a signed callback `{event_id, plan_id, status, step, message}` arrives. Set an event `callback_url` on another host → the default is used and the log shows `callback_url_mismatch`. Set the default to `https://127.0.0.1/` without *allow local* → delivery fails (blocked) and is retried per schedule (`callback_attempts` grows).
6. Polling: signed `GET …/events/<event_id>` → payload + last callback status + ≤ 2 KB excerpt. Unsigned → `401` in Setup and Live.
7. Pause the connector → events and polls return `423`. `php occ offboarding:connector:list` shows the state. The secret is not printed.

## Scenario 5 – Failure and retry (US1.6)

1. Create a plan whose successor never logged in, with server-side encryption enabled (or disable the successor right before cutoff).
2. Run cron → the plan is `failed` at `transfer_files`, and the creator and offboarding admins are notified.
3. Fix the successor (enable, or change it with `PUT /plans/{id}` `{successor}`) and run `php occ offboarding:plan:retry <id> --now` → `disable` and `delete_personal` are not re-run (attempts stay 1), and the remaining steps complete.
4. Concurrency: queue two `ExecuteCutoffJob`s for one due plan and run two `cron.php` processes in parallel (PostgreSQL) → exactly one run executes, and the other logs "already claimed".
