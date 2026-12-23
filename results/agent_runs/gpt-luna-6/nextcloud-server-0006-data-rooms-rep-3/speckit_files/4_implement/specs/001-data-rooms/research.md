# Research: Data Rooms

## Decisions

### 1. Implement as an independent bundled app

**Decision**: Add `apps/data_rooms` with its own app metadata, routes, migrations, services, jobs, Vue surfaces, and tests. Keep the feature disabled by default and do not modify ordinary public-share behavior.

**Rationale**: Rooms have an independent lifecycle, guest identity/session model, bidder grants, activity, and settings. The existing apps demonstrate the required structure: `apps/files_sharing/lib/AppInfo/Application.php` and `apps/files_external` for app lifecycle and settings; `apps/files_sharing/appinfo/routes.php` for authenticated OCS and public route separation; `apps/files_external/lib/Migration/` for schema migrations; and `apps/webhook_listeners/appinfo/info.xml` for delegated administration metadata.

**Alternatives considered**: Adding room-specific behavior to `files_sharing` would couple rooms to ordinary share permissions and public-share authentication. A core implementation would add unrelated app lifecycle and schema concerns to server core. Both alternatives increase the risk that a room grant changes ordinary sharing semantics.

### 2. Reference source nodes; enforce room grants in the app

**Decision**: Store the source folder's stable file and storage identifiers and resolve it through Nextcloud filesystem node APIs. Use the current room and visitor context to authorize every tree, search, viewer, download, index, and export request. Never expose stored IDs as proof of access.

**Rationale**: `OCP\Files\Folder` provides `getById()` in `lib/public/Files/Folder.php`; Nextcloud's file and share code uses `IRootFolder` and `Node` abstractions (for example `apps/files/lib/Controller/ViewController.php` and `apps/files_sharing/lib/ShareTargetValidator.php`). This preserves existing files and supports shares, team folders, and external storage without copying bytes. `apps/files_sharing/lib/Controller/ShareInfoController.php` recursively lists share children, demonstrating why room results need a room-aware server-side filter rather than client-side hiding.

**Alternatives considered**: Copying room files would break the no-copy requirement and create synchronization and deletion hazards. Creating one public share per bidder group would expose the generic share model, complicate group-private search/index output, and change sharing semantics.

### 3. Resolve hierarchical grants centrally

**Decision**: Implement a single `AccessPolicy` service that resolves the closest explicit grant from a folder to the source root. For visitors, `View` permits reading and preview, while `Download` permits both; omitted grants deny access. The most-specific folder grant overrides its inherited value. Internal deal-team membership permits reading the full room tree, but a download initiated through the room requires the administrator, editor, or viewer to select a bidder-group context whose effective grant is `Download`. Use the policy before constructing every response or reading file content.

**Rationale**: FR-004 grants deal-team read access while limiting downloads to `Download` grants; FR-007 and the edge cases require inherited access with descendant overrides, while FR-008 and SC-002 require consistent visitor filtering across every discovery and delivery surface. One policy avoids a route-specific interpretation of grants.

**Alternatives considered**: Relying on filesystem ACLs alone cannot distinguish bidder groups. Filtering in Vue would still allow direct ID requests and would leak through search, exports, or error differences.

### 4. Use a separate, revocable visitor credential model

**Decision**: Keep visitors out of `IUserSession`. Persist a hash of each six-digit code, normalized address, expiry, consumed time, and address lockout state. Add an opaque random visitor session cookie whose hash is stored server-side; make its lifetime at most 12 hours. Recheck room state, group membership, NDA version, and file grant on each protected request. Invalidate sessions on visitor/group removal and room closure. Apply address-based five-failure/15-minute lockout as well as Nextcloud IP brute-force protection.

**Rationale**: Visitors are not Nextcloud accounts, and ordinary public-share password state does not represent room membership or NDA consent. Existing public endpoints use `#[PublicPage]`, `#[NoCSRFRequired]`, and `#[BruteForceProtection]` where appropriate (for example `apps/files_sharing/lib/Controller/ShareInfoController.php`); Nextcloud provides secure random and crypto interfaces for credential generation and storage.

**Alternatives considered**: A normal public share token is a bearer credential and has no room-specific one-time email verification, bidder grouping, or current-NDA acceptance. A Nextcloud user account would violate the external visitor model.

### 5. Split instance audit history from visitor activity

**Decision**: Emit structured `OCP\Log\Audit\CriticalActionPerformedEvent` events for the FR-026 administrative actions. Store room visitor activity separately for in-room review, filtering, time-spent calculation, and CSV export. Persist webhook deliveries independently, linked to the source activity event.

**Rationale**: `lib/public/Log/Audit/CriticalActionPerformedEvent.php` is the public bridge consumed by `apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php`; `apps/admin_audit/lib/IAuditLogger.php` is app-private and is not a general feature API. A dedicated activity table provides room-level queries that the instance audit stream does not promise.

**Alternatives considered**: Depending directly on `admin_audit` would couple the feature to an implementation-private interface and may fail when that app is disabled. Using only the room activity table would omit required instance audit history.

### 6. Use queued, inspectable webhook delivery

**Decision**: Persist event payload, attempt count, next-attempt time, terminal status, response status, and a sanitized response summary. Enqueue delivery through `IJobList` and the Nextcloud HTTP client. Use bounded exponential retry and stop after the specified three retries within 30 minutes. Sign requests when configured. A test request returns a sanitized status/body summary to the administrator.

**Rationale**: `apps/webhook_listeners/lib/Listener/WebhooksEventListener.php` and `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php` show the event-to-job-to-HTTP-client pattern. `apps/federatedfilesharing/lib/BackgroundJob/RetryJob.php` and `apps/lookup_server_connector/lib/BackgroundJobs/RetryJob.php` demonstrate retry jobs. Existing webhook delivery logs failures but does not provide the persistent, inspectable retry state required here.

**Alternatives considered**: Sending synchronously from a visitor request can delay content access and lose events on timeout. Reusing the existing generic webhook-listener persistence does not provide Data Rooms' endpoint ownership, retry status, test response, or required event schema.

**Endpoint policy decision**: Accept only HTTP or HTTPS URLs, disallow URL user-info, do not follow redirects, and never pass a configured shared secret to another host. Because the spec expressly permits internal CRM targets, final outbound destination controls must be agreed before implementation; a blanket block of private addresses would conflict with the spec.

### 7. Put document delivery behind an explicit renderer adapter

**Decision**: Define an app-owned server-side renderer/converter interface that supports page output and watermarked PDF output. Route all files through it after authorization, and provide the original-format download only for non-PDF/non-Office formats with Download grant. Use existing Nextcloud preview APIs only for previews they actually support.

**Rationale**: `lib/public/Preview/IProviderV2.php` describes thumbnail generation, not complete-document rendering or PDF watermarking. `apps/viewer` configures the viewer experience but does not provide a general server-side Office-to-PDF or watermark API. `composer.json` and the checked-in `3rdparty`/`lib/composer` trees do not include a general PDF/XLSX generation library. No compatible dependency or service is selected in this checkout.

**Alternatives considered**: Treating a thumbnail as a document viewer would fail the supported-document and page-view requirements. Relying on client-side watermark overlays would not watermark the downloaded PDF or reliably prevent direct downloads. Selecting a new library without registry and compatibility validation would violate repository contribution rules.

**Decision gate**: Before implementation, maintainers must select the supported runtime provider and export approach for PDF/Office rendering, per-page watermarking, PDF export, and XLSX export. This resolves the application boundary now while avoiding a false claim that the repository already has this capability.

### 8. Compute private indexes from authorized content

**Decision**: Persist editor-controlled ordering for folders and files. Build the index at request time from the user's authorized visible tree, then assign hierarchical numbers after pruning hidden nodes. Export through the same index service so visitor exports and on-screen views share one source of truth.

**Rationale**: The spec resolves the index tension in favor of omitting hidden files without exposing gaps or paths. Recomputing numbers from the visible tree prevents hidden entries from affecting visitor numbering and supports current ordering.

**Alternatives considered**: A globally numbered index would reveal missing documents or counts. Separate implementations for UI and export could drift or leak hidden content.

### 9. Make scheduled state safe when jobs are delayed

**Decision**: Calculate effective room state from opening/closing timestamps in the request-time policy and register background jobs to persist transitions and emit corresponding events/audit actions. Interpret schedule values in the owner's selected time zone and store normalized UTC timestamps.

**Rationale**: A delayed or stopped cron worker must not preserve visitor access past the deadline. The user story requires scheduled open and close as well as manual close/reopen. Nextcloud app jobs are registered through `IJobList` and app bootstrap patterns.

**Alternatives considered**: Relying solely on cron creates a window where an overdue room remains accessible. Relying only on request-time checks delays audit and webhook transition events until the next request.

### 10. Use app configuration for instance defaults and app tables for room state

**Decision**: Store global enablement, eligible account groups, watermark default, participant limit, maximum groups, and mail sender name through Nextcloud app configuration. Clamp the configured group limit to 50 and default the participant limit to 25. Persist room/group/participant/grant/activity records in migrations and query-builder mappers.

**Rationale**: Settings are instance-wide defaults; room records need transactional relations, uniqueness, and indexed filtering. Existing admin settings patterns include `apps/files_external/lib/Settings/Admin.php` and `apps/webhook_listeners/appinfo/info.xml`.

**Alternatives considered**: Storing relational room state in app config would make constraints and participant/activity queries difficult. Duplicating global settings into every room would make default changes ambiguous.

## Repository References

- App lifecycle, route, migration, settings patterns: `apps/files_sharing/`, `apps/files_external/`, `apps/webhook_listeners/`.
- File access APIs: `lib/public/Files/Folder.php`, `lib/public/Files/IRootFolder.php`, `apps/files_sharing/lib/ShareTargetValidator.php`.
- Public-share behavior to avoid conflating with room policy: `apps/files_sharing/lib/Controller/ShareInfoController.php`, `apps/files_sharing/lib/Controller/PublicPreviewController.php`.
- Audit bridge: `lib/public/Log/Audit/CriticalActionPerformedEvent.php`, `apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php`.
- Viewer/preview limits: `lib/public/Preview/IProviderV2.php`, `apps/viewer/lib/`.
- Background job and webhook patterns: `apps/webhook_listeners/lib/Listener/WebhooksEventListener.php`, `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php`, `apps/federatedfilesharing/lib/BackgroundJob/RetryJob.php`.

## Implementation decisions recorded during T008

A maintainer discussion could not be opened from this code-only implementation session. To proceed without inventing a package, the implementation keeps PDF/Office rendering and per-page watermarking behind the app-owned `DocumentRendererInterface`. This checkout has no selected provider and the default adapter returns an unavailable response; rendered-page and watermarked-PDF delivery stay fail closed until a supported provider is supplied. Index PDF/XLSX exports use a small app-owned exporter and the PHP ZIP extension for XLSX.

Webhook requests accept HTTP or HTTPS URLs without embedded credentials, do not follow redirects, and sign the exact JSON body with HMAC-SHA256 when a secret is configured. Internal CRM addresses remain allowed because the feature requirements explicitly permit them and room administrators configure the destination. Test and delivery results expose only the HTTP status, not response headers or body.

Room deletion removes room-scoped activity and delivery data while retaining a deleted room tombstone and the independent instance audit event. Source files remain untouched. These decisions resolve the local implementation choices; maintainers should review the renderer interface and webhook destination policy before enabling document delivery or outbound hooks in production.
