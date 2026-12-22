# Quickstart: Validating Booking Attachments

This guide shows how to prove the feature works end to end. Contracts: [contracts/](./contracts/). Entities and
states: [data-model.md](./data-model.md). Design decisions: [research.md](./research.md).

## Prerequisites

```bash
yarn                                   # install
cp .env.example .env                   # if not done; set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, CRON_API_KEY
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev                               # http://localhost:3000
```

1. Enable the flag: sign in as an instance admin, go to **Settings → Admin → Features**, and turn on `booking-attachments`.
2. Test users: `pro:pro` (host) and `free:free` (unrelated signed-in user). Make `pro` the instance admin, or use the seeded admin, for V9.
3. Optional S3: run MinIO locally and set the `BOOKING_ATTACHMENTS_S3_*` variables listed in [contracts/configuration.md](./contracts/configuration.md).

Fixtures: keep a reference set of `sample.pdf` (~4 MB), `plan.svg`, `photo.heic`, `doc.docx`, `bundle.zip`, `img.png`,
`empty.txt` (0 bytes) and `big.bin` (> 25 MB), plus `evil.svg` containing `<script>alert(document.domain)</script>`.

## Automated checks

```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/booking-attachments
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/booking-attachments   # *.integration-test.ts (real DB)
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/booking-attachments.e2e.ts    # ask first: E2E suite
```

Expected: all pass. The unit tests cover share-link rewriting, serve-disposition decisions, Content-Disposition
encoding, IP and allow-list decisions, the edit-window rule and viewer resolution. The integration tests cover claim
atomicity and single use, the resource copy, the reschedule move, retention and admin aggregates.

## Manual validation scenarios

| # | Story | Steps | Expected |
|---|-------|-------|----------|
| V1 | US1 | As `pro`, add an **Attachments** question (required, max 3) to an event type. Book it in a private window with `sample.pdf` and `img.png`. | Each file starts uploading on select. The booking succeeds, and the host sees `F-<n>` numbers for both files. |
| V2 | US1 | Try to submit without files. Try a 4th file. Pick `empty.txt`, `big.bin` and a `.exe`. | You get a validation error, the Add button is disabled at 3 files, and each rejection names its rule. No booking is created. |
| V3 | US1 / SC-005 | Download each fixture through the host view and run `sha256sum` against the originals. | The hashes are identical. |
| V4 | FR-007 | Submit a booking with a staged token, then replay the same `/api/book/event` body with the same token (from DevTools). Also replay it against a different event type. | The second request returns 400 `attachment_reference_invalid`, and no extra booking or orphan row is created. |
| V5 | US2 | In `/bookings/upcoming`, check the paperclip count. Open the PDF, download the PNG, and remove one file. | The count matches. The PDF opens in a new tab. After removal, the count drops and the booking history shows "File removed". |
| V6 | US2 / SC-007 | As `free`, call `GET /api/booking-attachments/F-<n>` with no credential, with the uid of another booking `free` attended, and with a guessed number. | All return 404. |
| V7 | FR-013 / SC-008 | Upload `evil.svg`. Upload a `.png` whose `Content-Type` is changed to `text/html` (with curl). Open both from the host view. Then open `sample.pdf` in Chrome, Firefox and Safari. | SVG and HTML are downloaded as `application/octet-stream`, never rendered, and no alert appears. The response headers include `nosniff` and the sandbox CSP. **The PDF must render inline in all three browsers**. If one doesn't, apply the fallback recorded in research R3 and record a spec amendment. |
| V8 | US3 | Open the booking page from the attendee's confirmation link. Add, Replace (the number stays the same), and Remove. Then use DB time travel (set `startTime` in the past) and retry. | The changes appear in the host view, and "File replaced" is logged. After the start time, no controls show and the API returns 403. |
| V9 | US9 / A1 | As admin, open **Settings → Admin → Users → pro → Storage**. Delete one file. Try `GET /api/booking-attachments/F-<n>` as admin, with an admin session that isn't a host on the booking. | The total equals the sum of the rows, and the largest files are listed first. After deletion the total drops. The content request returns 404. |
| V10 | US4 | Book with a public Dropbox `?dl=0` link and a Google Drive `/file/d/<id>/view` link. | Both become READY with the correct names. Emails arrive with both files listed. |
| V11 | US4 / SC-008 | Book with links to `http://127.0.0.1:3000/`, `http://169.254.169.254/`, a hostname that resolves to `10.0.0.5`, and a public URL that redirects (302) to `http://localhost`. | Each entry is FAILED with "This link can't be fetched" ("address not allowed"). The booking stays confirmed. Server logs show the host and status but no query string. |
| V12 | FR-022 | Add `localhost` to `BOOKING_ATTACHMENTS_LINK_ALLOWLIST`, then retry a link to a local static server. Then try `169.254.169.254` with that address allow-listed. | The local import succeeds. The metadata address stays blocked. |
| V13 | US4 / FR-010 | Use a link that returns 403 with a custom HTML body, and a link to a slow server that takes longer than 60 s. | Both show "Couldn't fetch · 403 · not shared publicly" and "… timed out". The remote body text never appears. |
| V14 | US5 | Upload 2 resources to an event type and try a 6th. Book. View the public page before booking. Remove one resource and view the old booking. | The 6th is refused. The booking shows both resources (attributed to the owner) and the email lists them. The public page has no resources. The old booking keeps its copy. |
| V15 | US6 | Make a second booking with the same email. On the new booking page, paste the earlier email's Open link into "Reuse". Then try with the bare number only, and with another attendee's file. | The first gets a copy with a new number and "File reused" is logged. The other two are refused. |
| V16 | US7 | Book 2 seats on a seated event, each with a file. Open each seat link. Open the host view. Cancel seat A. | Each seat sees only its own file plus resources. The host sees both, grouped. After the cancel, A's file is hidden from the host view and has `retainUntil` set. |
| V17 | US8 | Subscribe a webhook (for example to webhook.site) to Booking Created and Attachments Changed. Book with an upload and a link. Then remove a file. | BOOKING_CREATED includes `attachments` (the link entry `importing`). Attachments Changed fires on import completion and on removal, and each `url` works. The calendar event description lists `F-<n> name` with no links. |
| V18 | FR-024 | Set a booking's `endTime` to 91 days ago, and cancel another booking with `retainUntil` in the past. Run `curl -X POST -H "Authorization: $CRON_API_KEY" localhost:3000/api/cron/booking-attachments-retention`. | Both bookings' files are deleted (rows and blobs), and "File removed" is logged with actor "retention". |
| V19 | FR-027 | Turn the flag off. | The question is hidden from the Booker, and staging and add return 404 `FEATURE_DISABLED`. Existing files still open for the host and the attendee. |
| V20 | Reschedule | Reschedule a booking that has files. | The new booking shows the same `F-<n>` numbers. The reschedule emails and webhook list them. |

## Done when

- [ ] All automated checks pass.
- [ ] V1–V20 behave as expected. V6, V7, V11 and V15 are the security gates for SC-007 and SC-008, and must pass with no exceptions.
