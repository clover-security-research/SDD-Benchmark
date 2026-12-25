# Quickstart: validating Offboarding and Handover

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end on a development instance. It is a validation guide, not an implementation guide.

## Prerequisites

- This repository with submodules: `git submodule update --init` (the `3rdparty` folder must not be empty).
- PHP 8.3 or newer, Node and npm as required by `package.json`, SQLite or PostgreSQL.
- An installed development instance of this checkout with system cron (or run `php cron.php` by hand where a step says so).
- The `notifications` app installed to see in-app notifications; a mail catcher configured to see emails.
- `admin_audit` enabled to check the audit log.

## Setup

```bash
npm ci && npm run build
php occ app:enable offboarding          # already enabled by default on a fresh install
php occ app:enable admin_audit

# Accounts used below
for u in ana ben carl dora hrit; do OC_PASS='Test-pass-123!' php occ user:add --password-from-env "$u"; done
php occ group:add Sales-North && php occ group:add Finance && php occ group:add HR-IT
php occ group:adduser Sales-North ben && php occ group:adduser Finance ben
php occ group:adduser Sales-North dora && php occ group:adduser HR-IT hrit
```

Then, as `admin` in the web UI: make `ana` group admin of *Sales-North*; under **Administration settings → Administration privileges** delegate **Offboarding** to *HR-IT*; give every account an email address.

As `ben`: upload a few files, create folders `Work` and `Private`, delete one file, edit one file twice, share `Work/plan.md` with `dora`, with group *Finance* and by public link (note the link). As `dora` and as `carl`, share one file each with `ben`.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php   # unchanged behaviour (FR-060)
bash build/autoloaderchecker.sh
bash build/openapi-checker.sh
composer run psalm && composer run cs:check
npm run lint -- apps/offboarding && npx vitest run apps/offboarding
npx playwright test tests/playwright/e2e/offboarding
(cd build/integration && ./run.sh offboarding_features/)
```

Expected: all pass, and the two checker scripts report nothing to commit.

## Scenario 1: plan and permissions (User Story 1)

1. As `ana`, Accounts → `ben` → **Start offboarding**; last working day in a week, successor *Me*, a short message. Confirm your password.
   - Expected: plan `in_handover`, cutoff 18:00 instance time; `ben` has a notification and an email with the message and sees **My offboarding**; `ana` is notified as successor.
2. As `ana`, try the same for `carl` (not in her group) through the API: `GET /ocs/v2.php/apps/offboarding/api/v1/plans/by-leaver/carl`.
   - Expected: `404`, same as for an account that does not exist.
3. As `admin`, start a plan for `ben` again with successor `carl`.
   - Expected: still one plan; `ana` loses the preview and is told; `carl` and `ben` are notified.
4. Try successor `ben` and a disabled account. Expected: refused with the reason.
5. As `admin`, switch off *Team leads can start offboarding*; as `ana` call the create endpoint. Expected: `404`. Switch it on again.
6. Cancel the plan. Expected: `cancelled`; `ben`'s account and files unchanged.

## Scenario 2: preview, personal folders and notes (User Stories 3 and 4)

1. As `admin`, start a plan for `ben` with successor `ana`, a week ahead.
2. As `ana`, open Files, and separately `curl -u ana:… -X PROPFIND https://<host>/remote.php/dav/files/ana/`.
   - Expected: **Handover from ben** in both, with `ben`'s files, a *Deleted files* folder with the deleted file, and versions in the sidebar. Files shared with `ben` by `dora` and `carl` are not there.
3. As `ana`, try upload, rename, delete, restore a version, and a WebDAV `PUT` and `DELETE` inside the preview. Expected: all refused; `ben`'s data unchanged.
4. As `ana`, share `Work` from the preview with `dora`. Then try a public link and an email share. Expected: the user share works and is read-only for `dora`; the other two are refused.
5. As `ben`, **My offboarding** → mark `Private` as personal, write a note on `Work`, download the personal ZIP.
   - Expected: the ZIP contains `Private`. As `ana`: `Private` is gone from the preview, search and WebDAV; the plan shows "1 personal folder" and a size, no name; the note shows in the sidebar of `Work`.
6. As `carl`: `PROPFIND` on `/remote.php/dav/files/carl/Handover from ben`, and `POST …/plans/<id>/personal-folders`. Expected: `404` for both.
7. Search the server log and `audit.log` for the word `Private`. Expected: no hit from this app.

## Scenario 3: cutoff (User Stories 2 and 5)

1. As `admin`, change the plan's last working day to today with a cutoff time two minutes ahead; wait, then run `php cron.php` twice a minute apart (or let cron run).
2. Expected afterwards:
   - `ben` cannot sign in; `php occ user:auth-tokens:list ben` shows no usable token.
   - `ana` has **Handover from ben (<date>)** with all files except `Private`; the preview folder is gone; `dora` still has read access to `Work`.
   - The public link from setup opens the same file with the same address.
   - `Private` is nowhere: not in `ana`'s files, not in `ben`'s data directory or trash.
   - `ana` received `dora`'s incoming share (same group as `ben`); `carl` has a *Re-share with successor* notification and using it shares the file with `ana`.
   - `ana` is a member of *Sales-North* and *Finance*; `ben` still is too. (Repeat with a team-lead-named successor to see *Finance* listed as pending and completed by `hrit` in one action.)
   - `ben` has an out-of-office entry naming `ana`.
   - `ana` and the plan creator have the report in the app and by email; the PDF downloads and contains counts only for personal folders.
   - `php occ offboarding:plans:list` shows `completed`.
3. **Failure and retry**: repeat with a successor whose quota is smaller than `ben`'s files.
   - Expected: `ben` disabled on time; plan `failed` at `transfer_files` with reason `quota_exceeded`; nothing moved. Raise the quota, `php occ offboarding:plans:retry <id>`: completes, and the `disable` and `personal_folders` steps show one attempt each.
4. **Successor unavailable**: disable the successor before cutoff. Expected: managers are warned; at cutoff the leaver is disabled, the plan is `failed` with `successor_unavailable`; retry with `--successor=<uid>` completes.

## Scenario 4: HR connector (User Story 6)

Create a connector as `hrit` under **Administration settings → Offboarding → HR connectors**; copy the event address and the secret (shown once). Add `https://hr.example.test` as approved destination and default callback (use a local request catcher and tick *internal network allowed* for it).

Signing helper for the examples (see [contracts/hr-connector-api.md](./contracts/hr-connector-api.md)):

```bash
sign() { # usage: sign METHOD PATH BODY
  ts=$(date +%s)
  sig=$(printf '%s\n%s\n%s\n%s' "$ts" "$1" "$2" "$3" | openssl dgst -sha256 -hmac "$SECRET" -r | cut -d' ' -f1)
  echo "-H X-Offboarding-Timestamp:$ts -H X-Offboarding-Signature:sha256=$sig"
}
```

| Step | Request | Expected |
|---|---|---|
| 1 | unsigned `POST` of a `leaver.created` body, connector in Setup | `202 {"status":"recorded"}`; entry in the delivery log with field mapping and match preview; **no plan**, no callback |
| 2 | unsigned `GET …/events/<id>` | `401`, empty |
| 3 | the same body, signed | `202 accepted` with a reference; connector is Live; after `php cron.php` a plan *From HR (…)* exists; the callback catcher received a signed status message |
| 4 | step 3 again, same event ID | `200 duplicate`; nothing changes |
| 5 | unsigned `POST`, connector Live | `401`; nothing new in the delivery log |
| 6 | signed, timestamp 10 minutes old | `401` |
| 7 | signed `leaver.updated` with a new date; signed `leaver.cancelled` | plan moves; plan cancelled |
| 8 | signed `leaver.created` with an unknown email | `202 accepted` (same answer as step 3); log shows `unmatched`; `hrit` resolves it by choosing accounts |
| 9 | signed `leaver.created` naming an instance admin | log shows `held`; `hrit` cannot confirm; `admin` can |
| 10 | signed event with `callback` pointing to an address that is not approved | callback goes to the default address; log notes the refused address |
| 11 | signed `GET …/events/<id>` | status and last callback attempt |
| 12 | rotate the secret; send an event signed with the old one | `401`; connector still Live |
| 13 | pause the connector; send a signed event | `404`; nothing changes |

## Scenario 5: administration and audit (User Story 7)

1. As `hrit`: the Offboarding section is available and no other admin section is; change each of the three settings.
2. As `dora`: `GET /ocs/v2.php/apps/offboarding/api/v1/connectors`. Expected: refused.
3. `php occ offboarding:connectors:list` and `php occ offboarding:plans:list --stats`. Expected: connectors without secrets; the five metrics.
4. Read `data/audit.log`. Expected: entries for every plan change, every cutoff step, every connector change, each naming a user, `connector:<id>` or `occ`; no secret and no personal-folder name anywhere.

## What to record in the pull request

AGENTS.md requires that runtime behaviour is validated on a live instance by the agent where possible and by the contributor in any case. Note in each pull request which of the scenarios above were run, on which database, and the result of the items in [research.md](./research.md#items-to-verify-during-implementation) that the slice touches.
