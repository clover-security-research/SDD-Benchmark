# Quickstart: Legal Hold and eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [rest-api.md](./contracts/rest-api.md), [occ-commands.md](./contracts/occ-commands.md), [export-package.md](./contracts/export-package.md), [notifications.md](./contracts/notifications.md)

This guide proves that the feature works end to end on a live Nextcloud 36 instance. It is a run guide: the behaviour is defined in the spec and contracts, and the implementation details belong in `tasks.md`.

## Prerequisites

- A Nextcloud 36 development instance from this repository, with the `legal_hold` app present, and the dependent apps enabled: `files`, `files_trashbin`, `files_versions`, `dav`, `systemtags`, `settings`, `admin_audit`.
- A database supported by the server (sqlite is fine for a local check; pgsql or MySQL for a fuller test).
- Mail configured (or the log mailer) so that notification emails can be inspected.
- Background jobs run through cron or `occ background-job:worker` so queued searches, exports and deliveries complete.
- Four accounts: `admin` (instance admin), `legal` (member of the delegated legal section), `alice` and `bob` (custodians), and `carol` (not on any case, for access tests). Optionally `guest1`, a guest account for outside counsel.

## Setup

```bash
# from the repository root
./occ app:enable legal_hold
./occ app:enable admin_audit
./occ user:add --group=legal legal   # then add `legal` to the delegated legal section in admin settings
./occ background-job:worker
```

Expected: `legal_hold` is enabled; the delegated legal section is registered (FR-046); `legal` can open cases; `carol` cannot.

Run the automated checks before the manual steps:

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold
```

Expected: all unit and integration tests pass.

## Scenario 1: Open a case and control access (User Story 2)

1. Sign in as `legal`. Open **Cases** and create a case with name `Acme dispute`, matter number `M-2026-001`, and default hold type `notified`.
   - Expected: the case appears with status `open` and `legal` as owner.
2. As `legal`, add `bob` as a member. Add `guest1` as a member if you are testing guests.
3. Sign in as `carol`. Request the case by URL, and call `GET /cases/{id}` with its id.
   - Expected: the same `404` as for a non-existent id (FR-007). The case list does not show the case (FR-006).
4. Sign in as `bob` (a member, not owner). Try to add a member or close the case.
   - Expected: refused (FR-004). Member management and close are owner-only.
5. Sign in as `guest1` (if configured). Open the case and run a search.
   - Expected: allowed. Member-level work is permitted for guests (FR-003, FR-004).
6. Sign in as `legal` and check the admin audit log for `case opened`.
   - Expected: an admin audit entry exists (FR-043).

## Scenario 2: Place holds and preserve data (User Story 1)

1. As `legal`, add `alice` as a **notified** custodian and `bob` as a **silent** custodian.
   - Expected: `alice` receives a notification and an email with the case name, matter number, notice text and Acknowledge action within 1 minute (SC-001). `bob` receives nothing (SC-005).
2. As `alice`, create `contract.txt`, then delete it in Files.
   - Expected: `contract.txt` is in Deleted files as usual (FR-013). Its content is kept as a preserved copy.
3. As `alice`, overwrite `notes.txt` with new content.
   - Expected: the previous content is kept as a preserved copy, even if version expiry would remove it (FR-014).
4. As `alice`, empty Deleted files. Then run `./occ trashbin:expire` and `./occ versions:expire` (or the background jobs).
   - Expected: the preserved copies remain. Trash and version expiry do not run for `alice` (FR-015, SC-003).
5. As `bob` (silent), delete a file and check Files, Deleted files, notifications and email.
   - Expected: no hold indication anywhere (FR-012, SC-005). A preserved copy still exists for `bob`'s deletion.
6. Check `./occ legal_hold:holds:list`.
   - Expected: `alice` and `bob` are listed as held.
7. As `legal`, remove `alice` from the case, then close the case.
   - Expected: holds released (FR-017). Trash and version expiry resume on their next run. Preserved copies are removed by the next nightly cleanup (SC-004).
8. Check the case log for hold placement and release, and check that `bob` got no notices (US7 scenario 5).

## Scenario 3: Search (User Story 3)

1. Create a case with `alice` and `bob` as custodians. Give both a file and a calendar entry matching a phrase, dated inside the range. Delete one of `alice`'s files before the search (it must be under hold).
2. As `legal`, run a search: scope all custodians, sources Files and Calendars, modified-date range covering the data.
   - Expected: a result set appears when the search completes, with one row per matching item, grouped by custodian (FR-020, FR-022). The deleted file appears marked as deleted (FR-026 via D-8).
3. Make one custodian's calendar unavailable (for example, disable the Calendars app for that account in a test) and re-run.
   - Expected: that custodian is marked incomplete with the reason; the other custodians are unaffected (FR-021).
4. Re-run the result set, then delete it.
   - Expected: a re-run replaces result rows; deleting removes only the result set, not items, holds or tags (FR-023).
5. Try a search with a `selected` scope naming a user who is not on the case.
   - Expected: refused with `400` (US3 scenario 5).

## Scenario 4: Review and tag items (User Story 4)

1. Open an item from a result set in the item viewer.
   - Expected: preview, metadata, versions, current sharing status and the case's review tags (FR-025).
2. Tag the item `Responsive`, then `Not responsive`.
   - Expected: the latest tag shows; the case log has one entry per change (FR-028, FR-042).
3. Download the original.
   - Expected: the file is delivered and the download is logged (FR-027).
4. Edit the file in Files, then reopen it in the viewer.
   - Expected: the viewer shows the new version and current sharing, not the search-time state (FR-026).
5. Delete the file, then reopen it in the viewer.
   - Expected: it opens from the preserved copy and is labelled deleted (FR-026, SC-010).
6. Create a second case that also has `alice` as custodian. Open the same item there and check its tags.
   - Expected: the `Responsive` / `Not responsive` tag from the first case does not appear in the second case (US4 scenario 6).

## Scenario 5: Export a production (User Story 5)

1. From the result set, export items tagged `Responsive`.
   - Expected: a background export; when finished, the ZIP contains only tagged items (FR-030).
2. Open the archive.
   - Expected: `natives/<custodian>/<path>/` folders; `loadfile.csv` with one row per item and the SHA-256 of each native; `caselog.csv` present (FR-033, SC-009). Recompute a few SHA-256 values on the command line and compare.
3. Paste a list of item references from the export into **Export selected**, including one duplicate, one blank line and one unknown reference.
   - Expected: duplicates exported once; blank lines ignored; the unknown reference listed as `not found` (FR-031).
4. Paste a list of more than 50,000 references.
   - Expected: refused with a clear message stating the limit (US5 scenario 3).
5. As a case member other than the owner, create and download an export.
   - Expected: it succeeds and is recorded in the case log and in the admin audit log (US5 scenario 6).
6. Wait past the 30-day window, or advance the test clock, then download.
   - Expected: `410` and an expired status visible to admins (US5 scenario 5).

## Scenario 6: Deliver to a review platform (User Story 6)

Run against a local test endpoint (for example, a WebDAV server on the same network). An endpoint on an internal address needs the destination marked on-premises.

1. Add a WebDAV destination with its endpoint and credentials.
   - Expected: endpoint and name shown; the secret is stored encrypted and is never shown again (FR-035, FR-036).
2. Click **Test connection**.
   - Expected: HTTP status and up to the first 4 KB of the response are shown within 30 s (FR-039, SC-011).
3. Mark the destination as not on-premises and point it at an internal address.
   - Expected: connection refused (FR-038). Then mark it on-premises.
   - Expected: connection allowed (US6 scenarios 3 and 4).
4. Deliver an export to the destination.
   - Expected: the archive is present on the endpoint; the export shows the delivery status and last response (FR-040, FR-041).
5. Stop the endpoint and deliver again.
   - Expected: retries are scheduled with backoff for 24 hours; the status and last response update each time (FR-041, SC-012).
6. Make the endpoint redirect to another host, and then to an internal address.
   - Expected: redirects are followed to the final endpoint, and the internal hop is refused unless the destination is on-premises (research D-11).

## Scenario 7: Case log and admin view (User Story 7)

1. Perform each action in FR-042 on a test case: add and remove custodians, change hold type, run a search, open and tag an item, create and download an export, add a destination, deliver.
   - Expected: one log entry for each, with actor, time and subject (SC-008).
2. Download `GET /cases/{id}/log.csv` as a member, and open an export's `caselog.csv`.
   - Expected: both contain the log up to the time of the request or export.
3. Check the admin audit log.
   - Expected: only the FR-043 subset appears: case opened, closed, deleted or handed over; custodians added and removed; holds placed and released; exports created; deliveries.

## Access regression check

Run these as `carol` (not on the case), with a known item reference from the case:

- `GET /cases/{id}`, `GET /cases/{id}/items/{ref}`, `GET /cases/{id}/exports/{exportId}/download`.
  - Expected: the same `404` body for each, whether or not the case exists (FR-007, SC-006).

## Known limitations to report during review

- For silent holds, paused trash and version expiry may be noticed by the custodian (spec Assumptions). This is accepted for the design-partner review.
- Preservation covers changes made from the moment the hold is placed only (spec Assumptions).
- Reminders are sent regardless of out-of-office status (PRD open question 1).
