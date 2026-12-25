# Quickstart: Validating Access Requests

**Feature**: `001-access-requests`

How to prove the feature works on a live development instance. Interfaces are described in [contracts/](./contracts/); data in [data-model.md](./data-model.md).

## Prerequisites

- A development instance of this checkout (PHP 8.3+, Node 24, SQLite or PostgreSQL), installed and reachable in a browser.
- Mail delivery pointed at a local catcher (for example Mailpit) so emails can be read.
- `sharebymail` enabled; for Story 5 a second instance with federation working in both directions.
- Background jobs set to cron, or run them by hand with `php cron.php` after each step that says "run background jobs". Requests are activated by a background job, so nothing reaches deciders before that.

## Setup

```bash
composer install && npm ci && npm run build
export OC_PASS='<a test password>'
php occ user:add --password-from-env alice     # owner
php occ user:add --password-from-env bob       # decider with View + Share
php occ user:add --password-from-env mia       # requester
php occ group:add project-x && php occ group:adduser project-x alice && php occ group:adduser project-x mia
```

As `alice`, create `Plans/budget.ods`, note its file id from the URL (`/f/{id}`), and share `Plans` with `bob` as "View" with resharing allowed.

## Automated checks

```bash
# PHP unit tests of the feature
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/Controller
# Frontend unit tests and lint
npm run test -- apps/files_sharing apps/settings core
npm run lint
# End-to-end
npx playwright test tests/playwright/e2e/files_sharing
# Repository checks for new PHP files and API changes
build/autoloaderchecker.sh
build/openapi-checker.sh
composer run psalm
```

## Manual scenarios

Each scenario lists what must be observed. "Card" is the page at `/apps/files_sharing/request-access/{id}`.

### 1. Core loop (Story 1)

1. As `mia`, open `/f/{id of budget.ods}` → the card appears; it shows no file name, owner or path.
2. Open `/f/999999999` → the card looks exactly the same.
3. Request "Edit" with a message for the real id → "Request sent. We'll let you know."; the card shows pending with "Withdraw".
4. Run background jobs. `alice` and `bob` each get a notification and an email. `bob` is offered only "Approve as View only" and "Decline".
5. As `bob`, call `POST …/access-requests/{id}/approve` with `level=2` → refused (`403`), request still pending.
6. As `alice`, approve from the notification → `mia` is notified and can open the file; `alice`'s Sharing tab shows a normal share to `mia` "shared by alice"; `bob`'s notification is gone.
7. As `bob`, try to approve again via the API → `409` "Already answered by alice".

### 2. Decide from email (Story 2)

1. New request from `mia` for another file; run background jobs.
2. In a private window, open the "Approve" link from `alice`'s email → confirmation page, nothing changed yet (request still pending in the sidebar).
3. Press the confirm button → share exists; audit log says decided by `alice` via email link.
4. Open the same link again → "Already answered by alice".
5. Take the "See your request" link from `mia`'s email and try it on the `/decide/` route → "This link is no longer valid".
6. On a decision `POST`, add extra fields such as `by=bob` or `level=3` → the decider recorded is still `alice` and the level never exceeds the requested one.
7. Create another request, run background jobs, then remove `bob`'s Share permission on `Plans` (or disable his account) and use the link from `bob`'s email → refused, request still pending.

### 3. More access (Story 3)

1. Share a file View-only with `mia`; as `mia` choose "Request edit access" in the sidebar; approve as `alice` → the existing share is raised, no second share.
2. Share a file View-only with group `project-x`; `mia` requests Edit; approve → `mia` has an individual share; the group share is unchanged.

### 4. Without an account (Story 4)

1. Signed out, open `/f/{id}` → login page shows "Don't have an account here? Request access". Open `/login?redirect_url=/apps/files` → no such link.
2. Submit the public form with a name containing `<b>markup</b>` and a message → "Check your inbox".
3. The confirmation email contains neither the name nor the message. Run background jobs: no decider was notified.
4. Confirm via the email (button on the page) and run background jobs → deciders are notified; the name is shown as literal text and labelled self-provided; the address is prominent.
5. Approve → an email share is created and the link arrives only in the requester's mailbox; no page in the requester's browser shows it.
6. Submit the form more than 20 times in an hour from one address → "Try again later".
7. Turn off "requests from people without an account" → the email option disappears from the form.

### 5. Other server (Story 5)

1. Submit the form with a Cloud ID on the second instance; confirm the contact email; run background jobs → deciders see the full Cloud ID and, when reachable, an avatar labelled as from the other server.
2. Submit with a Cloud ID whose host is `127.0.0.1`, a private address, or a public host that redirects to one → the server log shows no outbound request to it; the request is created without avatar.
3. Approve → a federated share to exactly that Cloud ID arrives on the second instance.

### 6. Rules (Story 6)

1. As `alice`, on `Plans`: Requests → Rules → add "group project-x". As a second requester in `project-x`, request Edit on a file in `Plans`; run background jobs → View share exists, recorded as "approved automatically (rule by alice)".
2. As `bob`, try to add a rule for a group he is not in → rejected. As `mia` (no decider), call the rules endpoints → `404`.
3. Add a domain rule; submit the public form with an address at that domain → no access until the address is confirmed; afterwards the link is mailed to that address.
4. Remove `alice` from `project-x`, or turn off rules in admin settings → a matching request goes to the manual flow.

### 7. Status, withdraw, expiry (Story 7)

1. Open the status link in a private window → state, level, own name and message; nothing about the item or deciders.
2. Withdraw → deciders' notifications disappear; approving via API or email link is refused.
3. Set `shareapi_access_requests_expire_days` to 1, age a pending request in the database, run background jobs → expired, requester notified.
4. Submit twice for the same item → one pending request.

### 8. Administration and audit (Story 8)

1. Turn the master switch off → `/f/{inaccessible id}` behaves as before the feature; card, form and API routes answer "not found"; the login link is gone.
2. With `admin_audit` enabled, run scenario 1 and check `data/audit.log` and the Activity app for every event.

## Security regression checks

These map to SC-007 – SC-009 and must be covered by automated tests as well:

- Card page, `POST /access-requests` and `GET /access-requests/own` give byte-identical bodies (apart from the echoed id) for an existing inaccessible id, a missing id, a trashed file and a team-folder file.
- `GET /access-requests?fileId=` and all rule endpoints answer `404` for a non-decider.
- No decision is accepted from a user for whom `isDecider()` is false, on any channel.
- A request alone creates no share and no mount for the requester.
- No outbound connection is attempted to a host rejected by `IRemoteHostValidator`, including after redirects.
