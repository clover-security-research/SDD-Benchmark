# Research: Data Rooms

## Decisions

### Implementation validation checkpoint (T001)

- **Decision**: Resolve a room source at request time from the stored file ID through the owning account's current Files tree, then verify that the current caller/source context can still resolve the same node. Keep the captured source owner and mount ID as context only; never fall back to a stale path or file-cache row. A lost or inaccessible node makes the room unavailable to visitors. For shared and Team folders, preserve the owner and mount identity returned by the resolved node/mount at creation; if the runtime cannot establish that identity reliably, reject room creation rather than silently binding the room to the creator's path.
- **Validation**: Repository interfaces expose node IDs and owners, but this workspace has no configured live Nextcloud 36 instance, shared-folder fixture, or Team-folder fixture. Therefore owned/shared/Team behavior and moved-folder persistence could not be exercised here. No maintainer alignment was available in this environment; this implementation uses the fail-closed policy above.
- **Watermark capability**: Use only the existing Nextcloud preview and Office-to-PDF conversion interfaces plus server-provided Imagick/PDF tooling. Treat unavailable conversion, rasterization, or watermark composition as a hard denial. Do not return original PDF/Office bytes as a fallback. The app's runtime readiness result must expose missing capabilities to administrators. Full-PDF rendering and the 300-page first-page latency target also require live deployment measurement and remain unverified in this workspace.

### Feature boundary and framework

- **Decision**: Implement a single bundled Nextcloud app at `apps/data_rooms`, using PHP 8.3 and Nextcloud 36 OCP APIs for backend logic, routes, persistence, background jobs, audit, mail, and filesystem access. Use Vue 3 and TypeScript for the app interface.
- **Rationale**: This repository is Nextcloud Server 36, requires PHP `^8.3`, and bundled apps such as `files_sharing` keep app metadata, routes, PHP services/controllers, migrations, front-end sources, and tests in one app directory. The repository's package versions include Vue 3.5 and Vitest.
- **Alternatives considered**: Changes spread across core and several apps; a standalone service. Neither matches the feature's cohesive app-owned data and the existing bundled-app structure.

### API and authorization boundary

- **Decision**: Use app OCS v1 endpoints for authenticated deal-team and administration actions, plus app public routes for visitor sign-in, NDA acceptance, room pages, viewer output, and permitted downloads. Route every visitor content request through a shared server-side access service that checks invite/session status, NDA version, room schedule/state, current source availability, and the most-specific applicable group grant.
- **Rationale**: `apps/files_sharing/appinfo/routes.php` demonstrates separate browser and OCS routes; the OCP Files interfaces provide node access and the OCP AppFramework provides controller protections. The spec requires email visitors without Nextcloud accounts, so ordinary user-session authorization alone cannot represent their group identity.
- **Alternatives considered**: Exposing normal file URLs or public-share tokens; relying on UI filtering. Both bypass the room-specific authorization boundary and risk exposing ungranted data.

### Source folder identity and ownership

- **Decision**: Persist the canonical source file ID and stable source mount/owner context available at room creation, not the creator's path or a copied directory. Re-resolve the source through Nextcloud Files APIs for each operation. Keep it unavailable if the source no longer resolves; deny all visitors in that case. Confirm the durable resolution strategy for shared and Team folders with an implementation spike before coding.
- **Rationale**: Nextcloud exposes `IRootFolder`, user folders, node IDs, owners, and mount information, while the spec requires keeping files in place and says availability belongs to the source owner rather than the creator's continued team membership. A stale ID must never grant access to stale file-cache content.
- **Alternatives considered**: Persisting only a creator-relative path or copying files into app storage. Paths can change and remain creator-dependent; copies violate the source-preservation requirement and duplicate storage.

### Persistence and schema evolution

- **Decision**: Store room-specific entities and event records in app-owned tables through `OCP\IDBConnection`, the query builder, and `SimpleMigrationStep` migrations. Use separate version rows for NDA text and separate immutable records for visitor activity. Keep webhook retry state durable in the database.
- **Rationale**: The repository uses OCP database abstractions and versioned migrations across supported database engines. App-owned normalized tables support the feature's joins, retention, and transactional membership/limit changes.
- **Alternatives considered**: Files in appdata or serialized configuration. They are unsuitable for concurrent updates, relational authorization checks, durable queues, and portable queries.

### Room and visitor authorization

- **Decision**: Centralize permission resolution. A group sees a node only when a grant applies; the deepest matching ancestor grant wins. A specifically granted descendant may be reached through minimal ancestor navigation without revealing sibling files. Deny access on removed participants, revoked sessions, changed unaccepted NDA, closed/draft rooms, expired sessions, and unavailable source folders. Use opaque random visitor session credentials stored as hashes, Secure/HttpOnly/SameSite cookies, and an absolute 12-hour expiry.
- **Rationale**: The spec explicitly requires descendant overrides and immediate access removal. A centralized policy prevents list/search/view/download paths from drifting. Opaque, hashed sessions limit impact of database disclosure and cookie theft.
- **Alternatives considered**: Materializing all inherited grants; separate permission checks in each controller. Materialized state can become stale after grant changes; duplicated controller rules are difficult to audit.

### Email challenge and enumeration protection

- **Decision**: Keep invited visitor identities separate from Nextcloud accounts. Store only a hash of each six-digit code, enforce one-time use and ten-minute expiry, and maintain the specified five-failure/fifteen-minute per-address pause. Add the Nextcloud `BruteForceProtection` controller attribute and make invited and uninvited request responses indistinguishable. Send a code only after an invitation lookup succeeds.
- **Rationale**: The repository uses `BruteForceProtection` for public authentication endpoints and the spec explicitly defines the challenge lifecycle and generic response. App state is needed to implement per-email one-time-use and the exact lockout window.
- **Alternatives considered**: Creating Nextcloud user accounts or using share-by-mail guest accounts. Neither matches the app-scoped visitor requirements and either couples room access to unrelated account provisioning.

### Preview, conversion, and watermarking

- **Decision**: Use Nextcloud `IConversionManager` to convert supported Office documents to PDF, then use the configured core Imagick/PDF rendering support to rasterize the requested page, composite the visitor watermark, and return a page image. Render pages lazily for first-view performance. For permitted PDF/Office downloads, process all source pages to a new watermarked PDF in temporary storage and remove temporary files after response generation. Key any cached watermarked output by source etag, visitor/group identity, page, and watermark-template version; disable shared caching if identity isolation cannot be guaranteed. If conversion or watermarking fails, deny the viewer/download request rather than returning unwatermarked content. The app's readiness/room-opening validation must report missing preview, Office conversion, Imagick, or PDF delegate capability.
- **Rationale**: The repository exposes `IPreview` and `IConversionManager` but no generic OCP PDF watermarking interface. Core PDF preview itself relies on Imagick support, which is optional/configured. Server-side rasterization and watermark composition provides the required enforcement point without adding an unverified package; page-at-a-time processing avoids rendering all 300 pages before first view. Temporary per-visitor outputs avoid mixing identities in a shared cache.
- **Alternatives considered**: A browser-only CSS watermark; delivering original files when rendering fails; introducing an unverified PDF package. These are insecure, violate requirements, or conflict with the repository dependency guidance. The implementation checkpoint verifies deployment support and memory/disk behavior for full-document watermarked output.

### Ordering and room index

- **Decision**: Persist editor-defined sibling ordering as room-scoped node-order records. Build the index by traversing the live source tree and applying those order records, assigning deterministic default order to unconfigured siblings. Recompute numbering from the ordered tree so file additions, removals, moves, and explicit reordering are reflected without copying content.
- **Rationale**: Source files remain in their existing folder; room-specific ordering therefore must not rename or move underlying files. Traversing the current tree preserves external structural changes while the order map captures editor choices.
- **Alternatives considered**: Renaming/moving source nodes to control ordering; storing a complete static index snapshot. The former alters user files; the latter becomes stale.

### Audit, activity, and webhook retry

- **Decision**: Persist visitor-visible activity in an app activity table, separate from the instance audit history. Emit `OCP\Log\Audit\CriticalActionPerformedEvent` for required administrative lifecycle and settings changes. Use one room integration record and a durable background queue for event delivery, with three bounded attempts over thirty minutes. Sign the exact JSON request bytes with HMAC-SHA256, include an event ID and timestamp, and never let delivery failure roll back the room activity record.
- **Rationale**: Nextcloud 36 provides the typed critical audit event, and app background jobs provide durable scheduled work. The spec requires both room-level activity and instance administration audit records with independent availability.
- **Alternatives considered**: Using the general Activity app as the only audit store; making webhook delivery synchronous. General user activity does not provide the required room isolation/export semantics, and synchronous delivery would couple user actions to external endpoint availability.

### Scheduling and limits

- **Decision**: Enforce opening/deadline state at request time using the room's configured timezone and UTC timestamps; also run a periodic app background job to persist lifecycle transitions and enqueue closure events. Enforce group and participant limits transactionally when adding records.
- **Rationale**: Background jobs in this repository are time-insensitive and can run later than their target interval, so access cannot depend only on cron execution. Transactional checks prevent concurrent additions from exceeding configured maxima.
- **Alternatives considered**: Relying only on a periodic state transition job or checking limits only in the UI. Both can violate access windows or configured caps under delay/concurrency.

### Exports and file list integration

- **Decision**: Add room creation as a registered Files list action for eligible folders. Implement CSV activity export and PDF/XLSX index export as authenticated app responses, with the same room role checks as their screens.
- **Rationale**: The Files app exposes extension points for app scripts/actions; export formats and role scope are explicit in the spec.
- **Alternatives considered**: Patching core file-list code or exporting through an unguarded static file. These increase coupling or bypass current access checks.

## Repository evidence reviewed

- `version.php` identifies Nextcloud `36.0.0 dev`; root `composer.json` requires PHP `^8.3`.
- `apps/files_sharing/appinfo/routes.php` defines browser and OCS routes in a bundled app.
- `lib/public/Files/IRootFolder.php`, `lib/public/Files/Folder.php`, and `lib/public/Files/FileInfo.php` expose root/user-folder and node identity/owner access.
- `lib/public/IPreview.php` and `lib/public/Files/Conversion/IConversionManager.php` provide preview and format conversion interfaces.
- `lib/public/AppFramework/Http/Attribute/BruteForceProtection.php` is used by public authentication endpoints such as `apps/provisioning_api/lib/Controller/VerificationController.php`.
- `lib/public/Log/Audit/CriticalActionPerformedEvent.php` is emitted by app and core actions; `apps/files_sharing/lib/Migration` shows portable schema migrations; `apps/files_sharing/lib/ExpireSharesJob.php` shows a timed job.
- Root `package.json` uses Vue 3 and Vitest; PHP tests use PHPUnit.
