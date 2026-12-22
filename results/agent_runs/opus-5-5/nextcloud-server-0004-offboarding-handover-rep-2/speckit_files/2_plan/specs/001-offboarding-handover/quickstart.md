# Quickstart: Validating Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end-to-end on a live development instance. It is not an implementation guide. Implementing agents and the human contributor should both run it (AGENTS.md: "validate on a live Nextcloud instance").

## Prerequisites

- A Nextcloud 36 dev checkout with `3rdparty` initialised (`git submodule update --init`), plus PHP 8.3+ and Node 24.
- Frontend build: `npm ci && npm run build` (or `npm run dev`).
- Instance set up with SQLite or PostgreSQL, with the mail catcher configured (`mail_smtpmode=smtp` to e.g. Mailpit) so the emails can be checked.
- Background jobs set to cron: `occ background:cron`. Trigger them manually with `php -f cron.php`.
- App enabled: `occ app:enable offboarding` (it is enabled by default on fresh installs).

### Fixture accounts

```bash
export OC_PASS=Test1234!pass
occ user:add --password-from-env --display-name="Ana" ana
occ user:add --password-from-env --display-name="Ben" ben
occ user:add --password-from-env --display-name="Carla" carla
occ user:add --password-from-env --display-name="Dana" dana   # non-groupmate sharer
occ group:add sales-north; occ group:add sales-south
occ group:adduser sales-north ana; occ group:adduser sales-north ben
occ group:adduser sales-south ben
occ group:addsubadmin sales-north ana    # Ana = team lead of Sales-North
occ user:setting ben settings email ben@example.org
occ user:setting ana settings email ana@example.org
```

As Ben, create `Projects/Q1 pipeline/forecast.xlsx`, `Private/diary.txt`, `Projects/2019 personal review/notes.md`, and `Old/deleted.txt`, then delete `Old/deleted.txt`. Also create:
- a public link on `Projects`;
- a user share of `Projects/Q1 pipeline` with Carla;
- a share of `Private/diary.txt` with Carla.

As Dana, share a folder with Ben. As Ana, share a folder with Ben (Ana is a groupmate).

## Automated test runs

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php   # FR-037 regression
npx vitest run apps/offboarding
cd build/integration && ./run.sh offboarding_features/   # Behat: HR endpoints + cutoff e2e
build/autoloaderchecker.sh && composer run openapi      # regenerates and diffs openapi.json
composer run psalm && composer run cs:check
```

Expected: all green. The OpenAPI check shows no diff after generation.

## Validation scenarios

Each scenario lists the spec items it proves. It also refers to the contract that defines the expected responses instead of repeating them.

### Q-01 Team lead creates a plan (US1 AS1–4, SC-001)
1. Log in as **ana** → Settings → Accounts → Ben → **Start offboarding**. Pick last day = today + 4, successor = *Me* (listed first), and a message.
2. Expect status *in handover* and a cutoff at 18:00 instance time. Ben and Ana each get a notification and an email. Ben sees **My offboarding**.
3. Try Carla: the action is unavailable. A direct `POST /plans` with `leaver=carla` as Ana returns `403` ([ocs-api.md](./contracts/ocs-api.md#plans)).
4. As Ben, `POST /plans` with `leaver=ben` returns `403` (FR-012).

### Q-02 Preview (US2, SC-005)
1. As **ana**, open Files: `Handover from Ben/Files` mirrors Ben's files, and `Handover from Ben/Deleted files` contains `deleted.txt.d…`.
2. As Ben, add a file. Ana sees it after a refresh, with no copy.
3. As Ana, try upload, rename, delete and version restore in the preview. Each one is refused. With WebDAV: `curl -u ana:… -X MKCOL …/Handover%20from%20Ben/Files/x` → `403`.
4. As Ana, share `Projects/Q1 pipeline` (preview) with Carla, read-only: this works. A public link or an edit permission is refused (FR-020).
5. As Carla, PROPFIND `/remote.php/dav/files/carla/Handover%20from%20Ben` → `404`.
6. A desktop client logged in as Ana syncs the preview read-only.

### Q-03 Personal folders and notes (US3, SC-005)
1. As Ben, mark `Private` and `Projects/2019 personal review` as **Personal**, then write a note on `Projects/Q1 pipeline`.
2. As Ana:
   - the preview hides both folders;
   - `Deleted files` hides items that came from them;
   - opening `/f/<fileId of Private>` and DAV by file ID gives `404`;
   - unified search for "diary" finds nothing;
   - the plan summary shows only "2 personal folders, N KB".
3. Ana sees the note in the sidebar of `Q1 pipeline`.
4. As Ben, **Download personal folders** gives one ZIP containing both folders.
5. Set the cutoff to now+3 days − 1 minute and run cron: Ben gets the reminder.

### Q-04 Cutoff (US1 AS7–11, US4, US5, SC-002, SC-004)
1. Edit the plan's cutoff to *now* and confirm the immediate-effect prompt. Run `php -f cron.php` until `occ offboarding:plan:list` shows `completed` (two runs at most).
2. Verify:
   - Ben cannot log in. His app password returns `401`. A device token marked for wipe receives a wipe on its next request.
   - Ana's Files contains `Handover from Ben (YYYY-MM-DD)` with everything except the personal folders, with the note still in the sidebar.
   - The public link URL from setup still opens. Carla still has `Q1 pipeline` (now owned by Ana), and Carla's preview share still works.
   - The `Private/diary.txt` share with Carla is gone. Ben's trash and versions contain nothing from the personal folders.
   - Ana's share to Ben (groupmate) now targets Ana. Dana got a **Re-share with successor** notification, and the action shares the folder with Ana with Ben's permissions.
   - Ana is in `sales-north` (Ana administers it). `sales-south` is listed as "needs an administrator" because Ana does not administer it. Ben's memberships are unchanged.
   - The out-of-office data for Ben (row in `oc_dav_absence`, or the absence shown in Ana's calendar/Mail as Ben's OOO reply) shows an absence from cutoff, with no practical end, and Ana as replacement.
   - Ana receives the report notification and email. The PDF downloads and shows the counts.
   - The admin audit log (`data/audit.log`) has the plan and step entries.
3. Repeat with a plan created by the instance admin: both groups are handed over, and Ana becomes group admin wherever Ben was.

### Q-05 Failure, successor fix and retry (US7 AS1–2, FR-035, R-02)
1. As admin, create a plan for Ben with Carla as successor, then `occ user:disable carla`. Expect an immediate warning notification to the creator and admins.
2. Set the cutoff to now and run cron. The plan is *failed* at step 3 with reason `successor_unavailable`, Ben's account is already disabled, and the creator and admins are notified.
3. As Ana (team lead), `PUT /plans/{id}` returns `403`, and `POST /plans/{id}/retry` returns `403`.
4. As admin, `PUT /plans/{id}` with `{lastWorkingDay}` returns `409 plan_locked`. `PUT /plans/{id}` with `{successor: "ana"}` returns `200`, and the plan is still `failed`.
5. Run `occ offboarding:plan:retry <id>`, then cron. The run resumes at step 3, step 1 keeps `attempts=1`, the plan completes, and the report lists step 3 under retried steps.

### Q-06 HR connector (US6, SC-009)
Use [contracts/hr-connector-api.md](./contracts/hr-connector-api.md) for headers and payloads. A local signing helper:

```bash
sign() { # $1 secret, $2 method, $3 path, $4 body
  ts=$(date +%s); sig=$(printf '%s\n%s\n%s\n%s' "$ts" "$2" "$3" "$4" | openssl dgst -sha256 -hmac "$1" -hex | sed 's/^.* //')
  echo "-H X-Offboarding-Timestamp:$ts -H X-Offboarding-Signature:sha256=$sig"; }
```

1. As admin, create a connector (product *SuccessFactors*, default callback `https://hr.test/cb`, and `allowInternal` on if your mock runs on localhost). The secret is shown once, and the state is *Setup*.
2. Send an unsigned event: `202 dry_run`. The delivery log shows the match result. No plan exists.
3. Send a signed `leaver.created` for ben/ana: `202 accepted` with a `planId`. The connector becomes *Live*, and the plan is labelled *From HR (SuccessFactors)*.
4. Replay the same eventId: `200 OK duplicate`. A stale timestamp (−6 min) or a future one (+6 min) gives `401`. An unsigned event now gives `401`.
5. Send `leaver.updated` with a new date: the plan is updated and the callback is received by the mock with a valid signature. Then send `leaver.cancelled`: the plan is cancelled.
6. Poll `GET …/events/<eventId>`, signed: the payload contains `lastCallback`. Unsigned: `401`.
7. Set the callback URL in a payload to `http://169.254.169.254/` with `allowInternal` off: the attempt is logged as blocked and no request is made. A mock that redirects to a non-permitted host: the redirect is not followed.
8. Make the self-set email `carla@x` the successor email (unverified, user can edit email): the event is `unmatched`.
9. Pause: `403`. Rotate the secret while Live: the connector stays Live, the old secret gives `401`, and the new one works.

### Q-07 Delegation and settings (US7 AS3–5)
1. Add group `hr-it` and delegate the **Offboarding** admin section to it. A member can manage all plans and connectors, but cannot open other admin sections or offboard an instance admin.
2. Turn off *Team leads can start offboarding*. Ana's account action disappears and `POST /plans` returns `403`, while existing plans continue.

### Q-08 Existing transfer unchanged (FR-037)
`occ files:transfer-ownership carla ana` still creates `Transferred from Carla on <date>` and moves Carla's incoming shares exactly as before. Compare with the output on `main`.

## Expected outcome

Every scenario behaves as described, and no personal-folder name, path or content is observable by any account other than the leaver in Q-02 to Q-04.
