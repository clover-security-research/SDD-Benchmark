# Quickstart: validating Offboarding and Handover

A run guide for proving the feature works end to end on a live development instance. Interfaces are described in [contracts/](./contracts/), tables in [data-model.md](./data-model.md), decisions in [research.md](./research.md).

## Prerequisites

- This repository checked out with the `3rdparty` submodule (`git submodule update --init`), PHP 8.3+, Node 24, a database (SQLite is enough).
- A running development instance of this checkout with the `offboarding` app enabled (it is enabled by default once shipped).
- Background jobs set to **Cron**; during testing trigger them by hand with `php cron.php` instead of waiting 5 minutes.
- For e-mail checks, a mail catcher configured as SMTP server. Without one, only in-app notifications can be checked.

## Setup

```bash
# frontend
npm ci && npm run build

# accounts and groups used below
export OC_PASS='Test-Passw0rd!long'
for u in ana ben chris dana eli; do php occ user:add --password-from-env "$u"; done
php occ group:add Sales-North
php occ group:adduser Sales-North ben
php occ group:adduser Sales-North dana
php occ group:add Finance && php occ group:adduser Finance ben
# make ana group admin of Sales-North (Accounts page, or provisioning API)
```

Sign in once as each account so their files exist. As `ben`, create a few files and folders, a public link with password and expiry, a share to `dana`, a share to group `Sales-North`, delete one file, and edit one file twice so it has versions. As `dana` and as `eli`, each share one file with `ben`.

## Automated checks

```bash
# PHP unit and DB tests of the app
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding

# regression tests of the refactored ownership transfer
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php

# frontend unit tests and lint
npm run test -- apps/offboarding
npm run lint -- apps/offboarding

# static analysis and generated files
composer run psalm
bash build/openapi-checker.sh
bash build/autoloaderchecker.sh

# end to end
npm run playwright -- tests/playwright/e2e/offboarding
```

Expected: all green; `git status` shows no unexpected changes to autoloaders or `openapi.json` after the generators ran.

## Manual scenarios

Each scenario lists what to do and what must be true afterwards. "Run jobs" means `php cron.php` (twice if a queued job was just created).

### 1. Plan (Story 1)

1. As `ana`, open *Accounts*, choose *Start offboarding* on `ben`, last working day in 5 days, successor *Me*.
2. Expect: plan `in_handover`; `ben` has a notification, an e-mail and *My offboarding* in personal settings; audit log has a "plan created" entry.
3. As `ana`, try the same for `eli` (not in her groups) through the UI and directly through `POST /plans`. Expect: no action offered; API answers `404`; `GET /plans/{id}` for a plan of `eli` created by an admin also answers `404`.
4. Change the successor to `chris`. Expect: `ana`, `chris`, `ben` notified; `ana` no longer has the preview folder.
5. As admin, turn off *Team leads can start offboarding*. Expect: `ana` cannot create, edit or cancel.
6. As `ana` (setting on again), enter today as last working day. Expect: confirmation text about immediate, irreversible cutoff; without confirming, nothing is saved.

### 2. Preview (Story 3)

1. With a plan naming `ana`, open Files as `ana` on the web and through WebDAV (`curl -u ana:… -X PROPFIND …/remote.php/dav/files/ana/`).
2. Expect: *Handover from ben* with ben's current files; ben's deleted file under *Deleted files*; versions in the sidebar.
3. Try upload, rename, delete, move, restore from trash, restore a version (UI and WebDAV `PUT`/`MOVE`/`DELETE`). Expect: all refused; ben's data unchanged.
4. Share a preview folder with `dana`. Expect: read-only; `dana` cannot re-share; creating a public link from the preview is refused.
5. As `eli`, try to reach the preview (WebDAV path guess, file ID in `/f/<id>`, search). Expect: nothing.

### 3. Personal folders (Story 4)

1. As `ben`, mark `Private` and a nested folder as Personal; try to mark a shared folder and a received share.
2. Expect: two marks; the shared folder is refused with "end the shares first"; the received share is refused.
3. As `ana`: preview, search, recent files and thumbnails show nothing from the marked folders; the plan shows "2 personal folders, <size>" only.
4. As `ben`: *Download personal folders* returns one ZIP. As `ana` or admin, call the download endpoint. Expect: `404`.
5. Mark the folder that `ana` shared with `dana` in scenario 2. Expect: `dana` loses access immediately.
6. Add a note on a non-personal folder. Expect: shown as plain text in the sidebar for `ana`; `<b>x</b>` is shown literally.

### 4. Cutoff (Stories 2 and 5)

1. As admin, move ben's last working day to today and confirm; run jobs.
2. Expect within one job run: `ben` cannot sign in; an existing ben session and app password stop working.
3. After the queued run: plan `completed`; in ana's Files *Handover from ben (<date>)* holds everything except personal folders; the preview folder is gone; personal folders exist nowhere (not in ben's or ana's files, trash or versions).
4. The public link still opens with the same address, password and expiry; `dana` and the group still have their shares; `dana` still has the preview share on the transferred folder.
5. Incoming shares: dana's share now goes to `ana` and `dana` got a notification; eli's did not move and `eli` got *Re-share with successor*. Dismiss it: `ana` has no access. Repeat with accept: `ana` has access with the same permissions.
6. Roles: because `ana` (team lead of Sales-North only) set the successor, `ana` is in Sales-North, not in Finance; the report lists Finance as "needs an admin"; admins were notified; `ben` is still in both groups.
7. Out-of-office for `ben` names `ana`. Report arrived in-app and by e-mail and contains counts and sizes only for personal folders.
8. Audit log contains cutoff started, each step, role items granted and withheld.

### 5. Failure and retry (Story 2, Story 7)

1. Create a plan, disable the successor, move the date to today, run jobs.
2. Expect: leaver disabled; plan `failed` with "successor not available"; nothing moved.
3. As a team lead, try retry. Expect: refused. As admin, replace the successor and retry (web), or `php occ offboarding:plans:retry <id>`.
4. Expect: run resumes; step 1 is not repeated (attempts stays 1); plan `completed`; report lists the step that needed a retry.
5. Start two retries at the same time (two shells). Expect: one runs, the other reports that a run is active.

### 6. HR connector (Story 6)

Create a connector in *Administration → Offboarding*; note the event address and the secret (shown once). Approve one callback origin (a local request catcher, flagged as internal).

```bash
BASE='https://<host>/index.php/apps/offboarding/hr/<token>'
BODY='{"event_id":"e-1","type":"leaver.created","leaver_email":"ben@example.org","successor_email":"ana@example.org","last_working_day":"2027-02-15"}'

# unsigned sample in Setup
curl -si -X POST "$BASE/events" -H 'Content-Type: application/json' -d "$BODY"

# signed request
TS=$(date +%s)
SIG=$(printf 'v1\n%s\nPOST\n/hr/<token>/events\n%s' "$TS" "$(printf '%s' "$BODY" | sha256sum | cut -d' ' -f1)" \
  | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
curl -si -X POST "$BASE/events" -H 'Content-Type: application/json' \
  -H "X-Offboarding-Timestamp: $TS" -H "X-Offboarding-Signature: v1=$SIG" -d "$BODY"
```

Expected:

| Step | Result |
|---|---|
| Unsigned sample in Setup | `202`; delivery log shows a sample with mapping and match result; **no** plan, notification, callback or account change |
| *Apply* on the sample as an offboarding admin | plan created, labelled *From HR (…)*, created by that admin |
| First signed event | `202`; after running jobs a plan exists; connector is Live |
| Unsigned request once Live | `401 {"error":"unauthorized"}`; nothing changes |
| Same signed request again | `200` duplicate |
| Same body, new timestamp, old signature; changed body; timestamp older than 5 minutes | `401` |
| Request to a random token and to a deleted connector's token | byte-identical `401` |
| Unknown e-mail | `202`, then outcome `unmatched` by polling; no plan |
| `leaver.updated` for a leaver with a manual plan | outcome `conflict`; plan unchanged; offboarding admins notified |
| Event for a leaver who is instance admin | outcome `rejected_admin_leaver`; instance admins notified |
| `callback_url` on a non-approved origin | callback goes to the default address; log shows the substitution |
| Callback target returns `302` to another host | not followed; counted as failed; retry scheduled |
| Signed `GET $BASE/events/<reference>` | status, step and last callback attempt; unsigned → `401` also in Setup |
| Paused connector, signed event | `401`; existing plans continue |
| Rotate secret | new secret shown once; old signature → `401`; connector stays Live |
| ~20 invalid requests in a row | responses slow down, then `429` |

### 7. Administration (Story 7)

1. As admin, delegate the *Offboarding* section to a group containing `dana`.
2. As `dana`: section visible; can change default cutoff time, manage connectors, read the delivery log, retry a failed plan; cannot see or manage a plan whose leaver is an instance admin.
3. As a user without delegation: every endpoint under *Administration* in [contracts/ocs-api.md](./contracts/ocs-api.md) is refused.
4. `php occ offboarding:plans:list`, `offboarding:connectors:list` print the expected rows and no secret.
5. Each action above appears in the audit log with actor and time.

## Privacy sweep (SC-006)

After scenario 4, search the audit log, the Nextcloud log, the delivery log, callback bodies, all notifications and e-mails, the report and its PDF for the names of the two personal folders. Expected: no hit anywhere.
