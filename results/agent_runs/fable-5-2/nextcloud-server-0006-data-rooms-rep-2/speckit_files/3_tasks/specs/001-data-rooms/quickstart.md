# Quickstart: validating Data Rooms

How to prove the feature works end to end on a development instance. Interfaces are described in [contracts/](./contracts/), data in [data-model.md](./data-model.md).

## Prerequisites

- A development instance of this checkout (Nextcloud 36), PHP 8.3 with the `imagick` extension and Ghostscript; LibreOffice with `preview_libreoffice_path` set, for Office documents.
- Mail delivery that can be read, for example a local mail catcher configured as SMTP server.
- A test receiver for webhooks on a public address (or a tunnel), and one on `localhost`.
- Background jobs set to *Cron*; for the timing checks, a job worker.

## Setup

```bash
npm ci && npm run build                       # front end
php occ app:enable data_rooms                 # the feature is off until this is done
php occ background-job:worker &               # needed for scenarios 8 and 9 timing
```

Accounts: `marc` and `sophie` (deal team), `eve` (has the folder read-only), `admin`. As `admin`, create a folder `Project Falcon` with subfolders `1 Corporate`, `2 Financials`, `6 Bidder-specific/Northwind`, `6 Bidder-specific/Contoso` and a few PDF, DOCX, PNG and ZIP files, among them a 300-page PDF and a file named `=cmd.pdf`. Share it with `marc` (with resharing) and with `eve` (read only, no resharing).

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms     # PHP unit and integration tests
npx vitest run apps/data_rooms                         # front-end unit tests
npm run playwright -- tests/playwright/e2e/data_rooms  # one full journey in the browser
composer run psalm                                     # static analysis
bash build/autoloaderchecker.sh                        # after adding PHP files
bash build/openapi-checker.sh                          # openapi.json in sync with the controllers
```

Expected: all pass. The permission matrix test fails if a controller method has no declared role or stage.

## Scenarios

Each scenario can be run on its own after the setup; the user story it proves is given in brackets.

1. **Create a room (US1)**. As `marc`: *Turn into data room* on `Project Falcon`, enter name, deadline and NDA. Expect a draft room, `marc` as owner, files unchanged. As `eve`: the action is not offered and `POST /rooms` for the folder answers `403`. As `marc`: try again on `Project Falcon/2 Financials` and expect `409` with a message that names no room. Open the room address in a private window: neutral page, no room name. As `admin`: the sharing tab of the folder shows "Data room, owner Marc".

2. **Groups, grants, preview, invitation (US2)**. As `marc`, add `sophie` as admin. As `sophie`: create groups `Northwind` and `Contoso`; grant `2 Financials` as *Download* and `6 Bidder-specific/Northwind` as *View* to Northwind; preview as Northwind. Expect `2 Financials`, and `6 Bidder-specific` containing only `Northwind`; no other name anywhere, search included. Grant a folder outside the room through the API: `404`. Invite `jana@northwind.example` as lead; the mail contains the room name and a *Join room* button and nothing else about the room.

3. **Sign-in and NDA (US3)**. Open the room. Request a code for the invited address and for `nobody@example.com`: same page, same answer, mail only for the invited one; compare response times over 50 requests each (SC-010). Enter a wrong code 5 times, then the right one: refused for 15 minutes. With a fresh room or after the pause: enter the code, then call `GET /api/tree` before accepting the NDA: refused. Accept; the room home shows only Northwind's folders. Request a document id from `1 Corporate` and a made-up id: identical `404`. Use the session cookie against a second room: no access.

4. **Viewer and watermark (US4)**. Open a PDF as Jana, then as a visitor of Contoso (after granting): every page carries only the viewer's own address, group and time. Open the 300-page PDF for the first time and measure time to the first page (SC-006). Under the *View* grant, try the download route, the platform's preview, public share and WebDAV addresses with the file id: nothing is returned. Under the *Download* grant: a PDF and a DOCX arrive as watermarked PDFs, the ZIP as original; a password-protected PDF fails with a message. Check that text cannot be selected and Ctrl+P does not print pages.

5. **My team (US5)**. As Jana: invite two addresses, make one a lead, remove one. With her session, send team requests using a participant id of Contoso (taken from the deal-team view): `404`, nothing changes. Invite an address that is already in Contoso: normal success. Demote herself while she is the only lead: `409`. Sign in as a member and call `GET /api/team`: `404`. As `sophie`: *Participants* shows who invited whom.

6. **Index (US6)**. As `marc`, reorder two items in `2 Financials`; numbers follow. Download the index as `marc` and as Jana in both formats: same numbers, Jana's file contains only granted documents. Open the XLSX: `=cmd.pdf` is text.

7. **Activity and closing (US7)**. As `sophie`: *Activity* lists Jana's sign-in, NDA acceptance, page views with time, download, each within a minute (SC-005). Export CSV and open it in a spreadsheet. As Jana: no activity route answers. As `eve`: no room events for the folder anywhere. Set the deadline two minutes ahead, stop the job worker, wait: Jana's next request shows *Room closed* although no job has run (SC-009). Reopen with a new deadline: Jana can sign in again. Remove Jana while she is signed in: next request refused.

8. **Webhook (US8)**. As `sophie`: save the public test receiver with a secret; trigger a sign-in, NDA, view, download and closing; the receiver gets five events with valid signatures within a minute (SC-012). Reload the tab: the secret is not shown and not in any response. Save `https://localhost/hook` and `http://<internal address>/hook`: refused with "destination not allowed", the local receiver gets nothing; repeat with a public name that redirects to `localhost` and with `allow_local_remote_servers` set to true: still nothing arrives (SC-011). As `admin`, approve `localhost:8443`; now delivery works. *Send test event*: status and a short plain-text excerpt appear. Stop the receiver: the tab shows the failure after the retries, and the visitor noticed nothing. As an editor: the webhook routes answer `403`.

9. **Administration and audit (US9)**. Fresh instance: the app is disabled. Limit *Who can create data rooms* to a group without `marc`: creation is refused. As a normal account, call the settings routes: refused; delegate the section to a group and repeat as a member: allowed. Read the audit log: every settings change and every action of scenarios 1, 2, 5 and 8 is there with the acting person; no secret and no code appears in any log.

10. **Owner loses the right (edge case)**. As `admin`, remove resharing from `marc`'s share. Jana's next request still works and `sophie` (who has the right, if the folder is shared with her with resharing) is now owner; the audit log shows the succession. Remove the right from every admin: Jana gets *Room unavailable*, room admins get a notification.

## Cleaning up

Delete the room as `sophie`: the folder and files are still there; the room address gives the neutral page; no rows of the room remain in the `dr_` tables and its renderings are gone from app data.
