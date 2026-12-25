# Research: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves every open technical question for the plan. Where no interactive
clarification was possible, the decision recorded here was taken by the planner. Each
decision lists the alternatives considered so a reviewer can overturn it.

## R1. Where the feature lives

**Decision**: Implement as a new bundled app `apps/datarooms` (app id `datarooms`,
PHP namespace `OCA\DataRooms`), matching the spec's assumption that the app is named `datarooms`.

**Rationale**: FR-044 requires ordinary public link shares to stay unchanged. Putting rooms
into `apps/files_sharing` would couple the new access model to the existing share code path.
A separate app keeps the new behaviour behind its own routes, tables and permissions and can
ship disabled (FR-041) through the normal `appinfo` mechanism.

**Alternatives considered**:
- *Extend `apps/files_sharing`*: rejected, see FR-044 above and the risk of regressing link shares.
- *Put everything in `apps/files`*: rejected, it would mix a visitor-facing product into the
  core files UI and make the feature impossible to disable as one unit.

## R2. Folder access and ownership

**Decision**: A room stores the folder's file id. Every read resolves the node through
`OCP\Files\IRootFolder` by file id, never through the requesting user's view. The room records
the folder's storage owner (`folder_owner_uid`), refreshed on ownership transfer, and records the
room owner separately for accountability. A folder shared to a deal-team member who later loses
the share keeps working for the room because resolution does not depend on that user's share.

**Rationale**: Matches the spec's ownership decision and edge case (shared folder unshared,
room owner leaves). It also means a visitor can never reach the file through a user view.

**Alternatives considered**:
- *Resolve through the room creator's user folder*: rejected, breaks when that user leaves.
- *Copy the folder into app data*: rejected, violates "documents stay where they are; nothing is copied".

**Verified (T007)**: `IRootFolder` offers `getFirstNodeByIdInPath(int $id, string $path): ?Node` and
`getByIdInPath()` (`lib/public/Files/IRootFolder.php`, since 29.0.0 and 24.0.0). Neither is user-independent:
the `$path` names a user folder (`/{uid}/files`), and `lib/private/Files/Node/Root.php` searches the mounts
of the user cache for that file id. A team folder is found through any account that has it mounted, so a
lookup succeeds for a team folder when the chosen uid has a mount on it. No call without a path is documented.

**Chosen lookup**: `getFirstNodeByIdInPath($folderFileId, '/' . $folderOwnerUid . '/files')`, with
`folder_owner_uid` as the stored account. A null result means the room cannot read the folder through that account.
Choosing another account with a mount is not verified and is not implemented.

## R3. Document preview and page rendering

**Decision**: Page images are produced server-side in a dedicated renderer service
(`Service/PageRenderer`). PDFs are rasterised page by page with the Imagick extension, the same
engine the core PDF preview provider uses. Office files are first converted to PDF through the
instance's existing document conversion path, then rasterised the same way. The raster of each
page is cached in the app's app-data folder, keyed by file id, file etag (version), page number
and render size. The cache is shared by all visitors.

**Rationale**: `OCP\Preview\IPreview::getPreview()` returns a single image per file with no page
parameter (checked in `lib/public/IPreview.php`), so it cannot deliver per-page images. Caching the
raw page, and overlaying the watermark per response, means the expensive work happens once per
document version and page size (SC-005) while each visitor still gets their own watermark (SC-006).

**Alternatives considered**:
- *Cache one watermarked image per visitor*: rejected, multiplies render cost by visitor count (SC-005).
- *Use `IPreview` for thumbnails only and stream the PDF to the browser with pdf.js*: rejected,
  the spec requires server-rendered page images (FR-021) so text cannot be copied from the page.

**Verified (T008)**: Core has no Office-to-PDF entry point. The only Office conversion is
`OC\Preview\Office::getThumbnail()` (`lib/private/Preview/Office.php`). It runs LibreOffice with
`--convert-to png` for a single image scaled to the requested size, and the binary comes from the
`preview_libreoffice_path` system value or `IBinaryFinder::findBinaryPath('libreoffice')`
(`lib/private/PreviewManager.php`, around lines 399 to 420). `ImaginaryPDF` converts PDF only.

**Entry point to use**: `PageRenderer` runs the same LibreOffice binary with `--convert-to pdf` for one
file, using the same binary lookup and a per-file user profile directory as `Office::getThumbnail()`. This
is a new small call and not an existing public API. See D-T10 in `tasks.md`.

## R4. Watermark rendering

**Decision**: Watermark text is composed from the template (FR-023) for each request, then drawn
diagonally over the page image with Imagick. The template placeholders are `{email}`, `{group}`,
`{datetime}` and `{room}`. Unknown placeholders are left as typed.

**Rationale**: Imagick is already required for PDFs, so no new image dependency is needed.
Per-request drawing keeps the cached raster clean and unique to each visitor.

**Alternatives considered**: GD text overlay (works, but has weaker font and rotation support
than Imagick); pre-rendering watermarks into the cache (rejected, see R3).

## R5. Downloads with watermark (PDF and Office)

**Decision**: A PDF or Office download with a Download grant is a multi-page PDF built from the
watermarked page images, assembled with Imagick's PDF writer. No new dependency is added for this.

**Rationale**: Core has no PDF writer in `composer.json` (checked). Rasterising the pages keeps
the watermark on every page and matches what the viewer shows.

**Alternatives considered**:
- *`setasign/fpdi` (exists on Packagist) to import original pages and stamp a watermark*: rejected
  for this release. The free FPDI parser is known to be limited to older PDF versions (to confirm
  before any future reconsideration). Imported text would also remain selectable in the download.
- *`setasign/fpdf` drawing each page image*: viable, but adds a dependency for no gain over Imagick.

**Trade-off to record for review**: Downloaded PDFs are image-only, so text search and
selection in the downloaded file are not available. File size is larger than the original. The
deal team should confirm this is acceptable (see plan Decisions D4).

## R6. Index export formats

**Decision**: The room index is generated as XLSX with `phpoffice/phpspreadsheet` and as PDF
with `setasign/fpdf`. Both packages were confirmed to exist on Packagist (HTTP 200 on the
package metadata). Their licences (MIT for PhpSpreadsheet, FPDF's permissive licence) are
compatible with AGPL-3.0-or-later and must be checked again when added to `composer.json`.

**Rationale**: Neither format has a writer in core. Writing OOXML by hand with `ext-zip` is possible
but would be untested code in a security-relevant path. Both packages are well-known and maintained.

**Alternatives considered**: Hand-written OOXML (rejected, see above); `tecnickcom/tcpdf` (also
exists; rejected because it is LGPL and larger, with no feature we need); rendering the index PDF
through Imagick text drawing (rejected, poor table layout).

**Approval needed**: Adding these two composer dependencies is a repository decision. The plan
records them as proposed; implementation must not start the index tasks until they are approved.

## R7. Visitor identity, sign-in codes and sessions

**Decision**:
- Sign-in codes are 6-digit values generated with `OCP\Security\ISecureRandom`. Only a keyed
  hash of the code is stored (`ICrypto`/`IHasher`), together with expiry (10 minutes), a used flag
  and a wrong-attempt count.
- After 5 wrong codes for an address, sign-in for that address pauses for 15 minutes (FR-010).
- Requests to send a code are limited per address and per IP using `OCP\Security\RateLimiting\ILimiter`,
  and sign-in attempts go through `OCP\Security\Bruteforce\IThrottler` (FR-010 brute-force protection).
- For a non-invited address, the endpoint returns the same response and does no work beyond a
  constant-time delay, so the response does not reveal invitation status (FR-011).
- A visitor session is an opaque 256-bit token from `ISecureRandom`. Only its hash is stored. It is
  sent in an `HttpOnly`, `Secure`, `SameSite=Strict` cookie scoped to the room path. It lasts 12 hours (FR-013).
- Visitor sessions are separate from Nextcloud login sessions. Visitors never get a Nextcloud account.

**Rationale**: Reuses the core throttling and rate-limit services the spec refers to, instead of
writing new brute-force code.

**Alternatives considered**: Reusing Nextcloud's `ISession` for visitors (rejected, it would tie visitors to
the user session model and to the instance's login state); a JWT (rejected, cannot be revoked
immediately as FR-013 and the removal edge case require).

## R8. Email delivery

**Decision**: Codes and invitations are sent with `OCP\Mail\IMailer` using the instance's configured
mail transport. The sender display name comes from the data rooms admin setting (FR-042). Templates
are built with `IMailer::createEMailTemplate()`. Invitations from a bidder lead use the same
template as invitations from the deal team (FR-016).

**Rationale**: Spec assumption: email uses the existing outgoing email configuration.

## R9. Activity records and admin audit

**Decision**:
- Room activity (sign-ins, NDA acceptances, page views with time spent, downloads, room closed) is
  stored in the app's own table. This is the source for the activity view and CSV export (FR-030, SC-008).
- Events are also published to the instance activity log through `OCP\Activity\IManager` for the
  deal team (FR-032). The affected user is the room owner or the acting deal-team member.
- Admin audit entries (FR-043) are produced by dispatching `OCP\Log\Audit\CriticalActionPerformedEvent`,
  which `apps/admin_audit` already listens for (verified in `lib/public/Log/Audit/` and
  `apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php`).

**Rationale**: Reuses the existing audit and activity capabilities, as the spec requires.

**Verified (T009)**: No. `OCP\Activity\IEvent::setAffectedUser()` accepts any non-empty string of at most
64 characters (`lib/private/Activity/Event.php`, around lines 115 to 121). `Manager::publish()` checks only that
the event is valid and sends it to the consumers, without checking that the account exists
(`lib/private/Activity/Manager.php`, lines 105 to 121). A visitor has no account, and a visitor email can be
up to 320 characters, so a visitor cannot be the affected user. The consumers that store and show events live in
`apps/activity`, which is not in this checkout, so their handling of an unknown uid could not be checked.

**Fallback**: instance activity entries use the room owner or the acting deal-team member as the affected
user, and the deal-team member as author. Visitor events are written only to the room table (`datarooms_events`).

## R10. Webhook delivery

**Decision**:
- Each event is written to a delivery outbox table when it happens. A `QueuedJob` performs the HTTP
  request, so a visitor's request never waits for the endpoint (FR-036).
- Retries use `OCP\BackgroundJob\IJobList::scheduleAfter()` (verified in `lib/public/BackgroundJob/IJobList.php`)
  at about +5, +15 and +30 minutes after the first failure, giving 3 retries over 30 minutes. After
  that the delivery is marked abandoned and recorded.
- Requests go through `OCP\Http\Client\IClientService`. Internal hosts are reachable only because the
  webhook URL is set by a room admin and the client is created with `nextcloud.allow_local_address`
  (the mechanism in `lib/private/Http/Client/Client.php`). The data rooms admin cannot change this for
  visitors or other roles (FR-038).
- Payloads are signed with HMAC-SHA256 over the raw body. The signature goes in a header, and the
  secret is stored encrypted with `ICrypto`.
- Only `http` and `https` schemes are accepted (FR-033). Link-local addresses (169.254.0.0/16, including
  cloud metadata endpoints) are blocked even when internal hosts are allowed. The spec asks for a
  security review of this feature before release (see plan Decisions D6).

**Rationale**: The `webhook_listeners` app shows the same pattern (`QueuedJob`, `IClientService`,
per-request certificate bundle) and is a reference, not a dependency.

**Caveat**: Retry timing depends on background jobs running. The deployment must use cron, not AJAX
job execution, or retries are delayed. This is documented in quickstart.md.

## R11. Lifecycle (open, close, reopen)

**Decision**: A `TimedJob` runs every minute to open rooms whose opening date has passed and to close
rooms whose bid deadline has passed, then ends their sessions and sends `room.closed`. In addition, every
visitor request compares the current time with the deadline and state, so access stops immediately at the
deadline without waiting for the job. This meets SC-011 (no reads within 5 minutes of the deadline).

**Alternatives considered**: Only the job (rejected, up to a minute late and violates FR-013 under load).

## R12. Frontend and Files integration

**Decision**: The admin, deal-team and visitor UIs are Vue 3 (`vue ^3.5.46`) with `@nextcloud/vue ^9.15.0`,
the same stack as the rest of the repository. The "Turn into data room" action is registered in the
Files folder actions through `@nextcloud/files` (the mechanism used by `apps/files/src/actions/`), and it
is shown only to users in the allowed creation groups (FR-042, Story 1.3). The visitor room is a public page
served from the app, separate from public link shares (FR-044).

**To verify**: the registration hook for an action contributed by a non-files app, and the test runner used
for frontend unit tests in the existing apps.

## R13. Scale and performance

**Decision**: Design targets from the spec: up to 50 groups and 25 participants each per room (up to 1,250
visitors), first page of a 300-page document under 2 seconds at p95 (SC-004). Rasterisation runs only on a
cache miss. Access checks run per request against indexed tables (room id, group id, file id).

**Rationale**: Keeps the hot path to a few indexed queries and one cached file read plus watermark drawing.

## Summary of open items

| Item | Status | Owner |
|------|--------|-------|
| Confirm Office-to-PDF conversion entry point (R3) | Verified (T008): no existing entry point; new LibreOffice call | Implementer |
| Confirm `IRootFolder` lookup for team folders (R2) | Verified (T007): path-scoped lookup, stored owner uid | Implementer |
| Approve `phpoffice/phpspreadsheet` and `setasign/fpdf` (R6) | Decision needed | Maintainers |
| Confirm activity can record visitor subjects (R9) | Verified (T009): no; fallback to deal-team subject | Implementer |
| Security review of webhook internal access (R10, D6) | Required before release | Security team |
| Confirm watermark on non-PDF downloads (spec assumption) | Required before release | General Counsel |
