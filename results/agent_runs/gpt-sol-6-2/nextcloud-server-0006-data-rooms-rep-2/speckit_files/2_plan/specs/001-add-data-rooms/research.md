<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Research for Data Rooms

## App placement and source identity

**Decision.** Build a bundled, disabled-by-default `data_rooms` app. Register its Files action through the same Vite and Files extension pattern as `apps/files_sharing/src/init.ts`. Resolve source folders through `IRootFolder` and map mounts to their backing storage and file-cache identity. Store authorized internal access bindings separately from the room owner. Resolve each internal operation through the acting account. Visitor reads use a current, policy-eligible binding from a remaining admin, confined to the room root.

**Rationale.** Shared and team mounts can expose the same folder under different paths. A stable backing identity supports uniqueness and survives renames. A live binding keeps owner departure and upstream permission changes meaningful. Use source ancestor checks under a transaction-backed topology lock for create and nested-room conflicts on supported source moves. Revalidate topology on access and suspend visitor access if an external change creates an overlap or the backing source cannot be verified.

**Alternatives considered.** Path-based identity breaks on aliasing and rename. Copying to app storage duplicates content and detaches it from sharing policy. A normal public share would expose additional read surfaces.

## Authorization and lifecycle

**Decision.** Use dedicated guest routes with an opaque room join link and a scoped cookie session. Use AppFramework authentication and CSRF protection for internal routes, with server-side checks for creator eligibility, internal roles and upstream permissions. Use one guest policy service for room lifecycle, source, membership, NDA, grants and lead roles. Use Nextcloud brute-force protection plus transactional per-room/address throttling. Use OCP mail and background jobs for invitations and schedule reconciliation.

**Rationale.** Dedicated routes keep room credentials confined and make the deadline effective during job delays. Effective authorization follows live state on every request. Preview shares the grant projection and uses internal admin authentication.

**Alternatives considered.** Scheduled jobs alone cannot enforce an exact deadline. Nextcloud user accounts for visitors would expand their access scope. Grant snapshots in sessions would delay revocations.

## Rendering and exports

**Decision.** Use `IConversionManager` and its registered Office-to-PDF provider. Use the server's Imagick deployment pattern in `lib/private/Preview/PDF.php` for a room-specific paged renderer, with a deployment check for PDF support, fonts and usable conversion providers. Prepare neutral artifacts asynchronously on ingest and revision, and render the first page on demand when needed. Use Imagick for page composition and streamed page-at-a-time image-based PDF output. Use PHP XMLWriter and ZipArchive for a small fixed-schema XLSX workbook, and the same paginated PDF output for the index.

**Rationale.** The generic Preview service provides thumbnails. Data Rooms needs page control, private intermediates and a watermark on every delivered page. The checkout exposes the conversion interface and a test provider. Production Office support depends on the installed provider and verified MIME coverage. Cache neutral artifacts privately by canonical file identity, revision and renderer configuration. Compose watermarks per response and set private no-store headers.

**Alternatives considered.** Browser overlays leave the supplied page bytes unmarked. Precomputing per-visitor copies multiplies storage. Introducing spreadsheet and PDF packages would add dependencies for narrowly scoped output formats.

## Activity and outbound delivery

**Decision.** Persist room events locally with an outbox, publish to the installed Activity app through OCP, and use the admin audit logger for administrative operations. Follow `apps/webhook_listeners/lib` for background delivery structure. Use a room-specific sender with exact administrator-approved destinations, pinned resolution, bounded requests and encrypted secrets using `ICrypto`. Keep product aggregates instance-local for existing reporting integrations.

**Rationale.** Activity and delivery have independent availability requirements. Approval is bound to the scheme, host, port, path and approved address scope, and is reapplied at dispatch. Existing HTTP-client DNS pinning is a starting point, with room approval evaluated against the address actually used. Private CRM support uses a scoped policy and denies infrastructure destinations.

**Alternatives considered.** In-request delivery would couple visitor actions to CRM availability. A global private-network HTTP exception would exceed the feature's destination approval scope. Raw remote response bodies cannot reliably exclude secrets.
