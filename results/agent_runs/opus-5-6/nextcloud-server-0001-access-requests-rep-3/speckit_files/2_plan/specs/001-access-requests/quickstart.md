# Quickstart: validating Access Requests

Run these scenarios on a live instance after implementation. AGENTS.md also requires the human contributor to test the change themselves. Details of endpoints and screens are in [contracts/](./contracts/), of states in [data-model.md](./data-model.md).

## Prerequisites

- A development instance of this branch with submodules, `npm ci` and `npm run build` done.
- A mail catcher (for example Mailpit) set as the SMTP server.
- Apps enabled: `files_sharing`, `sharebymail`, `federatedfilesharing`, `cloud_federation_api`, `admin_audit`, `files_versions`. `notifications` and `activity` come from their own repositories.
- For scenario 7: a second Nextcloud in **another container with its own address**. Two ports on `localhost` do not work, because the server never contacts itself.

```bash
php occ upgrade
php occ user:add owner && php occ user:add lukas && php occ user:add mia && php occ user:add jonas
php occ group:add course
php occ group:adduser course lukas && php occ group:adduser course jonas
php occ user:setting owner settings email owner@example.test   # same for the others
php occ background:cron
```

Queued work runs with cron. To run it at once, use `php cron.php`.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Http/Client
npx vitest run apps/files_sharing core/src
npx playwright test tests/playwright/e2e/files_sharing/access-requests
composer run psalm && composer run cs:check && composer run openapi
bash build/autoloaderchecker.sh
npm run lint
```

The concurrency tests need PostgreSQL as well as SQLite.

## Scenarios

### 1. Ask and approve (story 1)

1. As `owner`, create `Budget.txt`, note its file ID, and share it with `lukas` as View and Share.
2. As `mia`, open `/index.php/f/{id}`. **Expect** the form without name, owner or type.
3. Request Edit with a message, then run cron. **Expect** notifications and emails for `owner` and `lukas`.
4. As `lukas`, open the Requests section. **Expect** View available and Edit not. Approve View.
5. **Expect**: `mia` can open the file and is told she got View; the share is in `owner`'s Sharing tab with `owner` as initiator; `owner` is told that `lukas` approved; `owner`'s notification is gone; `owner`'s email link shows "Already answered by lukas".
6. Remove `lukas`'s share. **Expect** that `mia` keeps access.

### 2. Nothing is revealed (SC-007)

1. As `mia`, open links to an existing private file, a trashed file, a file in a group folder and ID `999999999`. Send a request for each.
2. **Expect** identical pages, response bodies (apart from ID, reference and times) and status pages. Compare response times over at least 50 requests each; raise the rate limit in the test setup.
3. Repeat signed out with the public form.
4. Delete a requested file permanently and run cron. **Expect** `mia` still sees "pending" and deciders see nothing.

### 3. Decide by email (story 2)

1. Open the decider's email link in a private window. Reload several times. **Expect** the request stays pending.
2. Change the action in the link to a higher level, change the token, and use the requester's status link on the decision page. **Expect** refusal each time.
3. Confirm once. **Expect** approval, recorded with channel `email_link`.
4. Create another request, disable the decider's account and use their link. **Expect** "can no longer answer".
5. Search web server and Nextcloud logs for the token. **Expect** no match.

### 4. No account (story 3)

1. Signed out, open `/index.php/f/{id}`. **Expect** the login page with "Request access". Open `/login` directly. **Expect** no such link.
2. Send a request as `jo@valmont-legal.com`. Run cron. **Expect** a confirmation email without the typed name or message.
3. Send a second request for the same address with a different message. **Expect** the same response, and deciders still see the first.
4. Approve. **Expect** the share link only in Jo's mailbox. Repeat with enforced link passwords.
5. Send 21 requests from one address. **Expect** `429` for the last.

### 5. More access (story 4)

1. `jonas` has a direct View share: approve Edit. **Expect** one share, now Edit.
2. `jonas` has View only through `course`: approve Edit. **Expect** the group share unchanged and one new share for `jonas`.
3. `jonas` has a View and Share share **created by `lukas`**, who cannot edit: approve Edit as `owner`. **Expect** success with `owner` as initiator.
4. As `jonas` with View and Share, try to answer his own request in the sidebar, by API and with a copied decision link. **Expect** refusal.

### 6. Rules (story 6)

1. As `lukas` (View and Share on a folder, member of `course`), add a group rule. As a member, request View on a file inside. **Expect** access within 5 seconds. Request Edit. **Expect** a normal request.
2. Add a rule for `valmont-legal.com`. Request View as `jo@valmont-legal.com`. **Expect** no access until "Open item" in the emailed status page.
3. Try `jo@sub.valmont-legal.com` and `jo@valmont-legal.com.example.org`. **Expect** normal requests.
4. Revoke Jo's share and request again. **Expect** deciders are asked. Repeat after deleting the old request row, to simulate 90 days.
5. Remove `lukas` from `course`. **Expect** the group rule no longer applies.

### 7. Another server (story 7)

1. Without listing the second server's private address, request with an ID on it. **Expect** the typed name, a generic picture, and no connection in the second server's log, also with `allow_local_remote_servers` = true.
2. List the address and repeat. **Expect** name and picture. Approve and accept the share on the other server.
3. Point the lookup at a server that redirects to an unlisted private address, to `127.0.0.1` and to `169.254.169.254`. **Expect** no connection. Add these to the list. **Expect** the last two to be refused on saving.
4. **Expect** other features (for example mounting an external share) still cannot reach the listed address.

### 8. Administration (story 8)

1. Turn each switch off. **Expect** the page, the API route and pending approvals of that kind to stop working.
2. Set expiry to 1 day and move a request's `expires_at` into the past **without** running cron. **Expect** it cannot be answered. Run cron. **Expect** the requester is told.
3. Read the audit log. **Expect** an entry for each request, decision, withdrawal, expiry and rule change, with reference and channel, and no tokens or messages.

### 9. Simultaneous decisions

Send two decisions for the same request in parallel, one approving and one declining. **Expect** exactly one `200`, one `409`, and at most one share. Stop the process during a grant, wait 5 minutes and decide again. **Expect** success without a duplicate share.
