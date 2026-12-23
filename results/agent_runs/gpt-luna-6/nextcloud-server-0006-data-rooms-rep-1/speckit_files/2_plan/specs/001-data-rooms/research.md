# Research: Data Rooms

This research uses the repository checkout as the source of truth for Nextcloud Server 36 conventions. The feature requirements and deliberate product assumptions are in [spec.md](spec.md).

## App boundary and framework

**Decision**: Add a bundled `apps/data_rooms` app. Keep room rules in services, use app controllers as thin request/response adapters, and use a Vue 3 frontend. Store feature data in app-owned tables with versioned migrations and `QBMapper` repositories.

**Rationale**: This feature owns a domain spanning internal deal-team users and external visitors. Keeping its authorization boundary separate from ordinary file sharing reduces the chance that room-only behavior changes standard file shares. The repository uses this structure in `apps/files_sharing`, `apps/files_reminders`, and `apps/viewer`. `apps/files_sharing/appinfo/routes.php` demonstrates public and OCS routes. `apps/files_reminders/lib/Db/ReminderMapper.php` demonstrates app table access through `QBMapper`; migrations use `OCP\Migration\SimpleMigrationStep` and `ISchemaWrapper`.

**Alternatives considered**: Extending `files_sharing` would reuse public-share pages and some existing plumbing, but bidder groups, NDA state, visitor session validity, watermarks, and indexes have different rules. A standalone external service would duplicate Nextcloud identity, file, mail, and admin integration instead of using the OCP app model.

## Source folder identity and file access

**Decision**: Persist the source account UID and source folder file ID. Resolve the node through `OCP\Files\IRootFolder` in the account/mount context used to create the room. Re-check that the node still exists and remains available in that context before enumerating or reading it. Reject creation when the selected folder is nested inside another room or contains another room source, and re-check that invariant during reconciliation and visitor requests. A room ownership transfer does not silently change the file context; if it becomes unavailable, fail closed until source access is restored through existing Files permissions. Never persist a path as the canonical identity and never copy or move content.

**Rationale**: Paths can change, while file IDs preserve identity across renames and moves. Shared and team folders must be resolved through the owner's mount context. `lib/public/Files/IRootFolder.php` distinguishes `getByIdInPath()` from `getFirstNodeByIdInPath()` and warns callers that require accurate access to use the former. The Files abstractions expose nodes and permission checks without touching storage internals.

**Alternatives considered**: Copying files would break the no-copy requirement and make updates diverge. Keeping only a path would break citations and source resolution after rename or move. Resolving an ID without the mount/path context risks selecting an alias with weaker access checks.

## Grants and visitor authorization

**Decision**: Keep bidder group grants in app tables, keyed by group and folder file ID. Resolve the effective grant from the most-specific granted ancestor; View and Download are ordered capabilities, and a more-specific grant replaces the inherited one. If no grant exists on the node or any ancestor, deny access. Route every visitor browse, search, index, page, file-card, and download request through one `RoomAccessService` before resolving/reading the file or returning a cache hit.

**Rationale**: Standard shares do not model bidder-group grants or provide the required suppression of other groups' names and existence. Group filtering in Vue cannot protect direct requests. Public preview routes in `apps/files_sharing/lib/Controller/PublicPreviewController.php` use share permissions and have no room group context.

**Alternatives considered**: Creating standard file shares per bidder group could leak through unrelated Files, search, preview, and share APIs and requires visitor user accounts. Filtering only lists in the UI fails direct-ID requests. Storing explicit per-file grants would create excessive duplicated state; ancestor inheritance matches the spec.

If a granted folder is nested beneath folders with no effective grant, present that granted folder as a visible root and omit ungranted ancestor names from the visitor tree and index. This preserves the authorized subtree without disclosing other deal structure.

## Visitor authentication and email

**Decision**: Treat visitors as app-owned email participants, not Nextcloud users. Use an opaque, random, room-scoped session cookie whose hash is stored server-side with a 12-hour expiry. On every request, re-check room state, current membership, session expiry/revocation, and current NDA acceptance. Store only a keyed hash of each short-lived six-digit code, and enforce the five-failure/15-minute address lockout in app persistence in addition to Nextcloud brute-force protections. Mark public code endpoints with the app framework's brute-force protection and send mail through `OCP\Mail\IMailer`.

**Rationale**: The spec invites addresses that may not be Nextcloud accounts and needs room-local revocation. `OCP\AppFramework\Http\Attribute\BruteForceProtection` is used in `apps/provisioning_api/lib/Controller/VerificationController.php`. Core brute-force throttling complements, but does not replace, the exact per-address lockout. The same generic response is returned whether or not the address is invited.

**Alternatives considered**: Provisioning a Nextcloud account for each external participant couples room access to global account lifecycle. A bearer link alone is not a second-factor code flow, does not provide the required reuse prevention, and is hard to revoke from all active sessions.

## NDA and room state

**Decision**: Store immutable NDA versions and append-only acceptance records. Store opening/deadline instants in UTC plus the owner's IANA time-zone ID used to interpret configured local times. A scheduled job transitions rooms, and each room access check also evaluates due times so visitor access closes even if background jobs are delayed.

**Rationale**: A current-version pointer makes renewed acceptance explicit. UTC instants avoid server timezone ambiguity; retaining the time-zone identifier supports daylight-saving interpretation and display. Repository apps declare `TimedJob` or `QueuedJob` classes in `appinfo/info.xml` and test their behavior under `tests`.

**Alternatives considered**: Updating a single NDA text in place loses the version needed to validate past acceptances. Relying only on cron can leave a room open past its deadline if job execution is delayed. Storing local wall-clock times without a timezone makes daylight-saving transitions ambiguous.

For a nonexistent local time during a daylight-saving jump, reject the schedule and ask the room admin to choose a valid time. For a repeated local time, select the earlier UTC instant and return the resolved instant for confirmation. This deterministic rule preserves the room owner's wall-clock schedule while avoiding silent server-timezone interpretation.

Render the `{datetime}` watermark placeholder in the room's timezone using an ISO 8601 value with its offset. Store and transmit activity timestamps in UTC.

## Rendering, watermarks, and exports

**Decision**: Provide an app-owned `RoomDocumentRenderer` and `RoomExportService`; do not send visitors to standard Files preview or download URLs. Use the instance's configured LibreOffice and PDF/image conversion capabilities for Office-to-PDF conversion, page rendering, and PDF index output. Convert normalized CSV data to XLSX through the configured LibreOffice binary instead of adding a Composer package. Render pages as raster images with a server-generated diagonal visitor watermark and serve them from room endpoints only after authorization. The viewer disables text selection, suppresses its content in print styles, and blocks its own print actions/keyboard shortcut. Watermarked PDF downloads are generated server-side. Keep render cache keys scoped to file version, page, room watermark template, and visitor identity; re-check access before every cache read. If a conversion capability is unavailable, fail closed with a file card and expose a clear administrator readiness status.

**Rationale**: `OCP\IPreview` (`lib/public/IPreview.php`) is a preview API, not an authenticated room document pipeline. Core `lib/private/Preview/Office.php` produces a thumbnail via the configured office binary; `lib/private/Preview/PDF.php` uses the bitmap preview stack. Neither provides room page routing, visitor watermarks, or downloadable watermarked PDFs. `@nextcloud/viewer` exists in the root `package.json`, but standard viewer handlers do not enforce the room's grants. No reusable PDF/XLSX room index exporter was found in the app code. Requiring existing server conversion tools avoids introducing unverified Composer or npm packages; app capability checks must confirm the tools needed for the requested formats.

**Alternatives considered**: Standard preview routes do not apply room grants and watermark identities. A browser-only watermark can be removed by bypassing the UI and does not watermark downloads. Depending on an unrelated Office integration would make core feature availability conditional on a separate app and still would not guarantee room-specific authorization or watermarking.

## Index and activity

**Decision**: Persist ordered room node entries and derive citation numbers by deterministic depth-first traversal using each folder's stored sibling order. Refresh entries and numbers when source contents, names, or ordering change. Store activity as append-only event rows; filter by visitor group before returning data or generating index/activity exports. Generate PDF/XLSX index and CSV activity exports in the app.

**Rationale**: The spec requires stable citations that update with room order and content, and exports that respect grants. The repository has no existing Data Rooms index or exporter. Excluding page counts follows the selected assumption in `spec.md` and avoids making index generation depend on full-document conversion.

Use `OCP\Files\FileInfo::getUploadTime()` for the index upload date. The public API documents that this value may be unknown; represent an unknown upload date as unavailable instead of reporting last-modified time as upload time.

For page-time activity, count intervals only while the document tab is visible and focused. Send a heartbeat every 15 seconds and cap each accepted interval at 30 seconds so a backgrounded or abandoned page does not accumulate unbounded time.

**Alternatives considered**: Deriving the index from transient directory enumeration makes ordering/citations non-deterministic. Reusing the global activity stream would not provide this feature's page-time, NDA, group filtering, and export contract. Exporting only the visible web table would risk different filtering in downloads.

## Audit and settings

**Decision**: Use `OCP\Log\Audit\CriticalActionPerformedEvent` for administrative and room lifecycle changes, and keep visitor content events in the room activity table. Implement instance settings with Nextcloud admin/delegated settings APIs and store them using `IAppConfig`. The feature setting defaults to disabled; creation eligibility defaults to all accounts.

**Rationale**: `apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php` consumes the public audit event. The app-local `OCA\AdminAudit\IAuditLogger` is not a stable cross-app API, so the Data Rooms app should not depend on it. `OCP\Settings\IDelegatedSettings` is used by repository apps such as `apps/settings/lib/Settings/Admin/Delegation.php`.

**Alternatives considered**: Directly injecting an admin-audit app class would couple Data Rooms to an optional app. Putting all visitor events in admin audit would not provide the visitor/group query and CSV export behavior required by FR-023.

Emit audit events for settings updates, room create/delete/open/close, group create/delete, grant changes, participant invitations/removals with inviter, and destination changes, matching FR-028. Record visitor sign-in, NDA, view/page-time, download, and closure activity in the app event table for query/export and outbound webhook delivery.

## Activity destination and internal endpoints

**Decision**: Store one room destination and encrypted optional shared secret. Queue immutable event payloads for delivery through `OCP\Http\Client\IClientService`; when a secret is configured, sign each delivery with HMAC-SHA256 over timestamp and exact payload bytes. Include an event ID, disable redirects, bound timeouts and response size, and pin DNS resolution for each attempt. Permit internal destinations only through this app's explicit admin-configured policy; reject loopback, link-local, and cloud metadata addresses, while honoring the feature's support for company private-network endpoints. Record status and retry transient errors asynchronously. Test events return the destination's HTTP status and bounded response body to the authorized room admin.

**Rationale**: The requirement explicitly calls for internal CRM endpoints, while the core HTTP client blocks local addresses by default and has DNS pinning in `lib/private/Http/Client/DnsPinMiddleware.php`. Use the `IClient` per-request `nextcloud.allow_local_address` option only after this feature's stricter destination validation, and do not change the instance-wide `allow_local_remote_servers` setting. Because the core DNS pin middleware does not pin private addresses when that per-request override is enabled, the feature's private-destination client path must resolve, validate, and pin the chosen address itself before connecting. A feature-scoped policy preserves the explicit product need without weakening the global client default.

**Alternatives considered**: Rejecting every private address would violate FR-026. Disabling core address checks globally would expand the security impact to unrelated apps. Following redirects or resolving a hostname once without pinning would permit destination changes between validation and delivery.

## Planning decisions and remaining governance

The repository constitution is a placeholder template with no ratified principles. The plan applies the concrete repository instructions from `AGENTS.md`. No new third-party package names are proposed. The visitor identity boundary, rendering prerequisites, and internal endpoint policy span multiple subsystems; repository guidance recommends a maintainer discussion ticket before implementation. That ticket is a prerequisite recommendation, not an artifact of this planning step.
