# Quickstart: validating Access Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

A run guide for proving the feature works on a live development instance. `AGENTS.md` requires live validation by the contributor as well as automated tests.

## Prerequisites

- A development instance of this checkout with `files_sharing`, `sharebymail`, `federatedfilesharing`, `admin_audit` and the Notifications and Activity apps enabled.
- Outbound mail pointed at a local catcher (for example MailHog) so emails and their links can be read.
- Background jobs set to cron, or run `php cron.php` by hand where a step says "run background jobs".
- Users: `alice` (owner), `bob` (requester), `carol` (resharer), `dave`; group `legal` containing `alice` and `bob`.
- For the federated scenario: a second instance reachable over HTTPS with user `erin`.

```bash
php occ user:add --password-from-env alice   # repeat for bob, carol, dave (OC_PASS set)
php occ group:add legal && php occ group:adduser legal alice && php occ group:adduser legal bob
npm ci && npm run build
```

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh pgsql  apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/Controller
npm run test -- apps/files_sharing/src apps/settings/src/sections/sharing
npm run playwright -- tests/playwright/e2e/files_sharing
composer run psalm && composer run cs:check && npm run lint
build/autoloaderchecker.sh && build/openapi-checker.sh
```

Expected: all green on both databases.

## Scenarios

Each scenario lists what to do and what must be true. `ID` is the file id of `alice`'s private file `plan.odt`; find it with `php occ info:file alice/files/plan.odt`.

### 1. Core loop (US1)

1. As `bob`, open `/f/ID`. → request card; page source and network responses contain no file name, owner, path, size or date.
2. Pick Edit, add a message, send. → "Request sent. We'll let you know."; `alice` has a notification and an email.
3. As `alice`, approve from the notification. → `bob` opens the file with Edit; the share is listed in `alice`'s Sharing tab, granted by `alice`.
4. Repeat with a new file and approve at View from the sidebar level picker. → `bob` has read only.
5. Share a file to `carol` with View + Share. As `bob` request Edit. → `carol` is offered View only; calling the approve route with `level=edit` as `carol` returns `403` and the request stays pending.
6. Remove `carol`'s Share permission while a request is pending, then approve as `carol`. → `404`; still pending.
7. As `dave` (no relation to the item) call list, approve, decline and withdraw for `bob`'s request id. → `404` each time.
8. Send a second request as `bob` for the same item. → one pending request; the first request's notification is gone.

### 2. Simultaneous decisions (US1, edge case)

Fire the approve route as `alice` and as `carol` in parallel (two `curl` processes). → exactly one `200`, one `409` naming the winner, one share for `bob`.

### 3. Email decision (US2)

1. Trigger a request; open `alice`'s email in a browser with no session.
2. Fetch the "Approve as View only" URL with `curl` (no confirm). → request still pending.
3. Open it in the browser, confirm. → `bob` has View; Activity and `audit.log` say decided by `alice` via email link.
4. Open another button from the same email. → "Already answered by alice", no action.
5. Tampering, each on a fresh request: add `&level=edit-share`, add `&decider=carol`, change `action` to `approve-edit-share`. → no effect or generic invalid-link page; granted level never above requested.
6. Take the status link from `bob`'s confirmation email and substitute its secret into a `/decide/` URL. → invalid link.
7. Disable `alice`'s account, or switch "deciding from email" off, then use her link. → refused.

### 4. No-account requester (US3, US4)

1. Signed out, open `/f/ID`. → login page with "Don't have an account here? Request access", pointing to this instance only. Try `redirect_url=https://example.org/f/1` and `redirect_url=/f/1/../../settings`. → no link.
2. Submit the form with `visitor@example.org`, View. → "Request sent"; confirmation email with "See your request"; `alice`'s notification shows the address prominently and the name as provided by the requester.
3. Put `<a href="https://example.org">x</a> **bold**` in name and message. → shown literally in notification, sidebar, status page and email.
4. Approve as `alice`. → an email share for that address exists; its link is only in the mail catcher.
5. Submit 21 times within an hour from one address. → the 21st gets "try again later" and no email is sent. Submit 4 times in an hour for one recipient address from different client addresses. → the 4th is refused.
6. Open the status link. → state, level, own name and message; no item name, owner or deciders. Withdraw. → `alice`'s notification disappears; the approve route returns `409`.

### 5. Upgrade (US5)

1. Share a file View-only with `bob` directly; as `bob` use "Request edit access"; approve. → one share entry, now Edit.
2. Share a file View-only with group `legal`; as `bob` request Edit; approve. → `bob` can edit; another group member cannot; the group share is unchanged.

### 6. Federated requester (US6)

1. Submit the public form with `erin@second.example`. → request created; `alice` sees the full Cloud ID and, after background jobs ran, a picture marked as from the other server. Approve. → federated share arrives for `erin`.
2. Submit Cloud IDs with hosts `localhost`, `127.0.0.1`, `[::1]`, `169.254.169.254`, a private address, this instance's own host, and a public host that redirects to `127.0.0.1`. Run background jobs while watching a listener on the internal target. → no connection arrives; the visitor's page is the same as in step 1; the request exists without a picture.
3. Point the remote avatar URL at a 5 MB file, an HTML file and an SVG. → no picture stored.
4. Add an internal test host to `shareapi_access_requests_local_lookup_hosts`. → lookup works for that host only.

### 7. Auto-approve rules (US7)

1. As `alice`, add a group rule for `legal` on folder `Contracts`. As `bob` request Edit on a file inside. → View at once; Activity: "approved automatically (rule by alice)".
2. Add a domain rule `valmont-legal.com`. Submit the public form with `a@valmont-legal.com`. → the page is byte-identical to a non-matching submission; after background jobs the share link is in that mailbox only.
3. Submit `a@mail.valmont-legal.com`, `a@valmont-legal.com.example.org`, `a@VALMONT-LEGAL.COM`. → first two go to deciders; the third matches.
4. Remove `alice` from `legal` (group rule) or revoke `carol`'s Share permission after `carol` created a rule. → matching requests go to deciders.
5. As `dave`, list, add and delete rules on `Contracts`. → `404`.
6. Switch rules off in admin settings. → matching request stays pending.

### 8. Administration, expiry, retention (US8, US4)

1. Master switch off. → `/f/ID` as `bob` shows the previous "not found" behaviour; no login-page link; approving a pending request fails.
2. Disable email sharing with the request settings untouched. → no-account form is unavailable. Same for federation.
3. Set expiry to 1 day, age a request (`created_at`) in the database, run background jobs. → expired; requester told; notification gone.
4. Age a closed no-account request by 91 days, run background jobs. → identifier, name, message and picture removed from the row.
5. `audit.log` and Activity contain one entry per event listed in [contracts/events.md](./contracts/events.md).

### 9. Edge cases

- Delete the item while a request is pending, then approve. → clear failure message; request closed.
- Request an item on external storage. → "Ask the folder administrator".
- Enable "restrict sharing to own groups" with `alice` and the requester in no common group, then approve. → the sharing rule's message; request stays pending.
