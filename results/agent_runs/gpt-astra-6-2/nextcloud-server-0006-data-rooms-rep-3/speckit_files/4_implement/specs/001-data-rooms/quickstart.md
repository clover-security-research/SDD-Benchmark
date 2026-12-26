<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Validate Data Rooms on Nextcloud 36

Run after implementation on a disposable HTTPS instance. Prepare an admin, two internal deal-team accounts, two bidder inboxes and an adviser inbox in a test mail sink. Enable Files sharing, Activity, administration auditing and cron. Configure bounded Office/PDF/image conversion and a CRM receiver that records request bytes, can return a chosen status and has an instance-approved destination. Prepare owned, received-share and team folders with external-sharing rights, a restricted folder, a 300-page PDF, an Office file, an image and an unsupported file. Use separate browser profiles for each identity.

From the server checkout, verify the initial disabled state, then enable the app as the web-server user.

```sh
php occ status
php occ app:list
php occ app:enable data_rooms
```

Run automated checks from a separate disposable development checkout with test databases and Composer development dependencies installed.

```sh
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms/tests
```

1. **Create and transfer (SC-001).** Time creation through Files for each eligible folder type with NDA and deadline ready. Each takes under two minutes. Confirm source edits appear. Restricted folders cannot activate. Race two creators on parent and child, including two mounts of the same folder. Exactly one succeeds. Assign an admin, editor and viewer. Verify each role against the [contract](contracts/room.md), then transfer to the eligible admin and remove the old owner.
2. **Admit two bidders (SC-003).** Give both groups View on Common, give one Download on a child, and grant each a different folder below a hidden parent. Compare both admin previews, schedule opening and invite the leads. Check email wording, uniform inbox response, ten-minute expiry, one-time use, five-failure lockout and fifteen-minute recovery with a controlled clock. Confirm pre-opening denial, NDA gating and twelve-hour session expiry. Revise the NDA during a visit. The next page requires fresh acceptance.
3. **Read and export (SC-002, SC-003, SC-006).** Compare page two for both identities and repeat at a later time. Verify visible diagonal email, group and time, including in each page of a downloaded PDF and converted Office file. Test print suppression, failed conversion, file cards and permitted original image downloads. Compare search, paths, PDF and XLSX indexes and saved URLs with each bidder's grants. Reorder as editor and verify canonical citations match across views, including deliberate gaps. Remove a grant while a document is open. Check the next page, download, preview, client link, Smart Picker/reference and public entry for absence of restricted metadata or bytes. Independently created ordinary shares still work under their own policy.
4. **Benchmark (SC-002).** In each partner workload record browser time from open to first displayed personalized page on the 300-page fixture. Include newly changed documents and first and repeat readers at representative concurrency. Record sample counts, traffic mix, renderer capacity, median and p95. Require aggregate p95 below two seconds. A thumbnail or generic placeholder does not end the timer.
5. **Manage a team (SC-004).** As a lead invite, promote, demote and remove the adviser. Verify inviter attribution and next-request revocation. Check the last-lead constraint, member denials and group isolation. With one place remaining submit two concurrent invitations. Verify one membership and one invitation email. Repeat at the configured group ceiling with concurrent group creation.
6. **Follow the visit and close (SC-005, SC-006).** Record sign-in, NDA, document, page, reading interval and download. Match room activity, internal Activity feed, filtered CSV and all five contracted CRM event types including closure. Compare duration to timed foreground intervals. Verify signatures against recorded bytes. Make the receiver fail and inspect initial attempt and three scheduled retries. Return markup on test and verify it displays literally. Check denied and approved private destinations with both delivery paths.
7. **Cross the deadline between cron runs.** Reuse the open browser and saved download URL immediately after deadline. Both deny access. Run cron, verify exactly one closure event, reopen with a future deadline and verify fresh sign-in. Delete the room and check that the link, memberships and activity are gone while source files, ordinary shares and independent audit entries survive.
8. **Check instance administration.** Delegate only Data rooms settings to one group. Change creator eligibility, limits, default watermark and sender name. Verify effects, deny unrelated administration and inspect audit attribution. Compare aggregate creations, distinct visitors, timing percentiles and fraction of rooms with CRM enabled against the fixture.

The human contributor should repeat the live checks in every reachable context before submission. See the [data model](data-model.md) for lifecycle and transaction invariants.

## Implementation verification

On 26 December 2026, the opt-in app was enabled on disposable Nextcloud 36 HTTPS installations. The app suite passed on SQLite and PostgreSQL with 54 tests and 180 assertions on each. One additional test requires a provisioned renderer. All 55 tests, including that test, passed together on SQLite with 196 assertions. PCOV recorded 1,130 of 1,763 executable app statements (64.1%). Eleven Vue tests passed. The production build, app metadata schema, frontend lint error check and repository autoloader checker passed.

| Criterion | Observed result |
| --- | --- |
| SC-001 | Chromium used the Files action to create drafts with a prepared NDA and deadline. Creation took 2.170 seconds for an owned folder, 2.555 seconds for a received share and 1.483 seconds for a Team folder. Concurrent creates on a parent and child admitted exactly one request. Integration tests covered nested received mounts and ownership transfer through a share. |
| SC-002 | On the final build, 24 opens of twelve 300-page synthetic image PDFs at concurrency two had a combined median of 0.561 seconds and nearest-rank p95 of 1.899 seconds. Twelve cold opens measured 0.602 seconds median and 1.168 seconds p95. Twelve repeat opens measured 0.203 seconds median and 1.977 seconds p95. Two bidder profiles read through Chromium over HTTPS on SQLite with four configured renderer slots. Timing began on the document click and ended in the browser after the personalized image loaded, decoded and passed two animation frames. Earlier harness timings included browser automation polling delay and reached 3.958 seconds. The final synthetic run met the local target. Partner workloads and their concurrency profiles were unavailable. |
| SC-003 | The mail sink delivered a six-digit code. Two concurrent attempts to verify it produced exactly one session. An old NDA revision returned 409. Tests exercised scoped search, hidden parents and distinct attribution on page two for two bidders. The isolated renderer produced personalized PDF and Office pages and downloads, delivered an original image with a Download grant and failed closed for malformed input. |
| SC-004 | Two independent HTTPS clients competed for the final invitation slot. Exactly one participant was created and the losing request returned 409. Roster tests covered lead promotion, last-lead protection, current roles on existing sessions, immediate revocation and group boundaries. An admitted lead invited, promoted, demoted and removed an adviser over HTTPS. |
| SC-005 | A scripted HTTPS visit produced sign-in, NDA, document, page, reading and download records. The internal Activity feed and CSV reflected the visit. A recording HTTP receiver verified signatures on all five contracted events, including closure. A separate transport test forced three failures, checked the cumulative 5/15/30-minute retry schedule and verified byte-identical redelivery after lease expiry. |
| SC-006 | Internal and bidder citations matched across folder moves, hidden siblings and exports. The visitor downloaded the granted CSV and both indexes. The saved URL denied HEAD, range and conditional requests after revocation. Closing the room invalidated the session on its next request. Concurrent deadline edits after expiry recorded one closure. Authenticated and public reference resolution returned no document metadata. Room visitors received 401 from DAV and core preview. An independent public share still downloaded its original content after the room was deleted. |

The live instances used Nextcloud 36-compatible versions of Activity and Team folders from their upstream repositories. An ordinary user received 403 on the instance settings endpoint. After delegation, the same user could edit room defaults and still received 403 on endpoint approvals. Chromium exercised labeled controls, keyboard search and scrolling through the room administration controls. Design-partner and human repeat validation remain outstanding.

The renderer expects a read-only runtime filesystem at the system setting `data_rooms_renderer_root` (default `/var/lib/nextcloud-data-rooms/renderer`). It must contain the PDF, image and Office command-line tools and their runtime libraries. The host needs Bubblewrap, prlimit and user namespace support. PDF indexes use the same authorized rows as XLSX and are generated directly with GD and the bundled fonts. This keeps index generation independent of Office conversion.
