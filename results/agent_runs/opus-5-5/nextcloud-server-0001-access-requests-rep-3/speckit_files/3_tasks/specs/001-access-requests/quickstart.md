# Quickstart: Validating Access Requests

**Feature**: `001-access-requests` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end on a development instance. Endpoints and payloads are defined in [contracts/ocs-api.md](./contracts/ocs-api.md) and [contracts/pages.md](./contracts/pages.md); tables in [data-model.md](./data-model.md).

## Prerequisites

- Nextcloud 36 dev checkout (this repository) with dependencies: `composer install` and `npm ci && npm run build` (or `npm run dev`).
- A running instance (e.g. `php -S`, nextcloud-docker-dev, or `tests/playwright/start-nextcloud-server.js`) with a configured mail catcher (e.g. Mailpit) so emails can be read.
- Apps enabled: `files_sharing`, `sharebymail`, `federatedfilesharing`, `admin_audit`, `activity`, `notifications`; optionally `files_versions` and `dav` out-of-office for Story 7.
- Background jobs run via cron (`php cron.php` or `occ background-job:worker`), because notification fan-out is queued.
- Users: `alice` (owner), `lukas` (gets Share on a folder), `jonas`, `mia`; group `course` with `mia`.

```bash
occ app:enable admin_audit sharebymail
occ config:app:set files_sharing access_requests_enabled --value=true --type=boolean
occ config:app:get files_sharing access_requests_expiry_days   # expect 30
```

## Automated checks

```bash
# PHP unit + DB tests for the feature
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/Controller/AccessRequestApiControllerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/admin_audit/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/Core/Controller/LoginControllerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller/ViewControllerTest.php

# API end-to-end (behat)
cd build/integration && ./run.sh sharing_features/access_requests.feature

# Frontend unit tests and e2e
npx vitest run apps/files_sharing/src apps/settings/src/sections/sharing core/src/views
npx playwright test tests/playwright/e2e/files_sharing/access-requests.spec.ts

# Static checks
build/autoloaderchecker.sh && build/openapi-checker.sh && composer run psalm
```

Expected: all green; the openapi checker reports no diff after `composer run openapi`.

## Manual scenarios on a live instance

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | As alice note a file's ID (sidebar → internal link). As mia open `/f/{id}` | Card with View/Edit/Edit & share, message, "Request access"; no file name, path, size, date or thumbnail |
| 2 | US1/US2 | mia requests Edit; reload | Pending state + Withdraw. alice gets a notification and an email with three actions |
| 3 | US2 | alice clicks "Approve" in the notification | mia notified; `/f/{id}` opens the file; share listed in alice's Sharing tab with Edit |
| 4 | US2 | Share a folder to lukas with View+Share; mia requests Edit on it; lukas opens his email "Approve" link in a private window | Confirmation page offers at most View; Approve (Edit) refused/absent; confirming View creates the share; alice's link now shows "Already answered by Lukas" |
| 5 | US2 security | Open the decide URL with the **requester's** status token, and with a modified token | 404 (brute-force throttled); no decision |
| 6 | US1 | Concurrency: two deciders POST approve simultaneously (`curl` ×2) | Exactly one `200`, the other `409 answeredBy` |
| 7 | US3 | Give jonas View; in his sidebar choose "Request edit access" → Edit; approve | Same share ID now has Edit; no second share |
| 8 | US4 | Log out; open `/f/{id}` | Login page shows "Don't have an account here? Request access"; opening `/login?redirect_url=/index.php/apps/files` does **not** show it |
| 9 | US4 | Public form with name + email, level View | Neutral confirmation; confirmation email with "See your request"; same response for a non-existent ID (compare HTML/JSON and timing) |
| 10 | US4 | Approve the email request | Email share created per policy (password mail if enforced); requester receives the share link by email |
| 11 | US4 | Public form with a Cloud ID on a second instance; approve | Federated share appears on the second instance; deciders saw the remote avatar if reachable |
| 12 | US4 | Cloud ID host resolving to `127.0.0.1`/`10.x`, not in trusted list | Request created with form name and default avatar; no outgoing request in logs. Add the range to `access_requests_trusted_servers` → avatar fetched |
| 13 | US4 | 21 public submissions in an hour from one IP | 21st gets `429` |
| 14 | US5 | Open status link in a private window; Withdraw | Status `withdrawn`; deciders' notifications disappear; withdraw no longer offered |
| 15 | US6 | As alice add rule on folder P: group `course`; mia requests Edit on a file in P | Immediate View share, Activity "approved automatically (rule by alice)"; request still pending for Edit |
| 16 | US6 | Domain rule `valmont-legal.com`; public request with `counsel@valmont-legal.com` | Page shows the neutral confirmation; View email share link arrives by email only |
| 17 | US6 | Remove alice's Share/ownership path or remove her from `course` | Rule no longer approves |
| 18 | US7 | Set alice out of office; lukas (with Share) last modified the file; new request | lukas notified in addition; repeat with an editor without Share → not notified |
| 19 | Edge | Group folder / external storage item via `/f/{id}` | "Ask the folder administrator"; no request |
| 20 | Edge | `occ config:app:set files_sharing access_requests_expiry_days --value=1 --type=integer`, create request, move clock/`expires_at`, run cron | Request expired, notifications dismissed, requester informed |
| 21 | FR-034 | After the scenarios, check Activity stream and `data/audit.log` | Every create/approve/auto-approve/decline/withdraw/expire/rule change recorded with requester, item, level, decider, share ID |
| 22 | FR-033 | Use `<img src=x onerror=alert(1)>` as name and message | Displayed literally on card, status page, sidebar, notification and email |

## Disable / rollback check

`occ config:app:set files_sharing access_requests_enabled --value=false --type=boolean` → `/f/{id}` without access behaves as before ("The file could not be found"), login link hidden, API returns 404.
