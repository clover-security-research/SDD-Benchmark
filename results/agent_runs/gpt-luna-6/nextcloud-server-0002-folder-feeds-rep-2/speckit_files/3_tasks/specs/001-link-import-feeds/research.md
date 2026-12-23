# Research: Add from Link and Folder Feeds

## Decisions

### Implement in the Files app

**Decision**: Add the feature to `apps/files` and follow its PHP, OCS, Vue/TypeScript, app-ORM, and test structures.

**Rationale**: Files already owns the standard folder new-file menu, file and folder APIs, administrator settings, notifications, activity providers, and file event registrations. The feature writes normal files and manages folder-scoped records, so these integrations belong at that boundary.

**Alternatives considered**: A new bundled app would isolate code but require an extra app-to-app interface for the Files UI and file lifecycle. Core-wide changes would make a Files feature harder to maintain and are not needed for the selected app-level design.

### Extend the Nextcloud HTTP client with a request-scoped approved-host policy

**Decision**: Add a request-scoped `nextcloud.allowed_local_hosts` option to the public HTTP client contract and core client implementation. Files supplies only normalized patterns from administrator settings. Core URL and redirect checks receive the option; DNS pin middleware resolves and pins each destination and accepts a local IP only when that request's hostname matches the allowlist. Ensure the middleware is present even if instance-wide DNS pinning is disabled, while preserving the configured behavior for other requests. For this feature option, force pinning and enforce the explicit allowlist even if the instance has globally enabled local remote servers. Make outbound requests through `OCP\Http\Client\IClientService` and the Files fetch service. Preserve HTTPS certificate checks and bounded redirect counts. Never set a global local-address override.

**Rationale**: `IClientService` is the public API used by existing apps. Its server implementation validates remote hosts and uses DNS pinning to limit DNS rebinding. `IClient` supports streaming. The current request option `nextcloud.allow_local_address` bypasses both the remote-host check and DNS pinning, so it cannot safely implement this feature. A narrowly scoped host-pattern option lets the public and private client layers make the exception together while preserving resolver pinning. The feature-specific request path must stay strict even when a site-wide local-server override is enabled. Credential headers must be omitted if a redirect changes origin.

**Alternatives considered**: Raw cURL/stream wrappers bypass Nextcloud's configured HTTP protections. Enabling the global `allow_local_remote_servers`/`allow_local_address` behavior weakens unrelated outbound requests. Using the existing per-request `allow_local_address` option would also disable DNS pinning. Blindly using automatic redirects cannot enforce the feature's per-destination allowlist and credential scope.

### Stage and publish only complete, bounded downloads

**Decision**: Fetch in background jobs using streaming reads into an `ITempManager` temporary file and request `Accept-Encoding: identity` so the content-length precheck, file-size cap, and budget count use the same uncompressed representation. Reject a known `Content-Length` that exceeds the file or remaining-budget limit before consuming the body; count bytes while streaming and abort immediately when the limit is crossed. Remove partial temporary data on every failure. Publish only after a complete successful response.

**Rationale**: A streamed temporary file avoids loading large responses into PHP memory and prevents partial content from appearing as a completed file. Identity content encoding keeps announced size and counted bytes aligned with the file that will be stored. `OCP\Files\File::putContent()` accepts a resource, so content can be copied through the normal file API without materializing a second in-memory string.

**Alternatives considered**: Buffering the response body has memory usage proportional to file size. Writing directly to the target file risks exposing partial data and replacing the last good feed content after a failed or oversized run.

### Persist folder feeds, runs, imports, and transfer usage in app ORM tables

**Decision**: Use app-framework ORM entities/repositories and an app migration for link imports, feeds, runs, and daily transfer accounting. Store stable folder and managed-file IDs rather than paths. Keep app settings in app configuration.

**Rationale**: Existing Files entities and repositories follow this pattern (`apps/files/lib/Db`); app migrations handle schema changes. Stable IDs survive folder rename/move. The feed/run relation supports history, state transitions, due scheduling, concurrency claims, and cleanup without relying on an in-memory queue.

**Alternatives considered**: AppConfig or user config cannot efficiently represent indexed, shared feed lists and run history. Storing paths would break when a folder is moved or renamed. A separate app database abstraction would duplicate existing server APIs.

### Queue work and schedule feeds with Nextcloud background jobs

**Decision**: Return an import/feed identifier promptly, queue work via `IJobList`, and use a timed dispatcher to enqueue due feeds. Claim one active run per feed transactionally. Queue the first feed run immediately. Recheck feature switches, actor responsibility, folder permissions, node identity, and limits in the worker before network access and again before publishing.

**Rationale**: Existing apps register `QueuedJob` and timed jobs in `appinfo/info.xml`; Files uses `IJobList` for asynchronous work. Network latency should not hold web requests open. Revalidation handles changes between request acceptance and execution.

**Alternatives considered**: Synchronous controller fetches have unbounded request duration and cannot reliably report completion. External queue dependencies are not part of the repository's stack. A single recurring job that performs all transfers serially would couple one slow source to unrelated feeds.

### Use ordinary file APIs and existing versioning

**Decision**: Resolve the managed file through `IRootFolder` in the folder owner's storage context, compare staged and current content hashes, and update the existing `File` with its stream only when content differs. Create the first feed file only after a complete response; use ordinary folder/file APIs so it consumes the folder owner's quota. Use `Folder::getNonExistingName()` for conflict-safe one-time imports and initial feed-file creation.

**Rationale**: `apps/files_versions` subscribes to normal file write events to retain versions. Standard node operations also preserve the storage owner's quota, locks, sharing, trash behavior, and file events. Writing only changed bytes avoids an unnecessary version, while transfer accounting remains charged to the requester/responsible user.

**Alternatives considered**: Direct storage writes bypass file-node events and may skip versioning or permission behavior. Delete-and-recreate can change file identity and break shares/favorites. Loading both files into strings is not suitable for large files.

### Encrypt source URLs, credentials, and signing secrets; never read them back

**Decision**: Encrypt full source URLs, saved credentials, optional signing secrets, and trigger bearer tokens with `OCP\Security\ICrypto`; keep encrypted values out of generic entities returned to the UI. Query strings can contain bearer-style signed links, so source URLs are write-only too: APIs expose the normalized host and allow a replacement URL or an explicit keep-current operation. Trigger endpoint plus bearer token are visible to eligible folder members because the spec requires them to be able to use the trigger address; store a hash for lookup and ciphertext for authorized readback. Put the bearer token in the Authorization header, never in the URL, so request-target logs do not capture it. List/detail responses expose whether credentials/signing are configured, not their values. Signatures use HMAC-SHA-256 over the timestamp and raw JSON request body with a short freshness window and constant-time comparison.

**Rationale**: Existing Nextcloud code uses `ICrypto` for application secrets. The feature has no need to disclose source URLs or stored secrets to folder members, and source URLs may themselves contain query-string access tokens. Trigger tokens must be recoverable for authorized folder members to copy the endpoint and bearer token, so store both a lookup hash and encrypted value. Timestamped signatures reduce replay risk while preserving an unauthenticated trigger contract.

**Alternatives considered**: Plaintext database values and audit/activity metadata would expose secrets to database readers and other folder members. Hashing the signing secret prevents HMAC verification; therefore it must be encrypted reversibly. Returning the URL, credential, or signing secret later is unnecessary; a forgotten value can be replaced.

### Use opt-in and bounded initial administrator defaults

**Decision**: Initialize both the master link-import switch and the feeds switch as disabled, leave the approved-host list empty, set the per-file maximum to 1 GiB, set daily transfer budget to zero (unlimited), and set the minimum feed interval to one hour. Administrators can change settings before enabling imports.

**Rationale**: The feature initiates outbound network traffic and background storage use, so administrators should opt in. An empty internal allowlist preserves public-only access until explicitly configured. One GiB and hourly cadence bound initial per-operation cost while remaining compatible with the shortest schedule in the spec; the explicit unlimited daily-budget default follows its zero-value semantics.

**Alternatives considered**: Enabling all transfer paths on upgrade would change instance behavior without an administrator action. Disabling internal addresses permanently would contradict the approved-host requirement. A lower daily budget could block legitimate instances before their administrator has assessed usage.

### Enforce per-user transfer budgets with reservation accounting

**Decision**: Count bytes against the requesting user for one-time imports and the current responsible feed user for every feed run. Use UTC day buckets. Atomically reserve a known-size transfer before fetching; for unknown size, reserve the remaining finite budget. Decrement reservations and charge actual received bytes as chunks arrive; release unused reservation after the run. A zero configured daily budget means unlimited.

**Rationale**: Asynchronous and concurrent transfers need a shared authoritative counter. Reservation prevents multiple simultaneous jobs from each consuming the same remaining allowance. Streaming accounting prevents a response from exceeding the budget after its size is known to be inaccurate or absent.

**Alternatives considered**: Post-run-only accounting permits parallel downloads to exceed the configured budget. Per-process counters are not reliable across server workers. UTC boundaries provide one stable day boundary for jobs executed without an interactive user's timezone context.

### Attach lifecycle and admin visibility to existing Files integrations

**Decision**: Add activity entries and user notifications for the actions and outcomes required by the spec; dispatch structured admin audit events for feed/settings changes and runs. Register listeners for file deletion and user lifecycle changes, and revalidate folders/files at run time. Do not include secrets or full credential-bearing URLs in messages.

**Rationale**: Files already registers activity providers and a notification service. The server exposes typed file and user events, and administrative audit uses `CriticalActionPerformedEvent`. These keep behavior discoverable and consistent with existing Files functionality.

**Alternatives considered**: Application logs alone are not a user-facing history. A custom audit table would duplicate audit infrastructure and still would not appear in the standard admin audit log.

### Add the action to the standard Files folder menu and keep public shares excluded

**Decision**: Register “Add from Link” in the Files new-file menu for eligible folders. The menu's `enabled` predicate checks permissions, public-share context, and excluded mount types; all corresponding checks are repeated in server controllers.

**Rationale**: Existing entries are registered from `apps/files/src/init.ts` via `addNewFileMenuEntry`, and the menu is reused in the folder view and embedded picker context. Frontend visibility is not an access-control boundary.

**Alternatives considered**: A separate navigation page is not the folder-local workflow specified. UI-only gating would allow crafted requests to bypass public-share or write restrictions.

## Repository Evidence

- Runtime versions and app target: root `composer.json` requires PHP 8.3; `apps/files/appinfo/info.xml` targets Nextcloud 36.
- HTTP client and protections: `lib/public/Http/Client/IClient.php`, `lib/private/Http/Client/Client.php`, `lib/private/Http/Client/ClientService.php`, `lib/private/Http/Client/DnsPinMiddleware.php`, and `lib/private/Security/RemoteHostValidator.php`.
- App ORM patterns: `apps/files/lib/Db/TransferOwnership.php` and `apps/files/lib/Db/TransferOwnershipMapper.php`.
- Queued work and registration: `apps/files/lib/BackgroundJob/SanitizeFilenames.php` and `apps/files/appinfo/info.xml`.
- Normal file writes and version handling: `lib/public/Files/File.php`, `apps/files_versions/lib/Listener/FileEventsListener.php`, and `apps/dav/lib/Service/ExampleEventService.php`.
- Files UI entry point: `apps/files/src/newMenu/` entries loaded by `apps/files/src/init.ts`; public-share context is available through `@nextcloud/sharing/public`.
- Settings, notifications, activity, and audit: `apps/files/lib/Settings/AdminSettings.php`, `apps/files/lib/Notification/Notifier.php`, `apps/files/lib/Listener/NodeAddedToFavoriteListener.php`, and `OCP\Log\Audit\CriticalActionPerformedEvent` usage in `apps/files/lib/Service/OwnershipTransferService.php`.

## Core HTTP Client Change

Document the request option in `lib/public/Http/Client/IClient.php`; apply it to URL checks in `lib/private/Http/Client/Client.php`; keep middleware available through `lib/private/Http/Client/ClientService.php`; and enforce it during IP resolution in `lib/private/Http/Client/DnsPinMiddleware.php`. Add focused tests that prove: an unapproved local host is rejected with normal settings and with the site-wide local-server override; a matching approved host is DNS-resolved and pinned; a DNS answer containing an unapproved local address is rejected; redirects are checked independently; a public URL cannot redirect to unapproved local addresses; credentials are not forwarded cross-origin; and allowlisted requests still pin DNS when the global DNS-pinning setting is disabled. Do not make the option available as an unchecked string from user input: only the Files policy service supplies administrator-validated patterns.

No product questions remain. This adds a public client option and core network behavior in addition to the Files feature. Repository contribution guidance recommends maintainer discussion in a ticket before implementation because the change crosses core HTTP security and several Files subsystems.
