# Quickstart: Validating Access Requests

**Feature**: `001-file-access-requests` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. Endpoint shapes are in
[contracts/ocs-api.md](./contracts/ocs-api.md) and [contracts/pages.md](./contracts/pages.md). Data
and states are in [data-model.md](./data-model.md).

## Prerequisites

- A development checkout of this repository with submodules (`git submodule update --init`),
  PHP 8.3+ and Node 24 (per `composer.json` and `package.json` `engines`).
- `composer install`, `npm ci && npm run build` (or `npm run dev`).
- A running instance (e.g. `php -S localhost:8080` against a fresh `occ maintenance:install`), with
  `mail_smtpmode` pointing at a local catcher (e.g. Mailpit on `localhost:1025`, web UI `:8025`).
- Apps enabled: `files_sharing`, `sharebymail`, `federatedfilesharing`, `admin_audit`, `activity`
  (optional, for Activity checks), `notifications` (separate repository, needed for notification
  checks).
- Users: `alice` (owner), `bob` (decider: receives a share of `/Project` with Share permission),
  `carol` (no access), `dave` (gets a View share of `/Project/plan.odt`). Groups: `partners` containing `alice` and `carol`.

```bash
php occ user:add alice && php occ user:add bob && php occ user:add carol && php occ user:add dave
php occ group:add partners && php occ group:adduser partners alice && php occ group:adduser partners carol
# Create /Project/plan.odt as alice via WebDAV, then share /Project with bob (permissions 31)
# and /Project/plan.odt with dave (permissions 1) through the OCS share API.
php occ background-job:list | grep AccessRequest   # ExpireRequestsJob is registered
php occ config:app:get files_sharing access_requests_enabled   # empty = default true
```

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh pgsql  apps/files_sharing/tests/AccessRequest     # includes concurrent-decision test
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller/ViewControllerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/admin_audit/tests
npx vitest run apps/files_sharing/src/components/AccessRequests core/src/views
cd build/integration && ./run.sh sharing_features/access-requests.feature
build/autoloaderchecker.sh && composer run openapi && build/psalm-checker.sh
```

Expected: all green. `openapi.json` has no diff after regeneration.

## Scenario 1: dead link becomes a request (US1, FR-001/002)

1. As `carol`, open `http://localhost:8080/index.php/f/<plan.odt id>`.
   **Expect**: redirect to `/apps/files_sharing/access-request/<id>`, a form with three levels, and no
   file name, owner or thumbnail.
2. Repeat with a non-existent ID (`999999999`) and with the ID of a file `alice` has trashed.
   **Expect**: identical page. `curl` both with carol's cookie and diff the bodies after removing
   `data-requesttoken` and the nonce: no difference.
3. Choose **Edit**, type a message, then **Request access**. **Expect**: "Request sent. We'll let you
   know." and **Withdraw**. Submit again. **Expect**: still exactly one open request
   (`GET …/access-requests/mine?fileId=` returns the newer ID).
4. As `alice`, open the same link. **Expect**: the file opens as before.

## Scenario 2: decide from notification, sidebar and email (US2)

1. After scenario 1, check Mailpit: `alice` and `bob` each got exactly one decider email. The
   status-page email went to carol (if carol has an email address).
2. Open bob's **Approve** button in a private window. **Expect**: a confirmation page. Nothing has
   changed yet (`GET …/access-requests?fileId=` as alice still lists it).
3. In the same window open alice's email link for **Decline**, and in parallel press **Confirm** on
   both pages at once. **Expect**: one wins. The other shows "Already answered by {name}".
4. Remove bob's Share permission, create a new request, then use bob's email link.
   **Expect**: "You can no longer decide on this request". The request stays pending.
5. Give bob a View+Share share only. Carol requests **Edit & share**. Bob's sidebar picker offers
   at most View (+Share as allowed by the cap). POSTing `level: 'edit_share'` as bob returns
   `400 level_not_allowed`.
6. Approve as alice from the Files sidebar **Requests** section. **Expect**: carol gets a user share
   owned by alice, visible and revocable in alice's Sharing tab. Carol is notified. Activity and
   `data/audit.log` contain the approval with decider, level and share ID.

## Scenario 3: upgrade (US3)

As `dave`, open the sidebar of `plan.odt`, then **Request edit access**, then **Edit**. As alice approve.
**Expect**: dave's existing share now has permissions 3, and there is no second share
(`GET /ocs/v2.php/apps/files_sharing/api/v1/shares?path=/Project/plan.odt` as alice). Delete the
share before approving another upgrade request. **Expect**: `410 share_gone`, and the request is closed.

## Scenario 4: no account / other server (US4)

1. Log out and open `/index.php/f/<id>`. **Expect**: the login page shows "Don't have an account
   here? Request access". Open `/login?redirect_url=/index.php/apps/files/`. **Expect**: no link.
2. Follow the link and submit name plus `ext@valmont-legal.test`. **Expect**: "Check your email to
   confirm your request". Deciders get nothing yet. Confirm from Mailpit. **Expect**: deciders are
   notified. Approve. **Expect**: the share-by-mail email goes to that address only.
3. Submit with Cloud ID `someone@127.0.0.1`. **Expect**: accepted. With `allow_local_remote_servers`
   off, the decider sees an "unverified" marker and a placeholder avatar, and no outbound request
   was made (check the web server access log, or debug-log `LocalServerException`).
4. Turn off "Allow requests from people without an account". **Expect**: the email option is gone,
   and a forced POST returns `400`.
5. Send 21 public submissions from one IP within an hour. **Expect**: the 21st returns `429`.

## Scenario 5: status page (US5)

Open the status link from the confirmation email in a private window. **Expect**: the state, the
level, the requester's own name and avatar and message, no item name (until approved), no decider
names, no decide controls. Press **Withdraw**. **Expect**: the status is withdrawn, deciders'
notifications disappear, and decider email links now show "This request was withdrawn". Replay an
old decision URL with the status token in place of the decider token. **Expect**: 404 and a
brute-force throttle entry (`oc_bruteforce_attempts`).

## Scenario 6: auto-approve rules (US6)

1. As alice, in `/Project` sidebar → Requests → Rules, add the group rule `partners` (only alice's
   groups are listed) and the domain rule `valmont-legal.test`.
2. As `carol` (in `partners`), request **Edit** on `/Project/plan.odt`. **Expect**: an immediate View
   share, Activity "approved automatically (rule by alice)", and a pending remainder request for Edit.
3. Public request from `x@evil-valmont-legal.test` and from `x@valmont-legal.test.evil.net`.
   **Expect**: no auto-approval. From `X@Valmont-Legal.test`: auto-approved only after email
   confirmation, and the share link arrives by email (the page shows no link).
4. Remove alice from `partners`, then make a new request by carol. **Expect**: the rule does not
   apply, and it is marked "no longer active".
5. Disable rules in admin settings. **Expect**: the Rules UI is hidden and no auto-approvals happen.

## Scenario 7: admin and expiry

- Set the expiry to 1 day, create a request, and age it (`UPDATE oc_share_access_requests SET
  expires_at = 0` on a dev DB). Run `php occ background-job:execute <ExpireRequestsJob id> --force-execute`.
  **Expect**: status expired, the requester is notified, and links are invalid.
- Turn the master switch off. **Expect**: `/f/<id>` shows the old "not found" view, the login link
  is gone, and all OCS endpoints return `503`.
