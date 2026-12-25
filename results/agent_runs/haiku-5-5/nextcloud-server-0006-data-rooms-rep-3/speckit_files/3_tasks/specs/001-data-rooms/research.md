# Research: Data Rooms

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

Each entry gives the decision, the reason, and the alternatives considered. Facts about the repository were checked in this checkout (Nextcloud `36.0.0 dev`, `version.php`). Package facts were checked on Packagist (`repo.packagist.org/p2`). Items marked **Open** are risks the first implementation slice must confirm on a live instance. They do not block the design.

## R-01: Where the feature lives

**Decision**: One bundled app, `apps/data_rooms`, namespace `OCA\DataRooms`, `min-version`/`max-version` 36, shipped disabled (FR-042).

**Rationale**: The repository's bundled apps are the place for new features in this codebase (`apps/webhook_listeners`, `apps/admin_audit`, `apps/sharebymail`). One app keeps the room, group, grant, visitor and webhook data model together, and avoids changes to `lib/` for the first slices.

**Alternatives considered**: Extending `files_sharing` (rejected: the share model cannot express groups with per-folder grants and visitor identity, and the sharing app is already large). A new core subsystem in `lib/private` (rejected: the feature is optional and needs an app-level disable switch).

## R-02: Access model for visitors

**Decision**: Visitors enter through a room-owned, high-entropy token (`ISecureRandom`, stored as an HMAC or hash, never as plaintext). The token identifies the room only. Visitor identity comes from a sign-in session created after a valid email code. Room access does not use `IShare` rows.

**Rationale**: The spec needs email-code sign-in, per-group grants, NDA gating, per-visitor attribution and immediate revocation. Core public link shares (`OCP\Share\IManager`, `IShare::TYPE_LINK`) have one password and no per-recipient identity. A link share on the folder would also make the folder reachable through the existing public share routes, which the spec says must stay unchanged and which cannot enforce group separation (FR-010). The room token and the session are checked by the app, and only app controllers serve room content.

**Alternatives considered**: One link share per group (rejected: the spec's "different links for different bidders" pain point is solved better by one room entry plus sign-in, and per-group links would be enumerable through the share API). Using `TYPE_EMAIL` shares (sharebymail) (rejected: those send Nextcloud's password mail, not the spec's code flow, and expose the share to the normal sharing UI).

## R-03: Room folder identity and file access

**Decision**: A room stores the folder's file ID (`fileid`) and the owner UID. Each file request resolves the node by file ID through `IRootFolder` (`getFirstNodeByIdInPath` with the owner's storage path, or `getById` on the mount), then checks it is inside the room root. Renames and moves follow the file ID, so the room survives a rename or move (spec edge case).

**Rationale**: `IRootFolder` is the server's file API (`lib/public/Files/IRootFolder.php` provides `getByIdInPath` and `getFirstNodeByIdInPath`). File ID tracking is what the spec asks for ("tracked by identity, not by path").

**Alternatives considered**: Tracking the path (rejected by the spec). Storing a copy of the folder (rejected by FR-001).

**Open (R-03a)**: Owner disabled or removed (FR-006). If `getFirstNodeByIdInPath` cannot resolve a node whose owner is disabled, the room needs a storage-level read path that does not depend on the owner's session. Slice 2 must test this on a live instance with a disabled owner. The fallback is to resolve through the mount cache (`IUserMountCache`) and the storage directly, and to keep the grant checks unchanged.

## R-04: Access resolution (the grant rule)

**Decision**: A single `AccessResolver` computes the effective access for (room, group, file ID). It walks from the node up to the room root and uses the nearest grant: `View` or `Download`. No grant on any ancestor inside the room means no access. The result is cached per request only, not across requests, so a grant change applies on the next request (spec edge case).

**Rationale**: FR-009 says a grant applies to subfolders unless a subfolder has its own grant, and FR-010 requires server-side refusal. One resolver for tree, search, index, page, download and direct link keeps the rule in one place. Checks run before any file read (AGENTS.md, permission checks before the guarded operation).

**Alternatives considered**: Pre-computing a per-group allow list (rejected for slice 2: it must be kept in step with every move and rename, and the cost of walking at most the depth of the room tree is small). Checking only in the UI (rejected by FR-010).

## R-05: Page rendering and the first-page target

**Decision**: `PageRenderService` renders one page per request and caches the result keyed by (file ID, file ETag, page number, render width). The cache is stored in the app's `IAppData` folder and is cleaned by `CleanupJob`. A new version changes the ETag, so old renderings are never served for the new version (spec edge case).

**Rationale**: `IPreview::getPreview()` (`lib/public/IPreview.php`) returns a preview for a whole file and has no page parameter, so it cannot serve page N. The first page of a PDF can use the existing PDF preview provider (`lib/private/Preview/PDF.php`, extends `Bitmap`). Other pages need a page-aware renderer. The spec requires that rendered pages are reused across visitors of the same version (spec Assumptions).

**Alternatives considered**: Sending the PDF to the browser with PDF.js (rejected: the spec requires server-rendered page images and disabled print and selection, which a browser PDF viewer cannot guarantee). Rendering the whole document on first open (rejected by SC-003).

**Open (R-05a)**: Which page-capable backend is available on a standard instance. Candidates: `ImaginaryPDF` (`lib/private/Preview/ImaginaryPDF.php`, depends on an external Imaginary service) and an Imagick-based render (`IMagickSupport`). Slice 4 must confirm a render path that works on a default install and measure first-page time on a 300-page PDF. If none meets SC-003 on the default install, the operator-level requirement must be stated in the admin section and the spec's SC-003 target must be re-checked.

**Open (R-05b)**: Office documents (FR-025). Rendering relies on the existing document conversion providers (`lib/private/Preview/Office.php`, `MSOffice2007.php`, `OpenDocument.php`). Where no provider is available, Office documents show the file card (spec Assumptions). Slice 4 confirms the behaviour when no provider is configured.

## R-06: Watermarks and downloads

**Decision**:
- Viewer pages: the watermark is drawn on the rendered page image with GD (`ext-gd` is required by `composer.json`), using the template placeholders `{email}`, `{group}`, `{datetime}`, `{room}` (FR-026).
- Watermarked PDF downloads (FR-027): `setasign/fpdi` 2.6.x (MIT, PHP >=7.2 <8.7, verified on Packagist) with its `setasign/fpdf` 1.9.x base (MIT, verified on Packagist) imports every page and draws the same watermark on each page.
- XLSX index export: `phpoffice/phpspreadsheet` 5.x (MIT, PHP ^8.2, verified on Packagist).

**Rationale**: All three are permissively licensed and compatible with AGPL-3.0-or-later. Their PHP constraints are met by the repository's `php ^8.3` requirement (FPDI's `<8.7` upper bound must be re-checked when PHP 8.7 is supported). FPDI keeps the original page content and adds the overlay, so text remains as it was.

**Alternatives considered**: TCPDF (`tecnickcom/tcpdf` 7.x, LGPL-3.0-or-later, PHP >=8.3, verified on Packagist): usable but a larger dependency that also includes drawing functions the feature does not need, and it rebuilds pages rather than importing them. Rasterising every page into a new PDF (rejected: large output, loss of text, slow for 300-page files). Adding a dependency is a repository-level decision: the contributor must confirm it through the normal Composer and license review before slice 5.

**Open (R-06a)**: Office documents with a Download grant (FR-027). Conversion to PDF depends on the server's document conversion capability (R-05b). Without it, the download is the original file, per the spec ("Other file types MUST download unchanged"), and the spec must be updated if Office files must become PDFs.

## R-07: Email codes, throttling and brute force

**Decision**:
- Codes: six digits from `ISecureRandom`, stored as a hash via `IHasher`, with an expiry 10 minutes after creation, a single-use flag and a wrong-attempt counter (FR-014, FR-015).
- Five wrong codes for one address pause sign-in for that address for 15 minutes. The counter and the pause are stored per (room, address).
- Instance brute-force protection: `IThrottler::registerAttempt` and `sleepDelayOrThrowOnMax` (`lib/public/Security/Bruteforce/IThrottler.php`) run on every sign-in request (FR-015).
- Request throttling: `ILimiter::registerAnonRequest` (`lib/public/Security/RateLimiting/ILimiter.php`) on the code-request endpoint, keyed by IP and by address.
- Responses: the request endpoint returns the same "Check your inbox" response for invited and uninvited addresses, and the timing of both branches is kept close (FR-016).

**Rationale**: These interfaces are public and already used by the server's own authentication paths, so behaviour matches the rest of the instance.

**Alternatives considered**: A per-app brute-force counter (rejected: duplicates `IThrottler`).

## R-08: Email delivery

**Decision**: `MailService` builds the code mail with `IMailer` (`lib/public/Mail/IMailer.php`). The sender name comes from the instance setting in FR-043 and the sender address from the default system address. Plain-text mail only, with the code, the room name and the expiry time.

**Rationale**: The spec ties sign-in to working instance email delivery (spec Assumptions). Using `IMailer` keeps SMTP, DKIM and logging with the rest of the server.

**Alternatives considered**: Sending through the `sharebymail` provider (rejected: it creates share-by-mail semantics that do not match the code flow).

## R-09: NDA versioning and acceptance

**Decision**: A room stores the current NDA text and an integer version. Each change of text increments the version. An acceptance row stores the visitor, the version and the time (FR-017). Access checks treat a visitor as not accepted when the latest acceptance has a lower version than the room's current version.

**Rationale**: FR-017 requires a stored record of when and which version was accepted, and a new acceptance for each new version.

**Alternatives considered**: A content hash as the version (rejected: a version number is simpler to show and to audit).

## R-10: Deal-team roles, permissions and lead checks

**Decision**: `RoomPermissions` derives the caller's role in a room (owner, admin, editor, viewer, lead of group X, member of group X, visitor, none) from the room's participant rows. Each controller method calls one `RoomPermissions` check before the operation. Lead operations are checked against the target's group, and a lead of group A is refused for group B (FR-020). The last-lead rule (FR-023) is checked inside the demote transaction.

**Rationale**: AGENTS.md requires permission checks before the operation, never only in the UI. The role model comes directly from the spec's Key Entities.

**Alternatives considered**: Checking roles in Vue only (rejected).

## R-11: Activity events and CSV export

**Decision**: `ActivityService` writes one row per event (sign-in, NDA acceptance, document or page view with time spent, download, close) to `data_rooms_events`. The time spent is computed from view start and end timestamps stored per visitor session and document. The deal-team activity list is paged. CSV is streamed with one row per event, with room, group, visitor email, index number, event type and time (FR-033, SC-007). Visitors have no route to activity (FR-034).

**Rationale**: The repository has no activity app in `apps/` (checked: only `admin_audit`, `files_*`, `sharing` and the others). Recording directly in the app keeps the attribution rule of FR-035 in one place.

**Alternatives considered**: Using the core `activity` app (not present in this checkout). Writing to the Nextcloud activity stream (rejected: the stream is per user and visible to users who must not see visitors).

## R-12: Audit trail

**Decision**: `AuditService` emits `OCP\Log\Audit\CriticalActionPerformedEvent` (`lib/public/Log/Audit/CriticalActionPerformedEvent.php`) for each action listed in FR-036, with the old and new values for settings changes. The `admin_audit` app already consumes this event (`apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php`).

**Rationale**: The existing audit channel is the one administrators read. No new audit log is created.

**Alternatives considered**: A separate audit table (rejected: duplicates `admin_audit`, and the spec asks for the audit log, not a new one).

## R-13: Webhook delivery, signing and egress

**Decision**:
- Payload and events: as in `contracts/webhook.md`.
- Signing: HMAC-SHA256 over the timestamp and the raw body with the room secret, sent in headers. The secret is encrypted at rest with `ICrypto` and is never returned after saving (spec Security and privacy).
- Delivery: `WebhookDeliveryJob` (queued job, `IJobList`) performs the POST. Retries at about 5, 10 and 15 minutes after the first failure give three retries inside 30 minutes (FR-039). The final failure is stored and shown to room admins.
- Test event: sent synchronously with a 10-second timeout, so the response is visible within 15 seconds (SC-008).
- Redirects: not followed (spec Security and privacy). The `allow_redirects` option is set to `false` on the client.
- URL: only `http` and `https` (FR-041), validated on save.
- Egress policy (spec: private network allowed, but the instance's own services and metadata addresses blocked): block loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`, which includes cloud metadata addresses), the unspecified address (`0.0.0.0/8`, `::`), and the instance's own host names (the host of `overwrite.cli.url` and the trusted domains). Allow the RFC 1918 and unique-local ranges the PRD needs. The host is resolved once, the check runs on the resolved address, and the request connects to that address. This reduces DNS-rebinding risk.

**Rationale**: The core `IClient` has an internal option for local addresses (`lib/private/Http/Client/Client.php`, `nextcloud.allow_local_address`), but it is not public API and its default blocks all private destinations. The app needs a narrower policy than the default. `IRemoteHostValidator` (`lib/public/Security/IRemoteHostValidator.php`) exists but is a single boolean host check, not an address-range policy.

**Open (R-13a)**: Whether the egress policy belongs in the app or in a core helper. Slice 8 starts with a short design note in the ticket. The security review is a GA requirement (spec Assumptions) and must confirm the blocked list above. AI-generated security findings must be verified by the contributor and reported through HackerOne, not as public issues (AGENTS.md).

**Alternatives considered**: Using the core default client policy (rejected: blocks the private targets the PRD requires). Signing with `ISignatureManager` (rejected: it is for federation key pairs, not per-room shared secrets).

## R-14: Numbered index and item ordering

**Decision**: `data_rooms_items` holds one row per room folder or document, with a parent item, a position, and the file ID. New files get a position at the end of their parent, sorted by name. Editors reorder by changing positions in one transaction. Index numbers are derived from positions along the path (4.2.7). Each group's index is generated from the same rows, filtered by `AccessResolver` (FR-032). The stored rows are the regeneration source, so reads do not wait for a rebuild, and the index is rebuilt by a job after each change (FR-031, spec edge case about 5,000 documents).

**Rationale**: Persisted positions are needed so that reorders survive and so numbers stay stable. The per-group filter is required by the spec's Assumptions on index visibility.

**Alternatives considered**: Ordering by name only (rejected: the spec requires editor reordering). Computing numbers on each request (rejected: slower for large rooms and not stable).

## R-15: Listeners for file and user changes

**Decision**: `NodeEventListener` handles node created, renamed, moved, deleted and version-replaced events for files under a room root, to update `data_rooms_items` and invalidate page cache entries. `UserEventListener` handles user disabled and deleted, and group deleted, to end sessions and remove access (FR-006, spec edge cases).

**Rationale**: The core emits these events through the framework's event dispatcher (`lib/public/Files/Events/Node`). Listeners keep state consistent without polling.

**Open (R-15a)**: The exact event classes for version replacement and room-folder move must be checked in the core during slice 1. If a version-replacement event is missing, the page cache is keyed by ETag (R-05), so stale renderings are still never served.

## R-16: Room lifecycle timing

**Decision**: A `TimedJob` (`ExpireRoomJob`) runs every few minutes and opens or closes rooms whose opening or bid deadline has passed. Closing ends all visitor sessions for the room in the same transaction (FR-007). The deadline is stored in the owner's time zone and shown to visitors with the time zone label (spec Assumptions).

**Rationale**: `TimedJob` is the server's scheduling mechanism for periodic tasks (see `apps/webhook_listeners/lib/BackgroundJobs`). Five-minute granularity is within the spec's requirement "closes on time" for the beta.

**Alternatives considered**: A cron job per room (rejected: many jobs for many rooms).

## R-17: Front end and the contexts that must be wired

**Decision**: Vue 3 with `@nextcloud/vue` 9 and `@nextcloud/vite-config`, as other bundled apps do. Three contexts are wired (AGENTS.md):
1. The Files app: a "Turn into data room" action on folders the user can open (FR-001).
2. The standalone visitor pages: sign-in, NDA, room home, viewer and file card, served through `#[PublicPage]` controllers and a minimal template shell.
3. The admin settings section under Administration (FR-043), and the "Data rooms" delegated admin section.

The room is not a Smart Picker or reference-widget provider in this feature, so no reference wiring is planned. Any event the components emit must be handled by each consumer (AGENTS.md). Slice 1 lists the emitted events in its PR description so reviewers can check the consumers.

**Rationale**: These are the only places where the feature is used in the spec (User Stories 1, 3, 9).

**Alternatives considered**: Adding a reference provider for room links (rejected: no requirement in the spec).

## R-18: Testing and validation

**Decision**:
- Unit tests for `AccessResolver` (nearest grant, subfolder override, no grant, group isolation), `VisitorAuthService` (expiry, single use, five-attempt pause), `ItemIndexService` (numbering after reorder), `WebhookService` (signature, egress refusal, redirect refusal, secret never returned) and `RoomPermissions` (lead scope, last-lead rule). Each test fails when its logic breaks (AGENTS.md).
- Integration tests for controllers against the test database, covering refused access, identical sign-in responses for invited and uninvited addresses, and CSV content.
- Live validation (quickstart.md) for each slice on a Nextcloud 36 instance, with sqlite and pgsql test runs through `NOCOVERAGE=0 ./autotest.sh <db> apps/data_rooms`.

**Rationale**: The repository's test rules (AGENTS.md) require tests for every changed logic path and a live instance check for runtime behaviour.

## Resolved clarifications

Every item in the plan's Technical Context is resolved here or is a named open item with an owner slice:

| Item | Resolution |
|---|---|
| Language and version | PHP ^8.3 and Vue 3.5 (repository `composer.json` and `package.json`) |
| Primary dependencies | Core APIs in `lib/public`; new FPDI, FPDF and PhpSpreadsheet (verified on Packagist); `@nextcloud/vue` already present |
| Storage | Database via QBMapper and migrations; app appdata for page cache |
| Testing | PHPUnit via `autotest.sh`, Vitest, Psalm, live instance |
| Target platform | Nextcloud 36 |
| Project type | Bundled app |
| Performance goals | Page cache and per-version keys (R-05); open item R-05a |
| Constraints | Server-side checks (R-04, R-10); egress policy (R-13) |
| Scale | Defaults from FR-008 and FR-022; index design for 5,000 documents (R-14) |

**Open items carried into implementation**: R-03a (disabled owner access), R-05a (page-capable renderer), R-05b (Office conversion), R-06a (Office downloads), R-13a (egress policy location), R-15a (event coverage). None blocks Phase 1 design. Each has a named slice where it is resolved.
