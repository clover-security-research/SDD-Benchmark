<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms design decisions

## Folder authority and identity

**Decision.** Follow apps/files_reminders/lib/Listener/LoadAdditionalScriptsListener.php and register a Files action. Resolve an account-visible node through IRootFolder, check current read and instance sharing policy, then resolve the underlying storage and node across share mounts. Bind the room to that identity. Maintain a server-side source binding validated against the backing owner or team mount independently of the creator's session. Rebind on handover or storage migration only after proving continuity. Fail closed on loss of source authority.

**Rationale.** Paths vary per mount and a creator can leave. Ownership transfer cannot preserve files physically deleted by Files. Validate shared and team mount resolution on live fixtures before rollout.

**Alternatives considered.** Copying documents breaks revision tracking. Ordinary public shares and account impersonation cannot express group filtering and consent.

## Tree consistency

**Decision.** Serialize creation and ancestry-changing moves with a shared topology lock across app and Files operations. Inspect both the moved subtree and destination ancestry before mutation. Use lib/public/Files/Events/Node notifications for invalidation. Verify veto propagation on Files and DAV moves and use a synchronous cancellable guard at the common Files move boundary if notifications cannot veto or hold the lock through completion.

**Rationale.** A unique root constraint alone cannot exclude concurrent parent and child rooms. Revalidate containment on reads even after missed events.

**Alternatives considered.** A periodic scan permits stale access and cannot reject a move.

## Visitor boundary and delivery

**Decision.** Use AppFramework controllers, Nextcloud throttling, mail templates and a separate room-scoped browser session. Queue code requests uniformly and check invitations at dispatch. Use transactional conditional writes for codes, staffing and lifecycle. Combine background transitions with request-time checks.

**Rationale.** A paused address must stay paused across resends and the deadline must hold between cron runs.

**Alternatives considered.** Nextcloud guest accounts introduce unrelated Files access. Stateless twelve-hour credentials complicate immediate revocation.

## Rendering and exports

**Decision.** Follow the conversion patterns in lib/private/Preview/Office.php and PDF.php via an app adapter to instance-provided isolated LibreOffice and Imagick with PDF support. Require a capability check for multipage input/output, fonts and PDF policy. Run bounded workers with private temporary profiles, networking and macros disabled, cleanup and resource limits. Rasterise individual pages, composite text server-side and assemble protected PDFs solely from stamped rasters. Render index rows to paginated PDF and write XLSX with inline strings via XMLWriter and ZipArchive.

**Rationale.** Thumbnail providers do not promise every page. Warm first pages on publication and revision, coalesce cold requests by revision and prioritise page one. Measure cold conversion separately and include first opens in acceptance.

**Alternatives considered.** Browser overlays expose originals. Rendering the entire document before page one risks missing the latency target. No new package dependency is assumed.

## Reporting and networking

**Decision.** Use a local event ledger and transactional outbox following apps/webhook_listeners/lib/BackgroundJobs patterns. Use OCP HTTP client with independent instance destination policy. Schedule retries at 5, 15 and 25 minutes from occurrence with minute-resolution dispatch.

**Rationale.** lib/private/Http/Client/Client.php can allow local destinations globally. Room configuration alone must never authorise internal traffic. The final attempt leaves dispatch margin.

**Alternatives considered.** Synchronous delivery ties reader availability to the CRM. Ordinary low-frequency cron alone cannot guarantee the trial window.
