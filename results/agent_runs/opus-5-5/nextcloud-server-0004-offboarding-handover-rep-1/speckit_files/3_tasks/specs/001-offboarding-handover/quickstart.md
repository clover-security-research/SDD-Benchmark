# Quickstart: Validating Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end on a development instance. API shapes are in [contracts/](./contracts/), and stored fields are in [data-model.md](./data-model.md). The contributor should run these scenarios on a live instance themselves, in addition to any automated or agent-run checks (AGENTS.md).

## Prerequisites

- A development checkout of this repository with the app built: `composer install`, `npm ci && npm run build` (or `npm run dev`).
- A running instance with system cron or `occ background-job:worker`, and the notifications app installed (it provides the in-app notification UI). Use [`nextcloud-docker-dev`](https://github.com/juliusknorr/nextcloud-docker-dev) or `php -S` with SQLite.
- The app enabled: `occ app:enable offboarding`.
- Test accounts and groups:

```sh
for u in ana ben carla dora erik; do OC_PASS=Secret-$u-123 occ user:add --password-from-env --display-name "${u^}" --email "$u@example.com" $u; done
occ group:add Sales-North && occ group:adduser Sales-North ben && occ group:adduser Sales-North ana
occ group:add HR-IT && occ group:adduser HR-IT dora
occ config:system:set allow_user_to_change_email --type=boolean --value=false   # admin-set emails count as trusted for HR matching (R15)
```

- In *Administration → Users*, make Ana group admin of *Sales-North*. In *Administration → Administration privileges*, delegate **Offboarding** to *HR-IT*.
- Log in once as Carla. This is needed if server-side encryption is on.

## Automated tests

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php
npm run test -- apps/offboarding
cd build/integration && ./run.sh offboarding_features/   # Behat: HR endpoint, WebDAV preview, cutoff
build/autoloaderchecker.sh
composer run openapi && git diff --exit-code apps/offboarding/openapi.json
```

Expected: everything passes, and `openapi.json` is unchanged after regeneration.

## Scenario 1 – Team lead plans, cutoff runs (US1)

1. As Ben, upload `Sales/Q1 pipeline/forecast.ods`, create a public link to `Sales`, and share `Sales/Q1 pipeline` with Erik.
2. As Ana, open *Users*, then Ben's row → **Start offboarding**. Set the last working day to today, the cutoff time to 2 minutes from now, and the successor to Carla. Save.
   - **Expect**: the plan is shown as `in_handover`, source *manual*, creator Ana. Ben and Carla each get a notification and an email.
3. As Ana, try **Start offboarding** for Dora (not in *Sales-North*) and for `admin`. **Expect**: refused, and no plan is created (`occ offboarding:list` shows none).
4. Wait for cutoff (or run `occ background-job:execute` for `CutoffSchedulerJob`, then `CutoffRunJob`).
   - **Expect**: `occ offboarding:list` shows `completed`. Ben cannot log in. Carla has `Handover from Ben (YYYY-MM-DD)` containing `Sales/…`. The old public link still opens. Erik still sees the share, now owned by Carla. Carla is a member of *Sales-North*. Ben's out-of-office names Carla. Ana and Carla receive the report and can download the PDF.

## Scenario 2 – Successor preview (US2)

1. Create a plan for Ben with a cutoff next week, successor Carla.
2. As Carla, open Files and check WebDAV: `curl -u carla:… -X PROPFIND "$BASE/remote.php/dav/files/carla/" -H 'Depth: 1'`.
   - **Expect**: the folder `Handover from Ben` is listed.
3. Try to write: `curl -u carla:… -T x.txt "$BASE/remote.php/dav/files/carla/Handover%20from%20Ben/x.txt"`. **Expect**: `403`. Also try rename, move and delete in the web UI. **Expect**: all refused.
4. As Carla, share a preview file with Erik read-only. **Expect**: success. Then try a public link, edit permission, or re-share permission. **Expect**: refused.
5. As Ben, delete a non-personal file. As Carla, open *Deleted files of Ben*. **Expect**: the file is listed and can be opened, but there is no restore or delete.
6. Cancel the plan. **Expect**: the folder is gone for Carla, and Erik's share from the preview is removed.

## Scenario 3 – Personal folders (US3)

1. With an open plan, as Ben: open *Personal settings → My offboarding*. **Expect**: date, successor, message, status, summary, and the notice that the successor can see non-personal files, deleted files and versions.
2. Mark `Private` as personal (file action or settings). Try to mark the home root, a file, and a folder shared with Ben. **Expect**: the first works and the others are refused.
3. As Carla in the preview, and as Ana or Dora on the plan: **Expect**: `Private` is not visible by listing, search, direct WebDAV path (`404`) or file ID. The plan shows only "1 personal folder, <size>".
4. As Ben, download the personal ZIP. **Expect**: it contains `Private/…`. Call the same URL as Carla. **Expect**: `404`.
5. Add a note on `Sales` that contains `<b>hi</b>`. As Carla, open the sidebar on `Sales` in the preview. **Expect**: the literal text `<b>hi</b>` is shown, not bold.
6. Run cutoff. **Expect**: `Private` is not in Carla's handover folder, not in Ben's trash (`occ trashbin:list ben` or the DB), and not in Ben's versions. The report shows the personal count and size only.

## Scenario 4 – HR connector (US4)

1. As Dora: *Administration → Offboarding → HR connectors → New*. Use product *generic* and allowed host `localhost:9999`, with **Allow local addresses** ticked for this local test. Copy the secret and connector ID (`CID`). Start a receiver: `python3 -m http.server 9999` (any 2xx or 501 shows attempts in the log).
2. Send an unsigned `leaver.created`. **Expect**: `202 {"status":"sample"}`, a sample in the delivery log, and no plan.
3. Send the same event signed (see the shell example in [contracts/hr-connector-api.md](./contracts/hr-connector-api.md)). **Expect**: `202` with `plan_id`. The connector is now *Live*. The plan is labelled "From HR (generic)".
4. Resend the same `event_id`. **Expect**: `200` with the same `plan_id`.
5. Send unsigned, wrong-signature, and timestamp `now-301` events. **Expect**: `401` for each, and the log shows `rejected` with the reason.
6. Send `leaver.updated` with a new date, then `leaver.cancelled`. **Expect**: the plan changes, then becomes `cancelled`. Callback attempts appear in the log.
7. Send an event for `admin@example.com`. **Expect**: `unmatched` / `protected_account`.
8. Poll with a signed GET. **Expect**: status, plus `last_callback.at` and `http_status` without a body. An unsigned poll returns `401`.
9. Rotate the secret, then send with the old secret. **Expect**: `401`. The new secret works, and the state is still *Live*.

## Scenario 5 – Admin operations (US5)

1. As Dora (offboarding admin), change the default cutoff time to 17:00. Create a plan. **Expect**: cutoff is at 17:00.
2. Turn off *Team leads can start offboarding*. As Ana, try to create or edit a plan. **Expect**: refused. Existing plans are unchanged.
3. Force a failure: set Carla to disabled while a plan's cutoff runs (or make the successor's home read-only). **Expect**: the plan is `failed` at that step. Fix the cause, then run `occ offboarding:retry <id>`. **Expect**: it resumes at the failed step and reaches `completed`, and the report lists the retried step.
4. Check `data/audit.log` (`occ app:enable admin_audit`). **Expect**: entries for create, update, cancel, cutoff start, each step, retry, and connector create, pause, rotate and delete. No secret appears.

## Cleanup

```sh
occ app:disable offboarding
for u in ana ben carla dora erik; do occ user:delete $u; done
occ group:delete Sales-North; occ group:delete HR-IT
```
