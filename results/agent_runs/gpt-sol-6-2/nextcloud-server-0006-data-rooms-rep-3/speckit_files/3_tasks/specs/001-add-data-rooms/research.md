<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms research

## Application and source authority

**Decision** — Add a bundled, disabled-by-default `data_rooms` app with a small Files action integration modeled on `apps/files/src/actions/`. Resolve a folder through the acting account's Node API and persist a canonical backing storage and file identity. Validate external publication through the underlying sharing policy and a currently authorized source principal. Keep source authorization independent of room ownership and require a validated replacement publication principal when needed.

**Rationale** — Existing Files and sharing APIs already establish access through mounts. A display path changes across mounts and moves. App-local routes and metadata keep room invitations independent of regular shares. Search canonical ancestors and descendants under a database serialization guard for room creation, and detect source topology changes before serving.

**Alternatives considered** — Public shares with extra flags would tie room state to ordinary share behavior. Cloning a folder would lose live file updates. A path key would miss aliases. Use real cache entries via the storage cache and resolve enclosing mount boundaries. Apply the current share policy through the public sharing manager and source node capability, including link restrictions. Fail closed where a mandatory source restriction has no room equivalent.

## Authentication and visibility

**Decision** — Use the Nextcloud mailer, `OCP\Security\Bruteforce\IThrottler`, and a dedicated opaque room session cookie. Scope codes to the room and participant, and enforce attempt limits per normalized room address across resends. Use one server-side visibility evaluator for visitor browse, search, metadata, exports, rendering and group preview. Show directly granted branches under a virtual root when their ancestors are hidden.

**Rationale** — A room session is narrower than a Nextcloud account. A single evaluator keeps the nearest grant, NDA state and room lifecycle consistent across endpoints. For direct identifiers, hidden and absent resources produce the same response.

**Alternatives considered** — Guest Nextcloud accounts and standard public share tokens would introduce unrelated capabilities. Reusing client filtering would expose source metadata before filtering.

## Rendering and export

**Decision** — Use a dedicated server-side rendering adapter with an isolated LibreOffice headless conversion worker for Office and Imagick with a PDF delegate for indexed page rasterization and watermark compositing. Read the source through Nextcloud storage. Assemble watermarked downloads from stamped page rasters using the isolated PDF writer with page, output and worker limits. Use LibreOffice to export a generated, escaped Unicode index document to PDF and generate a minimal XLSX with PHP ZipArchive and XMLWriter, using explicit text cells for user-controlled fields.

**Rationale** — `lib/private/Preview/Office.php` and `lib/private/Preview/PDF.php` establish conversion patterns, but the existing thumbnail endpoint lacks arbitrary pages, room authorization and per-visitor marking. Private conversion intermediates can be keyed by source identity, version and renderer version. Personalized outputs stay request-scoped and use current watermark data. Warm likely first-page intermediates when rooms open and files change. Prioritize a single page on cold reads and benchmark cold and warm opens against SC-003.

**Alternatives considered** — A browser renderer would need the original document. Reusing thumbnails would require a new page and identity contract anyway. Pre-rendering every visitor and page would multiply storage and delay opening.

## Transactions, audit and CRM

**Decision** — Use AppFramework mappers and schema migrations, serialized mutations per room or bidder group, event snapshots, a durable transactional delivery outbox and a Nextcloud background worker. Use `IDelegatedSettings` patterns under `apps/settings` and `apps/webhook_listeners`, the instance audit integration through `OCP\Log\Audit\CriticalActionPerformedEvent`, and an authorization-aware Nextcloud Activity provider where the Activity app is present. Give each delivery an immutable event ID for receiver deduplication.

**Rationale** — Indexed relational data supports role changes, limits and activity filters. Capturing document numbers at event time preserves attribution. Independently approved CRM destinations limit outbound delivery. Default to zero redirect following for the first release. Keep the global local-address behavior of the HTTP client intact and scope approved private-network delivery to the room transport.

**Alternatives considered** — Synchronous live delivery couples visitor latency to CRM health. A global local-address switch would broaden egress for unrelated features. Copying room event details into a permanent Activity feed would complicate revocation and deletion.

## Defaults adopted during planning

- Scheduled opening and deadline are UTC instants with the original room time zone for display. A manual close clears the active schedule. Reopening increments the access generation and requires fresh authentication.
- Allow a maximum of four webhook attempts including the initial send, with retry targets at 1, 5 and 15 minutes after the initial attempt and a hard 30-minute cutoff. Retry timeouts, HTTP 408, 429 and 5xx. Use a delivery-specific periodic job plus durable due timestamps.
- Treat the global off switch as an access gate for room routes and deliveries. Keep CRM destination approval under instance administrators. Delegates manage the feature settings listed in FR-028.
- Treat upload date as the source creation timestamp when available, otherwise the timestamp the file was first observed in the room index.
- Use the repository OpenMetrics conventions and keep operational metrics aggregate and free of visitor identifiers. Count active visitors per room from unique successful sign-ins and measure first-page latency from the browser's document-open action through display.
