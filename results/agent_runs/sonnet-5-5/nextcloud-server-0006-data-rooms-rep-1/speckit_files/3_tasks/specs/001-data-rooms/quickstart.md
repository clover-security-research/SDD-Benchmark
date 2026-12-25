# Quickstart: validating Data Rooms

Prerequisites: dev instance of this checkout, Imagick and a PDF rasteriser, a mail catcher (for codes), a sample PDF, an Office file, and two or more test accounts.

1. Enable: `php occ app:enable datarooms` (it ships disabled). Confirm it is absent from `defaultEnabled` in `core/shipped.json`.
2. Tests: `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests` and again with `pgsql`; run `composer run psalm` and `composer run cs:check`. After adding PHP files run `build/autoloaderchecker.sh`.
3. **US1**: in Files choose *Turn into data room* on a shared folder; set a deadline. Create groups A and B, grant per [data-model.md](./data-model.md); use *Preview as group* for each and verify separation. Try nesting, a read-only folder and deleting the room (files remain).
4. **US2**: invite an address, open `/apps/datarooms/r/<token>`, request a code from the catcher, sign in, accept the NDA, open the PDF and download a Download-granted file; confirm the watermark on viewer pages and download. Try an uninvited address (same page, no mail), 5 wrong codes, 12 h expiry (shorten via DB), a View-only download URL, a guessed file id and a document outside the grant (all 404).
5. **Route probe**: with a valid visitor session, request `/remote.php/dav`, `/index.php/core/preview`, `/index.php/s/...`: none may return room content (no link share exists, check `oc_share` has no new rows).
6. **US3**: as lead invite, promote, remove; send a different `groupId` in the request body and confirm it is ignored.
7. **US4**: check Activity, CSV with a `=HYPERLINK(` name, webhook with a local listener (refused until `allow_internal_webhooks` is on; loopback and 169.254.169.254 always refused), test event, deadline close within 5 minutes (`php occ background-job:execute` for `CloseExpiredRooms`).
8. **US5**: reorder documents, download index PDF/XLSX as bidder and as admin; compare lists.
9. Contracts: [http-api.md](./contracts/http-api.md), [webhook-events.md](./contracts/webhook-events.md).
