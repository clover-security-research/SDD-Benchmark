# Research: Add from Link and Folder Feeds

## Repository Context

- `apps/files` is the existing Files application. Its `appinfo/routes.php` declares both browser routes and OCS routes; `lib/AppInfo/Application.php`, `appinfo/info.xml`, and `lib/Settings/AdminSettings.php` provide app registration, background-job registration, and admin settings integration.
- Files UI is a Vue/TypeScript application under `apps/files/src`. PHP tests use `apps/files/tests`; the repository uses PHPUnit and the frontend unit-test setup already used by Files components and services.
- App-owned schema changes use `OCP\Migration\SimpleMigrationStep` and `IDBConnection`. A current migration example is `apps/files/lib/Migration/Version2003Date20241021095629.php`; schema creation patterns are also present in `apps/files_reminders/lib/Migration/Version10000Date20230725162149.php`.
- `OCP\BackgroundJob\QueuedJob` and `IJobList` support queued work; `TimedJob` is used for periodic dispatch. Examples include `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php` and `apps/files_reminders/lib/BackgroundJob/ScheduledNotifications.php`.
- Folder activity is integrated through the Files activity provider and activity manager (`apps/files/lib/Activity/Provider.php`). The admin audit app registers event listeners and writes through its audit logger (`apps/admin_audit/lib/Listener/TrashbinEventListener.php`, `apps/admin_audit/lib/Actions/Action.php`).

## Decisions

### 1. Implement inside `apps/files`; make audit a separate consumer

**Decision**: Keep controllers, storage, jobs, settings, activity, and UI in `apps/files`. Emit typed feed/import domain events and register audit listeners in `apps/admin_audit`.

**Rationale**: File addition and per-folder management belong to the Files workflow, and the Files app already owns the required extension points. Existing admin-audit code consumes events rather than requiring file-management code to directly depend on the audit implementation.

**Alternatives considered**: A new standalone app would isolate the feature, but it would add app enablement/dependency behavior and still require integration into Files screens and admin settings. Direct calls from Files to the audit logger would couple the feature to an app-specific service. The event consumer keeps those responsibilities at their current boundaries.

**Implementation note**: Confirm app enablement/dependency behavior while implementing the audit listener so the feature's mandatory audit records remain available on supported installations.

### 2. Use OCS for signed-in operations and a separate public trigger route

**Decision**: Add authenticated OCS endpoints for link import, folder feed CRUD/actions, and administrator settings. Add a public POST route for trigger URLs, with no folder or management data exposed through it.

**Rationale**: Files already uses OCS routes for its APIs, while a CI system needs to call a trigger without a Nextcloud account. The anonymous route is a narrow capability endpoint and returns only a queued-run result.

**Alternatives considered**: Browser-only endpoints would not give external systems a stable documented API. OCS for the trigger would require account credentials and fail the unauthenticated trigger requirement. Reusing the full management controller anonymously would expose unnecessary operations.

### 3. Queue all remote transfers and dispatch due schedules periodically

**Decision**: Controllers validate request shape and enqueue work. A `QueuedJob` performs one import or feed run. A `TimedJob` checks due feeds at one-minute intervals and enqueues due runs; the first feed run is enqueued immediately. Database state and a per-feed lock/claim prevent overlapping runs.

**Rationale**: Transfers can be slow or large and should not hold user or trigger HTTP requests. One periodic dispatcher provides a single implementation for hourly, daily, weekly, and minimum-interval scheduling without creating an unbounded number of jobs.

**Alternatives considered**: Synchronous downloads are vulnerable to request timeouts. A separate cron job per feed complicates rescheduling and cleanup. A one-minute dispatcher gives minute-level due-time precision, which is sufficient for the schedules in the spec.

### 4. Use core HTTP client protections and validate every destination

**Decision**: Use `OCP\Http\Client\IClientService` and the platform HTTP client rather than raw cURL. Validate scheme, DNS-resolved addresses, administrator allowlist, response limits, and each redirect before following it. Enable `nextcloud.allow_local_address` only for a host approved by the feature's allowlist. Do not forward credentials when the host changes.

**Rationale**: `lib/private/Http/Client/DnsPinMiddleware.php` and `lib/private/Net/IpAddressClassifier.php` already provide DNS pinning and local-address classification. The feature still needs its own policy decision and redirect-by-redirect checks to meet FR-002 and avoid DNS rebinding and redirect bypasses.

**Alternatives considered**: Raw cURL would duplicate platform HTTP configuration and lose the built-in DNS protections. Automatically allowing local addresses would bypass the administrator-controlled allowlist. Checking only the initial URL would not protect redirect destinations.

### 5. Stream to bounded storage and atomically account actual bytes

**Decision**: Stream the response into bounded temporary storage while enforcing the configured maximum and remaining budget on each received chunk. Record per-user/day `bytes_used` and in-flight `bytes_reserved` under a transactional update so simultaneous jobs cannot both consume the same remaining allowance. Do not publish partial output to the target folder.

**Rationale**: `Content-Length` may be missing or inaccurate, and the spec requires stopping at actual-byte limits. Reservations coordinate concurrent downloads; the final file is not exposed until retrieval and validation complete.

**Alternatives considered**: Trusting `Content-Length` misses chunked and dishonest responses. In-memory buffering scales poorly for large allowed files (up to 50 GB). Counting usage only after completion allows concurrent jobs to exceed the limit.

### 6. Write through Nextcloud file nodes and retain node identity

**Decision**: Store the target folder node ID and the feed's current file node ID, together with the user/storage context needed to resolve them. Resolve nodes through the user's Files view before enqueue and again before execution; perform creates and updates through `OCP\Files` APIs so quota, permissions, trash, and versioning are applied. Compare content hashes before opening a file for replacement. Generate a conflict-free name for one-time imports without overwriting an existing node.

**Rationale**: Stored paths break when folders are renamed or moved. Core file-node writes preserve standard storage and version behavior; skipping writes for equal content preserves version history.

**Alternatives considered**: Direct writes to a storage path bypass normal access/quota/version behavior. Re-downloading into a new feed file each run conflicts with the same-current-file and version requirements. Replacing unchanged content creates needless versions.

### 7. Keep credentials private and make edits explicit

**Decision**: Support no credentials, HTTP Basic credentials, and bearer tokens as specified. Encrypt source URLs (including query strings), credential payloads, and trigger signing secrets with `OCP\Security\ICrypto`; never serialize encrypted fields in API read models. Credential and secret edit operations use explicit `keep`, `replace`, and `remove` actions. Generate the trigger capability and optional signing secret with cryptographically secure random values; show a signing secret only when first generated or rotated.

**Rationale**: `apps/webhook_listeners/lib/Db/WebhookListener.php` demonstrates encrypted secret persistence. URLs can carry signed query parameters, so encrypting the complete URL prevents a source address from accidentally becoming a plaintext credential. Explicit edit operations distinguish an empty input (preserve) from a request to remove a secret.

**Alternatives considered**: Plaintext database storage increases the impact of database exposure. Returning masked or encrypted values still risks accidental disclosure and does not meet the requirement that saved values never be shown. Treating an empty field as removal contradicts the edit-preservation requirement.

### 8. Make the trigger narrow, signed when configured, and rate limited per feed

**Decision**: Use an unguessable trigger token in the copied URL. For feeds configured with a signing secret, require `X-Nextcloud-Feed-Signature: sha256=<hex>` equal to the HMAC-SHA-256 of the exact raw request body, compared in constant time. Apply a 30-per-minute limiter keyed to the feed token/feed ID. Reject unknown and paused feeds as not found. Accept only per-run source/name overrides and do not persist them as feed settings.

**Rationale**: This matches FR-012 and keeps signature verification independent of JSON key ordering or body re-encoding. Nextcloud exposes `OCP\Security\RateLimiting\ILimiter` and controller rate-limit attributes; a feed-keyed limiter is required because the limit is per feed rather than only per source IP.

**Alternatives considered**: An authenticated OCS trigger excludes outside systems without accounts. A signature over reconstructed JSON can differ from the caller's bytes. A global or IP-only limit does not enforce the specified per-feed threshold.

### 9. Redact source URLs in logs and user-facing feed summaries

**Decision**: Reject source URLs containing user-info credentials. Show the host in the feed list. Audit and activity records contain a normalized source address with query and fragment removed; triggered audit records also include the caller IP and start method. Never include credential values, signing secrets, or full secret-bearing URLs.

**Rationale**: FR-017 requires source attribution but forbids secret disclosure. Query strings commonly contain signed URL tokens, and URL user-info can contain passwords.

**Alternatives considered**: Logging the full URL risks turning audit records into a credential store. Omitting all source attribution would fail the audit requirement. Host/path attribution gives operators useful context without recording query secrets.

### 10. Use a stable per-user daily accounting bucket

**Decision**: Aggregate transferred bytes by responsible user and calendar day in the instance timezone. Feed runs charge the current responsible user; one-time imports charge their requester. A completed account deletion transfers feed responsibility to the target folder owner as the spec directs.

**Rationale**: The spec defines a per-person daily budget and ties feed usage to the responsible creator. Site-local day boundaries align the total with administrator/user expectations; the timezone is already part of the schedule policy.

**Alternatives considered**: A UTC boundary is simpler but can split one local workday unexpectedly. Lifetime totals do not implement a daily budget. Charging only the folder owner contradicts FR-014.

## Clarifications Resolved

The input spec already fixes allowed schemes, credentials types, signature algorithm, default limits, schedule classes, audit fields, and transfer behavior. No unresolved `NEEDS CLARIFICATION` items remain for Phase 1. Before implementation, discuss the cross-app audit boundary, shared-folder ownership model, and outbound-request policy in a project ticket; the feature crosses Files, admin audit, permissions, scheduling, and server-side network access. The implementation must also validate the event boundary and correct user-view resolution for shared folders against the supported Nextcloud runtime.
