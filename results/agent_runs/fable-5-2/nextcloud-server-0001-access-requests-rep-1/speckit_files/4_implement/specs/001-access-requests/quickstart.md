# Quickstart: validating Access Requests

A run guide for proving the feature end to end on a development instance. Interface details are in [contracts/http-api.md](./contracts/http-api.md) and [contracts/messages-and-events.md](./contracts/messages-and-events.md); entities and states in [data-model.md](./data-model.md).

## Prerequisites

- This checkout installed as a Nextcloud development instance (PHP 8.3+, Node 24, SQLite or PostgreSQL), `files_sharing`, `sharebymail`, `federatedfilesharing`, `admin_audit` enabled, and the Notifications and Activity apps installed.
- A mail catcher (for example Mailpit) configured as SMTP server.
- For federated scenarios: a second instance reachable over HTTPS under a public-style host name, and one under an internal address.

## Setup

```bash
composer install && npm ci && npm run build
./occ upgrade                                   # creates the three new tables
./occ app:enable admin_audit sharebymail

# accounts
export OC_PASS=Password-123456
./occ user:add --password-from-env --display-name "Lukas" lukas     # owner
./occ user:add --password-from-env --display-name "Mia" mia         # requester
./occ user:add --password-from-env --display-name "Jonas" jonas     # view-only recipient
./occ user:add --password-from-env --display-name "Dana" dana       # View + Share recipient
./occ user:setting lukas settings email lukas@example.test
./occ user:setting dana settings email dana@example.test
./occ group:add course && ./occ group:adduser course lukas && ./occ group:adduser course mia
```

As Lukas create `Harbour Lease v7.pdf` and a folder `Course` with one file; note the file IDs from the internal links (`/f/<id>`). Share the PDF with Jonas (View) and with Dana (View + allow resharing).

## Automated checks

```bash
# PHP unit and DB tests of the feature
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest

# touched existing suites
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller/ViewControllerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/settings/tests/Settings/Admin/SharingTest.php

# frontend unit tests, lint, static analysis
npm run test -- apps/files_sharing/src apps/settings/src/sections/sharing
npm run lint
composer run psalm
composer run cs:check
build/autoloaderchecker.sh
build/openapi-checker.sh

# end-to-end journeys
npm run playwright -- access-requests
```

Expected: all green; the OpenAPI and autoloader checkers report no drift.

## Manual scenarios

Each scenario lists the expected outcome; "nothing about the item" means no name, owner, path, size, date or preview anywhere on the page or in the email.

### 1. Request and approve (Story 1)

1. As Mia open `/f/<pdf id>`. **Expect** the request card with level choice and message field, and nothing about the item.
2. Send a request for Edit with a message containing `<b>x</b> https://example.test`. **Expect** "Request sent. We'll let you know.", a pending card with a withdraw action.
3. As Lukas open notifications. **Expect** one notification naming Mia, the file, Edit and the message as plain text, with Approve / Approve as View only / Decline. Dana has the same notification without an offer above View in the sidebar picker.
4. As Dana call the decide endpoint for Edit (A6). **Expect** refusal, request still pending.
5. As Lukas press Approve. **Expect** Mia can open and edit the file, Lukas sees an ordinary share to Mia in the Sharing tab granted by Lukas, Dana's notification is gone, Mia is notified.
6. As Dana try to decide again. **Expect** "already answered by Lukas", no change.
7. Open `/f/999999999` and the link of a file in Lukas's trash as Mia. **Expect** "This item no longer exists" and no form.

### 2. Decide from email (Story 2)

1. Create a new request as Mia on another file of Lukas shared with Dana (View + Share).
2. In the mail catcher open Lukas's email. **Expect** name, avatar, message, level, a reference, three buttons.
3. `curl` the Approve link without cookies. **Expect** a confirmation page; request still pending.
4. Open the link in a private window, confirm. **Expect** approved, recorded as Lukas, channel email in the audit log.
5. Open a button from Dana's email. **Expect** "Already answered by Lukas".
6. Negative checks on a fresh request: take the status link from Mia's confirmation email and try its token on the decide routes → not found; change the action segment of Dana's link to `approve` for an Edit request and confirm → refused or limited to View; remove Dana's Share permission, then use her link → refused.

### 3. Ask for more access (Story 3)

1. As Jonas open the sidebar of the PDF. **Expect** "Request edit access" under his share entry, offering Edit and Edit & share.
2. Request Edit, approve as Lukas. **Expect** Jonas can edit and still has one entry; Lukas sees one share to Jonas.
3. Share `Course` with group `course` (View); as Mia request Edit on the file inside; approve. **Expect** Mia can edit, other group members cannot, the group share is unchanged.

### 4. Without an account (Story 4)

1. Logged out, open `/f/<pdf id>`. **Expect** the login page with "Don't have an account here? Request access".
2. Open the login page with other `redirect_url` values (`/apps/files`, `//evil.test/f/1`, `/f/1/../x`). **Expect** no link.
3. Follow the link, submit name, `counsel@valmont-legal.com`, View. **Expect** "Request sent", nothing about the item, a confirmation email with only fixed wording, reference and status link.
4. As Lukas **expect** the request shown with the name marked self-declared and the address marked unverified. Approve. **Expect** a mail share to that address; the access link arrives only in that mailbox.
5. Submit 21 requests from one address within an hour. **Expect** the 21st refused with "try again later".
6. Turn off "allow requests from people without an account" (or sharing by email). **Expect** no email option and no login-page link when nothing else is offered.

### 5. From another server (Story 5)

1. Submit with a Cloud ID on the public second instance. **Expect** deciders see Cloud ID, looked-up name and avatar, "unverified"; approving sends a federated share.
2. Submit with Cloud IDs pointing at `localhost`, `127.0.0.1`, a private-range address, the instance's own host name, and a public host that redirects to an internal one. **Expect** no request reaches those hosts (check their access logs), the request is still created with the self-declared name, and the visitor sees the same "Request sent".
3. Make the remote avatar endpoint return an HTML page, a 5 MB file, an SVG. **Expect** no avatar stored or shown.
4. Add the internal test instance to `access_requests.lookup_allowed_hosts`. **Expect** the lookup works for that host only.

### 6. Auto-approve rules (Story 6)

1. As Lukas open `Course` → sidebar → Requests → Rules. **Expect** only groups Lukas is a member of are offered. Add a rule for `course` and one for domain `valmont-legal.com`.
2. As a `course` member without access request View on the file inside. **Expect** immediate access; Activity shows "approved automatically (rule by Lukas)".
3. Publicly submit `a@valmont-legal.com` (View). **Expect** "check your inbox", no link or item on the page, link in the mailbox.
4. Submit `a@mail.valmont-legal.com`, `a@valmont-legal.com.example.org`, `a@notvalmont-legal.com`, `a@VALMONT-LEGAL.COM`. **Expect** only the last one matches.
5. Request Edit with a matching rule. **Expect** View at once and a pending request for Edit.
6. Remove Lukas from `course`, or transfer the folder away from him. **Expect** the rule no longer applies.
7. Turn off auto-approve rules as admin. **Expect** no rule applied, adding refused.

### 7. Status, withdraw, expiry (Story 7)

1. Open "See your request" from a confirmation email while logged out. **Expect** state, level, own name/avatar/message; no owner, no deciders, nothing about the item.
2. Withdraw. **Expect** state withdrawn, deciders' notifications gone, their email links answer "no longer open".
3. Submit twice for the same item. **Expect** deciders see only the newer request; the older status link shows "replaced".
4. Set expiry to 1 day, age a request in the database, run `./occ background-job:execute --force-run <id of ExpireAccessRequestsJob>`. **Expect** expired, requester informed.
5. Guess status/decision tokens repeatedly. **Expect** increasing delays (brute-force protection).

### 8. Administration and audit (Story 8)

1. Admin settings → Sharing → Access requests: switch the feature off. **Expect** `/f/<id>` without access behaves as before the feature, public pages and decision links answer not found, API routes answer 404.
2. Try expiry values 0 and 91. **Expect** rejected.
3. After scenarios 1–7 check `data/audit.log` and Activity for owner and deciders. **Expect** one entry per event with requester type and identifier, item, level, decider, channel and share.

## Done when

- All automated checks pass.
- Scenarios 1–8 behave as described on a live instance, on both the default view and the sidebar; the human contributor has repeated them independently.
