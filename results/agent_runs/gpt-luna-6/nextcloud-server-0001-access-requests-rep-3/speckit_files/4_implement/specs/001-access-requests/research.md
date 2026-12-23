# Research: Access Requests

## Decisions

### Feature ownership and extension points

- **Decision**: Put request services, persistence, public pages, OCS routes, notifications, activity, automatic rules, expiry, and metrics in `apps/files_sharing`. Extend `apps/files` for its existing `/f/{fileid}` route and Files item/share UI. Use the existing delegated sharing settings section for administrator controls.
- **Rationale**: `files_sharing` already owns the share API, public `/s/{token}` flow, notification and activity providers, migrations, and share configuration. `apps/files/lib/Controller/ViewController.php::showFile()` is the hardcoded `/f/{fileid}` entry point. This keeps share policy with the existing share implementation and avoids a new app boundary.
- **Alternatives considered**: A new standalone app would add enablement, migration, settings, and inter-app wiring for a core sharing capability. Adding request columns to the `share` table would conflate a request with a granted share and make terminal request history awkward.

### Share grant and upgrade semantics

- **Decision**: Create or update shares through existing share manager/provider paths and existing policy checks. Map View to read; Edit to read/update for files and read/update/create/delete for folders; Edit & share adds share permission. For upgrades, update the existing share and preserve its identity.
- **Rationale**: `OCP\Share\IManager`, `IShare`, and `apps/files_sharing/lib/Controller/ShareAPIController.php` are the established sharing surfaces. Share APIs already enforce owner/reshare eligibility, policy restrictions, locks, and inherited attributes. A request is not itself a share.
- **Alternatives considered**: Directly writing to the share table bypasses policy and provider behavior. Creating a second share for an upgrade violates the spec and can leave duplicate grants.

### State and concurrency

- **Decision**: Store request submissions separately from shares. Serialize requester/item replacement using a unique requester-item slot row; perform decision state compare-and-set and share actuation in one transaction. Keep only one active request per requester/item, while retaining prior request snapshots as superseded history.
- **Rationale**: A unique slot key is portable across the configured database engines and avoids a partial unique index on `state = pending`. An atomic state transition prevents concurrent deciders from creating multiple outcomes.
- **Alternatives considered**: Enforcing the pending uniqueness only in the UI or with a pre-insert read is race-prone. A database-specific partial index is not portable across supported databases.

### Public request and token handling

- **Decision**: Use public routes for request submission, status, and email action confirmation, plus authenticated OCS routes for Files UI operations. Generate high-entropy bearer secrets with `OCP\Security\ISecureRandom`, store hashes, scope status tokens to read/withdraw, and bind action tokens to one decider and request. Do not change state on GET; a confirmation POST makes the decision.
- **Rationale**: Existing public share routes are in `apps/files_sharing/appinfo/routes.php` and `ShareController` uses the public-page lifecycle. `OCP\Notification\IManager` and `INotifier` support in-product notices; `apps/files/lib/Notification/Notifier.php` demonstrates actions. `ISecureRandom` and `IHasher` are available for capability tokens. Non-mutating GETs avoid email link scanners deciding requests.
- **Alternatives considered**: Putting bearer secrets in request IDs or storing raw tokens increases enumeration or database disclosure risk. Mutating on GET makes link prefetchers able to decide requests.

### Status-link retention

- **Decision**: Keep the status link available while a request is pending and for 90 days after its terminal state; then expire the bearer token and permit request cleanup according to normal retention policy.
- **Rationale**: The spec requires a private status link and terminal-state visibility but does not specify retention. A bounded 90-day window lets requesters review outcomes while limiting the lifetime of a bearer link that exposes identity and message details.
- **Alternatives considered**: An unbounded link lifetime makes the personal data available indefinitely to anyone who later obtains the URL. Expiring immediately on a decision conflicts with the required status view for approved/declined/withdrawn/expired requests.

### `/f/{fileid}` metadata boundary

- **Decision**: Keep `/f/{fileid}` as the legacy entry point and use it only to expose the limited request-card fields explicitly permitted by the spec; it never grants access to file contents. Treat link possession as the intended disclosure condition, apply request controls and rate limits, and include the numeric-ID guessability of this route in the required pre-implementation security review.
- **Rationale**: `apps/files/appinfo/routes.php` maps `/f/{fileid}` to `ViewController::showFile()`, which resolves IDs only in the current user's files and redirects inaccessible IDs to the Files view. Existing URLs contain no signed link token, so the server cannot distinguish a clicked URL from a guessed one without changing the legacy link format. The specification requires existing item links to remain entry points and explicitly allows the listed metadata to be shown to people with the link.
- **Alternatives considered**: Requiring a new signed item token would make the distinction provable but would invalidate old links unless the feature introduced another source of link context. Treating the ID as authorization to the file is rejected; only the narrowly scoped metadata/request flow can use this entry point. A design ticket must affirm the intended disclosure boundary before implementation.

### Deciders, email, and out-of-office behavior

- **Decision**: Snapshot the owner and current people eligible to share at request creation for notifications and status display; re-evaluate the acting decider against current share permissions at decision time. Bind anonymous email action capabilities to the decider's local user identity. When the owner is currently out of office, add the last modifier as an additional notified decider. Use Nextcloud's availability/out-of-office APIs rather than interpreting free-text status messages.
- **Rationale**: The spec requires notified-decider names and revalidation when permissions change. The server exposes `OCP\User\IAvailabilityCoordinator` and out-of-office data; `files_sharing` has the notification infrastructure. The action token is proof of access to that decider's email while the decision service remains the same for email and signed-in actions.
- **Alternatives considered**: Reusing the creation-time eligibility snapshot to authorize later decisions would allow removed deciders to act. Treating arbitrary status text as out-of-office is unreliable.

### Expiry and administrator controls

- **Decision**: Store feature settings as typed `IAppConfig` values exposed from a delegated admin setting in the Sharing section. Default master access requests and automatic rules to enabled, gate email/federated requests through their existing sharing settings, and validate expiry to 1–90 days with 30 days default. Expire requests in an idempotent `TimedJob` registered in `apps/files_sharing/appinfo/info.xml`.
- **Rationale**: Existing settings use `IDelegatedSettings`, initial state, and app config allowlists. Existing app migrations and `TimedJob` registrations provide portable persistence and cleanup patterns.
- **Alternatives considered**: Creating a separate global settings page adds navigation and configuration plumbing. Relying only on lazy expiry would leave stale pending notifications and would not notify requesters promptly.

### Requester rate limiting

- **Decision**: Apply Nextcloud's anonymous rate limiting to the public submission action at 20 requests per 3600 seconds, using the configured remote address handling and limiter storage. Return HTTP 429 before creating or replacing a request.
- **Rationale**: `OCP\AppFramework\Http\Attribute\AnonRateLimit` and the framework rate limiting middleware use the configured client address and a server-side backend. This avoids feature-specific throttle storage and respects trusted proxy configuration.
- **Alternatives considered**: A process-local counter would not work across workers or instances. A custom database counter duplicates shared framework behavior. The built-in limiter normalizes to an address subnet; the design ticket should confirm that this existing anti-abuse granularity is acceptable for the spec's per-IP wording.

### Federated identity and private networks

- **Decision**: Validate the user-supplied federation host before invoking any registered Cloud ID resolver, then validate the resolved host again. Do not enable the global `allow_local_remote_servers` switch or bypass its rejection for organization-controlled private federation hosts.
- **Rationale**: `OCP\Federation\ICloudIdManager` may invoke registered resolvers, so preflight validation prevents an untrusted private host from reaching a resolver before the policy check. `OCP\Security\IRemoteHostValidator` and `lib/private/Security/RemoteHostValidator.php` block local/private hosts by default. The global exception weakens unrelated outbound protections and does not meet FR-024's constraint.
- **Alternatives considered**: Disabling remote-host validation globally is rejected. Bypassing the validator for this lookup would reintroduce SSRF and DNS-rebinding risks. A feature-scoped allowlist cannot be safely implemented through the current validator interface without an explicit API for pinning or rechecking the approved destination.

### Activity, audit, and metrics

- **Decision**: Publish user activity through `OCP\Activity\IManager` and administrator audit events through the audit event/logger integration. Add opt-in aggregate metrics with bounded requester-type/status labels and duration histograms; do not include user, email, file, request, token, or IP identifiers.
- **Rationale**: Existing activity providers live under `apps/files_sharing/lib/Activity`; audit events use `OCP\Log\Audit\CriticalActionPerformedEvent` (see `apps/settings/lib/Controller/AuthSettingsController.php`). `files_sharing` already registers OpenMetrics exporters. Aggregate metrics satisfy the spec while limiting data exposure and label cardinality.
- **Alternatives considered**: A parallel feature-owned activity log would duplicate Nextcloud history and audit systems. High-cardinality labels or raw identifiers in metrics risk exposing personal data and degrading metrics storage.

## Repository Patterns Reviewed

- Public share route and authentication page: `apps/files_sharing/appinfo/routes.php`, `apps/files_sharing/lib/Controller/ShareController.php`, and the public share middleware.
- Legacy file link: `apps/files/appinfo/routes.php` and `apps/files/lib/Controller/ViewController.php::showFile()`.
- Share policy and updates: `apps/files_sharing/lib/Controller/ShareAPIController.php`, `OCP\Share\IManager`, and `OCP\Share\IShare`.
- Notification/action patterns: `apps/files/lib/Notification/Notifier.php`; sharing notifications in `apps/files_sharing/lib/Notification/Notifier.php`.
- Activity and audit: `apps/files_sharing/lib/Activity/Providers/` and `OCP\Log\Audit\CriticalActionPerformedEvent`.
- Migration and entity patterns: `OCP\Migration\SimpleMigrationStep`, `OCP\AppFramework\Db\Entity`, and `QBMapper` in neighboring first-party apps.
- Settings and jobs: `IDelegatedSettings`, `IAppConfig`, `TimedJob`, and app `info.xml` registrations.
- Tests: PHPUnit in app `tests/` and Vitest adjacent to frontend components/services.

## Resolved Unknowns

No additional package is required. The feature uses Nextcloud's existing share, federation, mail, notification, activity, audit, app config, rate limiting, migration, and job APIs.

### Implementation gate decisions

- **Decision**: Do not create an external ticket during this implementation run. The repository instructions prohibit opening issues on the agent's own initiative, and the implementation request asks for local working-tree changes. Resolve the gate locally using the following bounded decisions.
- **`/f/{fileid}` disclosure**: Treat possession of the legacy numeric URL as request-entry context, never as authorization to read file contents. Expose only the metadata listed by FR-001, only while request controls are enabled, and re-resolve item eligibility before every submission. Missing, trashed, group-folder, and external-storage items must not reveal stale details. This retains backward compatibility while recording numeric-ID guessability as a residual design risk for maintainers.
- **Private-network federation**: Do not weaken global remote-host validation and do not bypass it for an untrusted user-supplied host. Federated Cloud IDs must be resolved only through the existing Cloud ID and federation APIs. A feature-scoped private-host allowlist is not added until an existing validator API can enforce exact administrator trust while preserving DNS-rebinding checks; absent that supported boundary, private destinations remain blocked.
- **Decider expansion and last modifier**: Snapshot the owner and local users returned by the current share access list. Do not infer group/team source labels from the expanded user list. The public Files APIs inspected here do not expose a supported last-modifier user ID for a node; do not guess from activity or owner data, so the out-of-office fallback remains incomplete pending a supported metadata API.
- **Rationale**: These decisions limit the legacy route to the metadata expressly allowed by the specification, avoid turning public identity lookup into an SSRF primitive, and keep decider records grounded in supported current APIs. The incomplete fallback and source-label work remain explicit implementation gaps.
