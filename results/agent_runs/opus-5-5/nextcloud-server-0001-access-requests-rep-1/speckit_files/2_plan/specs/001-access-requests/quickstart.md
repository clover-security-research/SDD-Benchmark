# Quickstart: Validating Access Requests

How to prove the feature works end to end. Contracts: [ocs-api.md](./contracts/ocs-api.md),
[public-pages.md](./contracts/public-pages.md), [events-notifications.md](./contracts/events-notifications.md).
Data: [data-model.md](./data-model.md).

## Prerequisites

- A development instance of this repository (e.g. `nextcloud-docker-dev`) with apps `files_sharing`,
  `sharebymail`, `federatedfilesharing`, `notifications`, `activity` and `admin_audit` enabled,
  a working mail catcher (MailHog/Mailpit), and cron/`occ background-job:worker` available.
- A second Nextcloud instance reachable from the first for the federated scenarios.
- Users: `alice` (owner), `bob` (Share permission via a share from alice), `carol` (View-only share),
  `mia` (no access), group `legal` containing `alice` and `mia`.

```bash
php occ app:enable files_sharing sharebymail federatedfilesharing admin_audit
php occ config:app:get files_sharing access_requests_enabled   # expect empty/true (default on)
npm ci && npm run build                                       # builds new Vite entries
```

## Automated tests

```bash
# PHP unit/integration tests for the feature
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh pgsql  apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller/ViewControllerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite tests/Core/Controller/LoginControllerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/admin_audit/tests

# Frontend
npx vitest run apps/files_sharing/src apps/files/src/views apps/settings/src core/src/views

# Static checks required by the repository
build/autoloaderchecker.sh
composer run openapi
composer run cs:check && composer run psalm
```

Expected: all green; `openapi.json` of `files_sharing` changes only by the new endpoints.

## Manual validation scenarios (live instance)

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | As `mia` open `/index.php/f/{id}` of alice's file; pick Edit, write a message, send | Card shows name, icon, owner — no path/size/preview. "Request sent". Withdraw → card returns to initial state |
| 2 | US1-5 | As `mia` open `/f/999999999`, a trashed ID, and a group-folder ID | Same "This item is not available" page for the first two; "Ask the folder administrator" only if mia can see the mount |
| 3 | US2 | Recreate request; as `bob` use notification "Approve" | mia gets a user share at Edit owned by alice (visible in alice's Sharing tab); alice's notification disappears; Activity on the file shows the approval by bob |
| 4 | US2-7 | Give `bob` View+Share only; request Edit & share; check bob's notification | Only "Approve as View only" and "Decline" are offered; `POST …/approve?level=edit_share` as bob → `403` |
| 5 | US2-4/8 | Open the decider mail's Approve link in a private window, then with `curl` (no POST) | Confirmation page; nothing changes until "Confirm" is clicked; `curl` GET changes nothing |
| 6 | US2-5, FR-021 | Two deciders POST approve concurrently (two `curl` in parallel) | Exactly one `approved`, one share; other gets `409` "Already answered by …" |
| 7 | US3 | Log out, open `/f/{id}`, follow "Request access", submit name + email | Generic form (no item name); mail "Confirm your email address" in Mailpit; after confirming, deciders are notified; approve → email share and share-by-mail mail with link |
| 8 | FR-005 | Submit the public form for an existing and a non-existing ID; compare responses | Identical body and status; both send a verification mail |
| 9 | US3-3, FR-037 | Submit Cloud ID `user@second-instance`; then `x@127.0.0.1`; then a private host after adding it to the allowlist | First: request created with avatar; second: "Requests from this server are not allowed"; third: works |
| 10 | US4 | As `carol` (View share) use "Request more access" → Edit; approve | Same share ID now has Edit; no second share |
| 11 | US5 | Open the status link in a private window; withdraw | State + own message shown, no decider names, no decide controls; deciders' notifications gone |
| 12 | US6 | As alice add group rule `legal` and domain rule `example.org` on a folder; request as `mia`, and publicly as `ann@example.org` | mia gets View immediately (Activity: "approved automatically (rule by alice)"); ann gets a share only after confirming the email, then lands on `/s/{token}` |
| 13 | US7 | Toggle each admin switch under Admin settings → Sharing → Access requests | Entry points disappear/appear; master off → pre-feature behaviour, endpoints refuse |
| 14 | FR-009 | `php occ config:app:set files_sharing access_requests_expiry_days --value=1 --type=integer`, backdate a request's `created_at`, run `php occ background-job:execute <AccessRequestExpireJob id> --force-execute` | Request `expired`; requester informed; notifications dismissed |
| 15 | FR-042 | `tail -f data/audit.log` while running scenarios 3, 7, 12 | One line per event with requester, file ID + path, level, decider/rule, share ID |
| 16 | Embedded | Paste a `/f/` link of an inaccessible file into Talk/Text (reference widget) | Widget shows "Request access" link to the request page |

## Done when

All automated tests pass and every scenario above behaves as expected on a live instance tested by
the human contributor (repository rule: agent testing supports but does not replace theirs).
