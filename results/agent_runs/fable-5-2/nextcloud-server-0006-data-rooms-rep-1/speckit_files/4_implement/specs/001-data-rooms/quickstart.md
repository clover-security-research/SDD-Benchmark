# Quickstart: validating Data Rooms

How to prove the feature works end to end on a development instance. Interfaces are described in
[contracts/](./contracts/), data in [data-model.md](./data-model.md); this guide does not repeat
them.

## Prerequisites

- This repository checked out with submodules (`git submodule update --init`), PHP 8.3+, Node as in
  `package.json`, and a database supported by `autotest.sh` (sqlite or pgsql).
- An installed development instance (for example `composer serve`, or the Playwright helper
  `tests/playwright/start-nextcloud-server.js`).
- For PDF and Office viewing: the Imagick PHP extension with Ghostscript, and LibreOffice
  (`preview_libreoffice_path`). Without them those types show the file card, which is expected.
- A mail catcher (for example Mailpit) configured as the instance's SMTP server, to read invitation
  and code emails.
- A local HTTP receiver for webhook tests (any request-logging endpoint on `127.0.0.1`).
- System cron or `php cron.php` run by hand where a step says "run background jobs".

## Setup

```bash
npm ci && npm run build            # frontend bundles, including apps/datarooms
php occ app:enable datarooms       # the app ships disabled (US10-1)
php occ app:enable admin_audit
php occ user:add --password-from-env alice   # deal team, room owner
php occ user:add --password-from-env bob     # deal team, second admin
php occ user:add --password-from-env carol   # receives a folder without share permission
```

As `alice`, create a folder *Project Falcon* with subfolders *1 Overview*, *2 Financials*,
*6 Bidder-specific/Northwind* and a few PDFs, one DOCX, one PNG and one ZIP.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms     # PHPUnit: services, access matrix, validators
npx vitest run apps/datarooms                        # component and store specs
npx playwright test tests/playwright/e2e/datarooms   # browser flows below, automated
composer run psalm && composer run cs:check
bash build/openapi-checker.sh
```

Expected: all green. The PHPUnit suite contains the access matrix (every visitor route against
every reason for refusal), so a failure there names the route and the missing check.

## Scenarios

Each scenario lists the story it validates and what must be observed.

### 1. Open a room in place (US1, SC-001, SC-011)

1. As `alice`: Files → *Project Falcon* → *Turn into data room*; enter name, deadline, NDA text.
   **Expect** a draft room; folder contents unchanged; under 2 minutes.
2. Add `bob` as admin and another account as editor. **Expect** each sees the room with exactly
   that role's abilities.
3. Share another folder from `alice` to `carol` **without** share permission. As `carol`:
   **expect** no *Turn into data room* action, and `POST /rooms` for that folder is refused (403).
4. Try to create a room on *Project Falcon/2 Financials* and on the parent of *Project Falcon*.
   **Expect** 409 with an explanation.

### 2. Grants and isolation (US2, SC-002, SC-003)

1. Create groups *Northwind* and *Contoso*. Grant *1 Overview* to both (View), *2 Financials* to
   Northwind (Download), *6 Bidder-specific/Northwind* to Northwind (View).
2. *Preview as bidder group* for each. **Expect** exactly the granted folders; for Contoso no trace
   of *2 Financials*, of *Northwind* in any name, or of how many groups exist.
3. Check `dataroom_activity`: **expect** no rows from preview.

### 3. Sign-in and NDA (US3, SC-009)

1. Invite `ana@northwind.example` (Northwind) and `chen@contoso.example` (Contoso); open the room.
   **Expect** invitation emails with a *Join room* button.
2. Open the link in a private window. **Expect** a sign-in page without room name or deadline.
3. Enter Ana's address, then the emailed code. **Expect** the NDA; after accepting, the room home.
4. Enter `nobody@example.org`. **Expect** the same *Check your inbox* message, no email, and a
   response time that does not stand out from step 3 (compare several runs).
5. Enter 5 wrong codes for Ana, then the right one. **Expect** failure for 15 minutes.
6. As admin, change the NDA text. **Expect** Ana's next request in the running session to return
   only the NDA.

### 4. Viewer, watermark, download (US4, SC-004, SC-006)

1. As Ana and as Chen, open the same PDF in *1 Overview*. **Expect** each page to carry only the
   viewer's own address, own group name, date, time and time zone.
2. As Chen (View): request `/doc/{id}/download`. **Expect** 404. Also request the same file through
   the ordinary public endpoints using the room token (`/s/{token}`, `/public.php/dav/files/{token}/`,
   the public preview URL). **Expect** each to fail as for an unknown token.
3. As Ana (Download on *2 Financials*): download a PDF and the DOCX. **Expect** PDFs watermarked on
   every page. Download the ZIP: **expect** the original.
4. Open a 300-page PDF twenty times across both visitors and note time to first page.
   **Expect** under 2 seconds in at least 19 runs.
5. Try selecting text and printing in the viewer. **Expect** both to be disabled.

### 5. My team (US5, SC-007)

1. As Ana (lead): *My team* → invite `ben@northwind.example`. **Expect** an invitation; Ben signs
   in and sees Northwind's folders; under 3 minutes excluding mail delivery.
2. As Ana: replay the team requests with ids of Chen (captured from the admin UI or guessed).
   **Expect** the common 404 for each.
3. As Ana: invite `chen@contoso.example`. **Expect** the normal success message, no email, Chen
   unchanged, and a conflict notification for room admins.
4. As Ana, the only lead: remove or demote yourself. **Expect** refusal.
5. As Ben (member): call a writing team route. **Expect** the common 404.

### 6. Index (US6)

1. As editor, swap two documents in a folder. **Expect** their numbers to swap for everyone.
2. Download the index as Chen and as `alice` (PDF and XLSX). **Expect** Chen's to list granted
   documents only, with the same numbers as in Alice's full index.

### 7. Activity (US7, SC-005)

1. After the steps above, open *Activity* as a deal-team viewer. **Expect** sign-ins, NDA
   acceptances, page views with time spent, downloads and the paused sign-in, each attributed to
   one person, visible within a minute.
2. Export CSV. Invite a participant whose address local part starts with `=`, have them sign in,
   export again and open the file in a spreadsheet program. **Expect** no formula to be evaluated.
3. As Ana: there is no activity page or route. As an account outside the deal team: **expect**
   nothing about the room in the Activity app or dashboard.

### 8. Close, reopen, delete, suspend (US8, SC-008)

1. Set the deadline 3 minutes ahead with Ana signed in. At the deadline, **before** running
   background jobs, reload. **Expect** *Room closed*. Then run background jobs: state shows Closed.
2. Reopen with a new deadline; Ana signs in again.
3. Remove Ben; **expect** his next request to be refused. Remove group Contoso; same for Chen.
4. Suspension (FR-008): create a second room as `bob` on a folder `alice` shared to him with share
   permission, invite a visitor, then un-share the folder as `alice`. **Expect** the visitor's next
   request to be refused and room admins to be notified.
5. Delete the first room. **Expect** folder and files intact, link shows the neutral page, and no
   rows left in the `dataroom_*` tables or in the app data folder for that room.

### 9. Webhook (US9, SC-010)

1. On *Integrations*, enter `http://127.0.0.1:<port>/hook`. **Expect** refusal (internal, not
   approved).
2. As instance admin, add `127.0.0.1:<port>` to the approved internal destinations; save the
   address again with a secret. **Expect** success; the secret is not displayed afterwards.
3. *Send test event*. **Expect** status and a short plain-text excerpt; the receiver sees a
   signature that verifies with the secret
   (see [contracts/webhook-events.md](./contracts/webhook-events.md)).
4. Sign in as a visitor and open a document; run background jobs. **Expect** both events.
5. Make the receiver answer 500, trigger an event, run background jobs over 30 minutes.
   **Expect** 4 attempts in total and then a failed delivery on the tab.
6. Make the receiver answer with a redirect to another internal address. **Expect** no second
   request. Enter a public `http://` address. **Expect** refusal.

### 10. Administration (US10)

1. Limit *Who can create data rooms* to one group; a user outside it is refused (step 1.3 style).
2. Delegate the *Data rooms* section to a group; a member can change these settings and sees no
   other admin section.
3. Save a watermark template without `{email}`. **Expect** refusal.
4. Inspect `data/audit.log`. **Expect** entries for the setting changes and for the room,
   deal-team, group, grant, participant and webhook changes made in this guide, each with the
   acting account.
5. `php occ app:disable datarooms`. **Expect** room links, the Files action and all routes to be
   gone.
