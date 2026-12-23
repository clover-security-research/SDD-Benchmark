# Research: Add from Link and Folder Feeds

## Decisions

### Place the feature in the Files app

**Decision**: Extend apps/files for the authenticated user experience, server API, persistence, settings, background jobs, activity, and notifications.

**Rationale**: The workflow acts on the current Files folder and uses established Files components. The app already registers OCS routes, Vue UI, migrations, background jobs, settings, notifications, and activity providers. Transfer and URL-policy logic will live in dedicated services so HTTP controllers remain thin.

**Alternatives considered**: A new bundled app could isolate feed lifecycle and storage, but would add app enablement, navigation and cross-app integration work for a core Files workflow. Defer that split unless maintainers prefer it during the recommended architecture discussion.

### Queue transfer work and schedule feeds from persistent state

**Decision**: OCS controllers persist a pending import or feed-run request and enqueue a QueuedJob. A TimedJob runs on a short interval, selects due feeds using an index on status and next-run time, and enqueues bounded batches of run jobs. Record nextRunAt in the feed so edits and pauses can invalidate stale queued work. Require Nextcloud background jobs/cron to be configured.

**Rationale**: HTTP requests return promptly, while persistent job state survives worker restarts. This follows existing Nextcloud job patterns and avoids registering one scheduler job per feed.

**Alternatives considered**: Downloading in the request is unsafe for long transfers and ties progress to a browser connection. Re-registering a cron task for every feed complicates edits, deletion, and migration.

### Associate targets by stable node IDs and use Files APIs to publish

**Decision**: Persist the target folder node ID and target file node ID, along with the storage type eligibility result. Resolve nodes through the acting/responsible user’s Files root at run time. Use Files node and storage APIs for new-file creation and replacement so quotas, cache updates, hooks, and normal version behavior apply. Stage a complete response before modifying the destination. For a feed’s first file, use the platform keep-both naming behavior and bind the feed to the resulting file ID; later runs update only that bound file.

**Rationale**: IDs survive folder rename/move. A staged response protects existing content from network and size failures. The normal Files write path is required for version history and event consumers.

**Alternatives considered**: Persisting paths breaks on rename or move. Direct storage/database writes bypass normal file semantics. Binding to an existing same-name file at creation could unexpectedly take over a user's file.

### Enforce current permission, scope, URL, and transfer policy twice

**Decision**: Authorize authenticated OCS operations against current upload permission at request time, and revalidate permission, feed state, target association, admin switches, and transfer budget immediately before publish. Exclude group-folder and external-storage feeds. Do not expose import/feed management to public-link users. Apply the same HTTP(S), host allowlist, file-size, budget, and credential rules to preview, initial requests, manual/scheduled runs, trigger overrides, and every redirect hop.

**Rationale**: Folder permissions and administrator policy can change while a job is queued. The requirement denies public-link access and private/local destinations unless specifically allowed.

**Alternatives considered**: UI-only checks or request-time-only checks allow queued jobs to outlive authorization. Automatic redirects without revalidation can bypass host policy.

### Use a controlled HTTP client with streamed staging

**Decision**: Use OCP Http Client interfaces, with redirects disabled and handled one hop at a time. Before each request, normalize and validate the URL, resolve its host, check every resolved address against the internal-host policy, and use a transport path that pins the connection to the validated address. Apply bounded connect/read timeouts and a maximum redirect count. Only forward Basic or bearer credentials to the configured origin; strip them on cross-origin redirects. Reject URL userinfo and unsupported protocols.

**Rationale**: This uses the supported Nextcloud HTTP client and closes redirect, local-address, and credential-forwarding gaps. Stream response chunks into a server-side staging stream/file and stop when actual bytes exceed the configured maximum or remaining budget. Do not buffer the whole object in PHP memory.

**Alternatives considered**: PHP stream wrappers or file_get_contents do not provide the needed controlled redirect, DNS, timeout, and transfer accounting behavior. Automatically followed redirects cannot be checked hop by hop.

**Implementation note**: Confirm the supported IClientService custom-handler/transport options for DNS pinning against the exact Nextcloud 36 runtime before implementation. If the public client cannot pin the checked address, add a narrowly scoped transport adapter using the repository's supported HTTP stack; do not weaken the address check.

### Detect unchanged content with a streaming SHA-256 digest

**Decision**: Calculate SHA-256 while staging each successful response and compare it with a stored digest for the currently published file. If unchanged, discard staging without writing the file or creating a version. Update the stored digest only after successful publication.

**Rationale**: ETag and Last-Modified are optional, can be weak or incorrect, and do not prove byte equality. A streaming digest is deterministic and requires no extra full-file pass.

**Alternatives considered**: Conditional requests are useful optimizations but cannot be the correctness mechanism. Hashing after publication would require reading the target again and can leave an incorrectly recorded digest after failure.

### Keep quota accounting stable across calendar boundaries

**Decision**: Attribute all bytes in a run to the responsible user's local calendar date at run start. Reserve the known announced length before fetching when available; otherwise account each received chunk against the remaining budget. Count actual bytes from failed and over-budget transfers. If an unknown-size transfer reaches the remaining limit, stop and discard the staged file without publishing.

**Rationale**: One run has a single auditable owner and date. The spec requires actual failed bytes to count and says over-budget runs must not partially publish.

**Alternatives considered**: Splitting a single run across two date buckets complicates reservations and retry accounting. Counting only successful bytes permits repeated failures to evade the daily cap.

### Define feed collision, run serialization, and stale-job behavior

**Decision**: Use numbered keep-both naming when the first feed file is created, then store its file ID. Serialize runs per feed with a DB-backed claim/lease and unique active run key. A pause, deletion, or policy change invalidates a queued job; the worker checks the current row before fetching and again before publishing. A stale worker releases its lease and discards staging.

**Rationale**: Prevents overwrites at feed creation and overlapping workers from publishing out of order. Persistent claims work across multiple web/cron workers.

**Alternatives considered**: Relying only on a per-process lock fails in multi-node installations. Last-writer-wins allows an older/slower response to replace newer content.

### Protect trigger credentials and replayed requests

**Decision**: Generate a random opaque trigger capability token, store its hash for lookup and an encrypted copy so authorized folder members can copy the trigger URL from feed details. The public trigger endpoint accepts POST only, has no user session requirement, and is rate-limited atomically to 30 requests per feed per rolling minute. When a signing secret is configured, store it encrypted and verify HMAC-SHA256 over method, canonical path, timestamp, nonce, and SHA-256 of the raw request body. Require a timestamp within five minutes and a nonce unique for that feed in the accepted window. Compare signatures in constant time. The trigger URL is available in feed details only to authenticated members with upload permission, as required by FR-012. A signing secret is returned only at creation or rotation and is never returned again.

**Rationale**: The opaque URL gives the bearer trigger capability required by the spec. Signature, timestamp, and nonce prevent unauthorized or replayed calls when an additional secret is configured. Atomic database rate limiting works across server workers.

**Alternatives considered**: A static query-string secret leaks through logs and referrers. Signing only the body permits replay. A process-local rate limiter does not work in a cluster.

### Integrate through Nextcloud activity, audit, notification, and settings patterns

**Decision**: Emit folder activity through the Files activity provider and administrator audit events through the existing audit event interface. Notify the requester/current responsible person and folder owner according to outcome. Extend the Files admin settings UI and persist typed policy values through the app configuration API. Never put credentials, signing secrets, authorization headers, or URL userinfo in audit/activity/log/notification payloads. This checkout does not expose a generic public app telemetry API. Store only the requested aggregate measures behind an explicit feature-level opt-in; do not transmit them externally unless maintainers identify an existing Nextcloud opt-in reporting interface during architecture review.

**Rationale**: Uses established APIs and keeps secrets out of user-visible and administrative records.

**Alternatives considered**: A new telemetry dependency or a feature-specific external service is not required. If a central opt-in reporting surface is later selected, send only the approved aggregates and preserve the instance opt-in state.

## Repository patterns inspected

- Files UI, routes, migrations, jobs, settings, notifications, and activity are under apps/files.
- Existing background jobs use OCP BackgroundJob QueuedJob and TimedJob.
- Existing file operations use OCP Files node APIs; files_versions listens to normal file updates.
- OCP Http Client interfaces are in lib/public/Http/Client.
- Audit action event patterns exist in apps/files and apps/admin_audit.
- Current app code is PHP 8.3 and UI dependencies include Vue 3. The public API search in this checkout found no generic usage telemetry interface.
