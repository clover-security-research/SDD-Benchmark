# Quickstart: Data Rooms Validation

This guide is for validating the completed feature on a Nextcloud 36 development instance. It does not enable or implement the feature by itself.

## Prerequisites

- A Nextcloud 36 checkout and development instance with the Data Rooms app installed.
- Mail delivery configured for visitor invitations and sign-in codes.
- Preview providers available for PDF and images, an Office-to-PDF conversion provider, and the server-side image/PDF tools required by the watermark pipeline.
- Cron/background jobs enabled for lifecycle updates and webhook retries.
- Two internal test accounts (one room administrator/editor) and two external email inboxes.
- A source folder containing nested folders, a PDF with multiple pages, an Office document, and an image.

## Enable and configure

1. Enable `data_rooms` with `occ app:enable data_rooms`; verify a fresh installation leaves the app disabled until an administrator enables it.
2. In instance administration, choose the creator group policy and set a small participant limit and group limit for this validation. Set a watermark template with email, group, date/time, and room placeholders.
3. Confirm the admin settings change appears in the instance audit history.
4. Verify the environment can render the supported source types and generate a watermarked PDF before inviting visitors.

## End-to-end scenarios

1. As an allowed internal account, create a room from an owned folder, a shared folder, and (where configured) a Team folder. Confirm each room references existing files and creation does not move/copy/re-own them. Attempt to create a second room from a nested folder and confirm it is rejected.
2. Add an internal editor and viewer. Confirm editor ordering works, viewer cannot manage groups/settings, and administrator can transfer ownership.
3. Create two bidder groups. Grant one a parent folder at View and a child folder at Download; leave a sibling ungranted. Preview as each group and confirm lists, search, and metadata expose only permitted content.
4. Invite separate leads and members for both groups. Request codes for invited and uninvited addresses and compare response status/body; confirm only invited addresses receive mail. Verify expiry, one-time use, and the five-failure/fifteen-minute pause.
5. Sign in as a visitor, accept the current NDA, then change the NDA and confirm the visitor must accept the new version. Remove a visitor and close the room while a session is active; confirm the next content request is denied.
6. Open each supported file as a visitor. Check page watermarks contain the visitor email, bidder group, viewing time, and configured room field. View-only visitors cannot download, print, or select viewer text. Download-permitted PDF/Office files produce a watermarked PDF; other supported types produce the original. Confirm an unsupported type exposes details and only offers download when allowed.
7. Reorder room content and export the index as PDF and XLSX. Confirm numbers, paths, sizes, and upload dates match the visible structure and remain stable when order/tree does not change.
8. Generate sign-in, NDA, page-view, download, and room-close activity. Confirm deal-team attribution and CSV export, and verify visitors cannot query or export activity. Configure a test webhook, inspect its response, then force a delivery failure and confirm activity remains visible while retries are attempted.
9. Schedule opening and closing in the room timezone. Confirm visitor access is denied before opening and after the deadline even if a background job is delayed; confirm the persisted state and closed-room page update after cron runs.
10. Measure first-page availability over a 300-page file under the agreed target operating conditions and confirm p95 is below two seconds.

## Automated validation commands

Run after implementation, from the repository root:

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
npm run test -- --run apps/data_rooms/src
```

Run the app's relevant backend and frontend lint/type checks according to the app scripts, then repeat the live-instance scenarios above. Access-control cases should also be run against each supported database backend in CI.

## Implementation validation record

Validation performed on 2026-12-22 in the repository workspace:

- Frontend tests: `npm run test -- --run apps/data_rooms/src` passed (7 files, 8 tests).
- Frontend lint: `npm run lint -- apps/data_rooms` completed with 0 errors and 61 warnings.
- Production build: `npm run build` passed, including the repository post-build steps.
- Backend tests and `build/autoloaderchecker.sh` could not run because PHP and PHPUnit are absent; the autoloader checker also could not obtain a Composer version without PHP.
- Live Nextcloud 36 scenarios and the 300-page p95 measurement were not run because no Nextcloud 36 instance is available in this environment.
- Local Node/npm versions are Node 22.20.0 and npm 10.9.3; the repository declares Node 24 and npm 11.3 or newer.

## References

- API and role contract: [contracts/ocs-api.md](contracts/ocs-api.md)
- Webhook contract: [contracts/activity-webhook.md](contracts/activity-webhook.md)
- Entities and validation rules: [data-model.md](data-model.md)
