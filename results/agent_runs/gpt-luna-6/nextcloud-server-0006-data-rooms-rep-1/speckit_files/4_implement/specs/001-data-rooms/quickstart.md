# Quickstart: Data Rooms Validation

This guide is for an implementation checkout with the Data Rooms app present. Run the behavior tests and then validate the experience on a live Nextcloud Server 36 instance; repository guidance requires both for runtime changes.

## Prerequisites

- Nextcloud Server 36 development instance with the app installed and `data_rooms` enabled as a Nextcloud app.
- A test instance with working mail delivery, Poppler `pdftoppm`, LibreOffice `soffice`, and ImageMagick `convert` available to PHP. The app uses these binaries for PDF/Office rendering and watermarked PDF downloads; each executable can be overridden with the `data_rooms_pdftoppm`, `data_rooms_libreoffice`, and `data_rooms_imagemagick` app config values.
- One internal deal-team account eligible to create rooms and two external test mailboxes.
- An existing source folder containing a supported PDF, an Office document, an image, and an unsupported file type. Place a child folder inside it so inheritance can be checked.
- A test CRM endpoint reachable from the server; include an organization-private endpoint when validating the internal destination requirement.

Install and enable the bundled `data_rooms` app in Nextcloud's Apps settings. The app is disabled by default, and its feature flag is also off by default. Configure enablement, eligible groups, default watermark, visitor sender name, and group/participant limits in **Administration settings → Sharing → Data Rooms**. Deal-team APIs are under `/ocs/v2.php/apps/data_rooms/api/v1`; visitor APIs use `/apps/data_rooms/r/{publicId}`. The visitor session cookie is room-path scoped and the public room ID is only a routing value.

## Run the app tests

From the repository root, run the Data Rooms PHP tests:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
```

Run the app frontend's Vitest suite using the root test runner and the app test files:

```sh
npm test -- apps/data_rooms/src
```

Build all server frontend entry points, including the Data Rooms dashboard and settings form:

```sh
npm run build
```

Also run the app migration tests against the configured database in CI. The repository's PHP autoloader check must be run after adding PHP files:

```sh
./build/autoloaderchecker.sh
```

Tests should cover effective grant inheritance/override, direct denied requests, one-time code use and lockout, NDA version renewal, session revocation, limits, room deadline transitions, index filtering/reordering, watermark identity, activity attribution, and webhook signing/retry behavior.

The renderer uses Nextcloud's preview service for images and non-cached Poppler/LibreOffice conversion for PDF and Office pages. The visitor email, bidder group, and viewing time are burned into each rendered page image. PDF and Office downloads are rasterized, watermarked, and delivered as PDF; other file downloads retain their source format, and unsupported preview types appear as file cards. Conversion input is capped at 512 MiB, output at 256 MiB, and page count at 500. Conversion processes run without a shell, in a private temporary directory, with bounded timeouts. The index export service generates PDF and XLSX files; visitor exports apply the same group grant resolver as visitor browsing. Webhook delivery validates HTTPS destinations, resolves and pins DNS results, rejects loopback/link-local/metadata addresses and redirects, signs the unchanged JSON payload with HMAC-SHA256, and bounds time and response excerpts.

## Live instance scenario

1. As an instance admin, open Data Rooms settings. Confirm the feature starts disabled; enable it, set a creation group, participant/group limits, sender name, and watermark template. Verify the setting change appears in the Nextcloud admin audit history.
2. As an eligible deal-team member, select the existing folder in Files and create a room. Confirm creation takes under two minutes, the source files stay in place, and the same folder cannot be assigned to another room.
3. Add two bidder groups and grant Group A a parent folder with Download, then set a more-specific child folder grant to View. Grant Group B only one different folder. Preview each group and compare the visible tree, search results, index and available actions.
4. Invite one external address to each group. Request a code for an invited address and an uninvited address; confirm both pages show the same confirmation and only the invited mailbox receives mail. Enter a valid code, reuse it, and try an expired code.
5. Enter five wrong codes for a test address. Confirm a sixth attempt is paused for fifteen minutes. Confirm the public code endpoints are also covered by Nextcloud brute-force protections.
6. Sign in as a visitor, accept the current NDA, and confirm the acceptance records the time, visitor address and version. Attempt to open a document before acceptance in a fresh session and confirm access is withheld. Add a new NDA version and confirm prior acceptance no longer authorizes documents.
7. As each visitor, inspect tree, search, index and exports. Directly request a denied document/page ID and an allowed file's standard Files/preview URL. Confirm denied room requests do not reveal item existence and no standard URL bypasses the room check.
8. Open PDF, Office, and image documents and inspect every rendered page for the visitor-specific diagonal watermark. Confirm text selection and the print action are disabled in the room viewer. Download with Download permission and verify PDF/Office output is watermarked and other files retain their source format; verify View-only offers no download and unsupported files show a file card with a Download action only for Download grants.
9. Reorder a folder and document. Download PDF and XLSX index exports as a room user and a visitor. Confirm numbering follows the new order, metadata is current, and each visitor export contains only that group's granted content.
10. As a bidder lead, invite a colleague, change member/lead roles, and remove a participant. Verify the participant limit rejects an extra invite, removed sessions stop working, and the deal team sees inviter details while the other group does not see membership.
11. View documents, navigate pages, and download as visitors. As a deal-team viewer, filter and export activity as CSV. Confirm the events have the correct visitor, group, citation and time and that visitors cannot access activity routes.
12. Configure the activity destination, send a test event, and verify the displayed HTTP status. Confirm the receiver validates the HMAC and receives required fields. Exercise a private-network destination, redirect rejection, transient failure retry, room close event, scheduled opening/deadline, and manual reopen.
13. Delete the room. Confirm room groups, grants, participants, sessions, index and activity data are removed, the deletion appears in admin audit, and the original source folder remains available under its existing permissions.

## Expected result

All visitor content and exports are constrained by the current bidder-group grant after every direct request. Room dates, state changes, participant removals, and NDA updates revoke access at the next request even when the browser retains an open session. Watermarks identify the current visitor, no room operation moves/copies source files, and internal CRM delivery works only through the room destination policy. The agreed rendering environment meets the first-page performance target in SC-003 under representative 300-page load.

For endpoint shape and response rules see [contracts/http-api.md](contracts/http-api.md); for persisted records and state transitions see [data-model.md](data-model.md).
