# Quickstart: validating Offboarding and Handover

A run guide for proving the feature end to end on a development instance. Interfaces are described in [contracts/](./contracts/); entities in [data-model.md](./data-model.md).

## Prerequisites

- This checkout with dependencies: `git submodule update --init` (the `3rdparty` submodule), `composer install`, `npm ci && npm run build`.
- A running development instance (PHP 8.3, SQLite or PostgreSQL), installed as administrator `admin`.
- Background jobs set to cron; run them on demand with `php cron.php`.
- Outbound email pointing at a local mail catcher.
- Apps enabled: `offboarding` (default), `files_sharing`, `files_trashbin`, `files_versions`, `admin_audit`, `notifications`.

## Test accounts

```bash
export OC_PASS=Offboard-Test-1
for u in ana ben carla dora erik; do php occ user:add --password-from-env "$u"; done
php occ group:add sales-north && php occ group:add all-staff
php occ group:adduser sales-north ben && php occ group:adduser sales-north dora
for u in ana ben carla dora erik; do php occ group:adduser all-staff "$u"; done
```

Make `ana` group administrator of `sales-north` in Accounts. Give `ben` an email address as `admin`. As `ben`: upload `Work/plan.md`, `Private/payslip.pdf`, `Projects/2019 personal review/notes.md`; edit and delete one file; create a public link on `Work`; share `Work/plan.md` with `dora`. As `dora` and as `erik`: share one file each with `ben`.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding     # app unit and database tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php   # transfer still behaves as before
npm run test -- apps/offboarding                        # component tests
npm run playwright -- tests/playwright/e2e/offboarding  # P1 journeys
composer run psalm && composer run cs:check && composer run openapi
build/autoloaderchecker.sh
```

Expected: all green; `openapi.json` of the app is up to date.

## Scenario 1 — Start, change, cancel (Story 1)

1. As `ana`: Accounts → Ben → **Start offboarding**, last working day in two weeks, successor *Me*.
   Expect: plan "in handover", cutoff 18:00 instance time; `ben` gets a notification and an email; plan visible under *My offboarding* for `ben`.
2. As `ana`: try the same for `carla` through the API ([ocs-api.md](./contracts/ocs-api.md)). Expect `404`, identical to a request for a non-existent account.
3. As `ben`: `POST /plans` for himself. Expect refusal.
4. Turn off *Team leads can start offboarding*; as `ana` repeat step 1 for `dora`. Expect: no action offered, request refused. Turn it back on.
5. As `ana`: change the date, then cancel. Expect: notifications to `ben`; `ben`'s account, files, shares and groups unchanged; `php occ offboarding:list --status=cancelled` shows the plan.

## Scenario 2 — Personal folders (Story 3)

1. Start a plan as in scenario 1. As `ana`, check Files: no *Handover from Ben* yet (head start).
2. As `ben`: *My offboarding* → mark `Private` and `Projects/2019 personal review`; try to mark the file `erik` shared. Expect: refused. Download the ZIP: contains both folders only. Confirm personal folders.
3. As `ana` and as `admin`: view the plan. Expect: "2 personal folders" and a size, nothing else.
4. Check the audit log and `ana`'s activity for the strings `Private` and `payslip`. Expect: none.

## Scenario 3 — Preview (Story 4)

1. As `ana` (web, and one sync client if available): *Handover from Ben* shows `Work` and `Projects` without `2019 personal review`, no `Private`, nothing `erik` or `dora` shared with `ben`; a *Deleted files* subfolder shows the file `ben` deleted; the edited file offers its earlier version.
2. As `ana`: upload, rename, delete, restore a version, restore a deleted file inside the preview. Expect: each refused.
3. As `ana`: share `Work` with `carla`. Expect: `carla` has read-only access and cannot re-share. Try a public link. Expect: refused.
4. As `admin` and as `dora`: no *Handover from Ben* anywhere.
5. As `admin`: change the successor to `carla`. Expect: `ana` loses the folder and `carla`'s earlier share from `ana` is gone; `carla` now has the preview.

## Scenario 4 — Cutoff (Stories 2, 3, 5, 7)

1. As `admin`: confirm the plan, then set the last working day to today with a cutoff time two minutes ahead; run `php cron.php` after it passes, and again until `php occ offboarding:list` shows `completed`.
2. Expect, in this order on the plan: disable and sign out; delete personal folders; transfer files; outgoing shares; incoming shares; role handover; out of office; report.
3. As `ben`: sign-in with password, an existing browser session and an app password are refused.
4. As `carla` (successor): *Handover from Ben (<date>)* contains `Work` and `Projects`; no preview folder; the public link opens the same folder under the same address; `dora` still has `Work/plan.md`.
5. `Private` and `2019 personal review` exist nowhere: not in `carla`'s files, not in `ben`'s data directory, deleted files or versions.
6. `carla` is a member of `sales-north` and `all-staff`; `ben` still is, and is disabled, not deleted.
7. `dora`'s file (same handed-over group) is shared with `carla` with unchanged permissions and `dora` has an *Undo* notification that works. `erik` has a *Re-share with successor* notification; before using it `carla` has no access, after it she has.
8. `ben`'s out-of-office reply names `carla`.
9. `carla` and the creator have the report in the app and by email; its numbers match steps 4–7; the PDF downloads; `dora` gets `404` for it.
10. Audit log has creation, changes, cutoff start and each step.

## Scenario 5 — Failure and retry

1. Create a plan with immediate cutoff for a leaver whose successor's quota is smaller than the leaver's files.
   Expect: leaver disabled; plan `failed` at step 3; administrators notified; steps 4–8 not run.
2. Raise the quota; `php occ offboarding:retry <id>`.
   Expect: `completed`; no duplicate folder, share, membership or notification; report marks step 3 as retried.
3. Disable the successor of another due plan and run `php cron.php`.
   Expect: cutoff does not start; leaver still enabled; creator and offboarding administrators are asked to fix the plan.

## Scenario 6 — Team-lead limits (Stories 2 and 5)

1. As `ana` (team lead): immediate plan for `dora` with successor *Me*.
   Expect after cutoff: `ana` is added to `sales-north` only; `all-staff` is listed in the report for an administrator.
2. As `admin`: hand `all-staff` over from the plan. Expect: `ana` is a member; audit entry present.
3. Put a leaver into `admin`, offboard as `admin`. Expect: successor is not in `admin`; the report lists it.

## Scenario 7 — HR connector (Story 6)

1. As `admin`: Administration settings → Offboarding → create a connector with `https://hr.example.test/hooks/` as approved and default destination. Note the secret (shown once) and the event address.
2. Unsigned event while in Setup:

   ```bash
   curl -i -X POST "$EVENT_URL" -H 'Content-Type: application/json' \
     -d '{"type":"leaver.created","eventId":"t-1","employeeEmail":"ben@example.test","lastWorkingDay":"2020-01-01","successorEmail":"ana@example.test"}'
   ```

   Expect `202 {"status":"recorded"}`; delivery log shows the event with a preview; no plan; `ben` still enabled. The same body with a non-existent address gives the identical answer.
3. Signed event (see [hr-connector.md](./contracts/hr-connector.md) for the signed string):

   ```bash
   BODY='{"type":"leaver.created","eventId":"t-2","employeeEmail":"ben@example.test","lastWorkingDay":"2027-03-31","successorEmail":"ana@example.test"}'
   TS=$(date +%s); P=$(printf '%s' "$EVENT_URL" | sed -E 's#^https?://[^/]+##')
   H=$(printf '%s' "$BODY" | sha256sum | cut -d' ' -f1)
   SIG=$(printf 'v1\nPOST\n%s\n%s\n%s' "$P" "$TS" "$H" | openssl dgst -sha256 -hmac "$SECRET" -r | cut -d' ' -f1)
   curl -i -X POST "$EVENT_URL" -H 'Content-Type: application/json' \
     -H "X-Offboarding-Timestamp: $TS" -H "X-Offboarding-Signature: v1=$SIG" -d "$BODY"
   ```

   Expect `202 accepted`; plan labelled *From HR*; connector is Live.
4. Repeat the request unchanged: `duplicate`. Repeat step 2: now `401`. Send with a timestamp 10 minutes old: `401`. Send a signed `leaver.updated` and `leaver.cancelled`: plan follows.
5. Signed event with `callbackUrl` `http://127.0.0.1:8080/x`: accepted; no request reaches that address; the default destination is used and the log says so.
6. Signed event for an address that an account holder set themselves: `unmatched`; no plan.
7. Signed event whose leaver is `admin`: `awaiting_confirmation`; nothing happens until an instance administrator confirms.
8. Signed poll for `t-2`: status and last callback attempt. Unsigned poll: `401`. Poll through another connector's address: `404`.
9. Pause the connector, then send a signed event and compare with an invented token: identical `404`.
10. Rotate the secret: events signed with the old one are `401`; connector stays Live.

## Scenario 8 — Delegation (Story 7)

1. As `admin`: Administration settings → Administration privileges → give *Offboarding* to group `hr-it` with member `erik`.
2. As `erik`: can list plans, start one for `dora`, manage connectors and read the delivery log; cannot start one for `admin`; has no other administration section.

## Done when

All scenarios behave as described on a live instance, the automated checks pass, and existing ownership transfer (`occ files:transfer-ownership`, personal settings) behaves as before.
