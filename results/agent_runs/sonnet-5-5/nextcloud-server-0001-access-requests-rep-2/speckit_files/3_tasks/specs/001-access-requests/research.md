# Research: Access Requests

No NEEDS CLARIFICATION remain. Decisions were taken without stakeholder input and are recorded here. Repository facts were checked in the working tree.

## R1 Where the feature lives
- **Decision**: `apps/files_sharing`, with small hooks in `files` (`ViewController::showFile`), core login, `admin_audit` and the settings app.
- **Rationale**: The app already owns share creation, the notifier (`Notification/Notifier.php`), activity providers, the `ConfigLexicon`, OpenMetrics and sidebar tabs.
- **Alternatives**: A new app (more infrastructure, still depends on files_sharing); the `files` app (does not own sharing).

## R2 Entry point for `/f/{fileid}`
- **Decision**: `files` `ViewController::showFile` currently redirects to `index?fileid=` when `getFirstNodeById` fails. Change it so that, if the feature is enabled, it asks a files_sharing service whether the item exists (any owner, not trashed). If so, it redirects to the card route `/apps/files_sharing/access-request/{fileid}`. Otherwise it behaves as before, and the card route renders "This item no longer exists". The hand-off goes through an OCP-level event or a lazily resolved service, so `files` does not hard-depend on `files_sharing` internals.
- **Rationale**: Keeps numeric-ID links working (FR-001) and the master switch restores old behaviour (US8-1).
- **Alternatives**: Do the lookup in the Files frontend after the "not found" toast (leaks via the Files API and is harder to rate-limit).

## R3 Resolving an item the user cannot see
- **Decision**: Use the file cache via `IMimeTypeLoader`/`ICache` queries by `fileid` (a read-only lookup by ID in `oc_filecache` joined to `oc_storages`) inside `CardProvider`, then resolve the owner from the storage id (`home::<uid>`). Items on non-home storages (group folders, external storage, other `object::user:` storages) yield the "Ask the folder administrator" state with no form (FR scope assumption). Trash is detected through the existing trashbin path check (`files_trashbin` paths are not under `files/`).
- **Rationale**: Needs a lookup that bypasses the caller's mounts. Owner-home storages are the only supported ones, so the owner's user folder can be used for `getById` afterwards, and all later permission checks are done on the owner's and decider's views.
- **Alternatives**: Iterate mounts for all users (not feasible).

## R4 Decider computation (FR-012/013)
- **Decision**: `DeciderResolver` takes the owner plus, via `IManager::getAccessList($node, true, true)`, all users with access and filters those whose permissions include `PERMISSION_SHARE` using the owner's node. Group and team shares are expanded by `getAccessList`. It is recomputed at decision time and compared with the stored decider row. When `IAvailabilityCoordinator::getCurrentOutOfOfficeData($owner)` is in effect (`isInEffect`), the person who last modified the item is also added as a decider. If that person cannot be determined or lacks Share permission, the owner remains the only decider.
- **Rationale**: Reuses the permission model; avoids reimplementing group/team resolution.
- **Alternatives**: Own share-table queries (duplicates logic, misses teams).
- **Open item for implementation**: confirm the exact source for "last modified by" (activity query vs. file version author). Fallback: owner only.

## R5 Permission levels and cap (FR-006, FR-015)
- **Decision**: `PermissionLevel` maps View=READ, Edit=READ|UPDATE|CREATE|DELETE (files: READ|UPDATE), Edit&share=Edit|SHARE. Granted = requested/lower level, intersected with the deciding user's own `getPermissions()` on the item (via their user folder). If the intersection is lower than the chosen level, the decision is refused with an explanatory error for the UI, and email decisions fall back to the capped level and tell the decider. To keep behaviour simple and explicit, the **default is to refuse** and offer the capped level in the picker.
- **Rationale**: Prevents privilege escalation through the owner-owned share (SC-006).

## R6 Creating the resulting share (FR-016)
- **Decision**: `DecisionService` builds the share via `IManager::newShare()` with `setSharedBy(owner)`, `setShareOwner(owner)`, node from the owner's folder, type `TYPE_USER`, `TYPE_EMAIL` or `TYPE_REMOTE`, then `IManager::createShare()`. This applies instance sharing rules (expiry, password policy, group restrictions). `ShareNotFound`/`GenericShareException` leave the request pending and return the reason to the decider. For email shares the share password/send behaviour is delegated to the existing provider; for the domain-rule path the generated link mail is sent by the share provider to the supplied address only (FR-023). For raises (FR-009) `IManager::updateShare` changes permissions on the stored share id.
- **Alternatives**: Create shares as the decider (breaks "survives deciding user losing access").

## R7 Email decisions (FR-018..020, FR-019, FR-027)
- **Decision**: One row per (request, decider) in `share_access_deciders` with a 32-byte random token; only its SHA-256 hash is stored. The email contains three links `/apps/files_sharing/access-request/decide/{token}/{action}` (action ∈ approve, approve_view, decline). GET renders a confirm page (no state change, `Cache-Control: no-store`, `X-Robots-Tag: noindex`). POST executes with a per-token CSRF-safe form (the token itself is the capability; the controller uses `#[PublicPage]`, `#[NoCSRFRequired]` only for the POST, which is bound to the token). The decider identity is the row's decider; no `by` parameter exists. The requester secret is a different value in a different column and is never accepted by the decision controller. Row-level compare-and-set (`UPDATE … WHERE state='pending'`) enforces first-wins.
- **Rationale**: Mail scanners only issue GET/HEAD; per-decider tokens prevent forging attribution; separate secrets prevent a requester approving their own request.
- **Alternatives**: Single shared token plus `by` (rejected in spec); HMAC-signed stateless links (no revocation or first-wins record).

## R8 Requester status page and withdrawal (FR-025..027)
- **Decision**: `requester_secret` (hash stored) in the status URL `/apps/files_sharing/access-request/status/{secret}`. Withdrawal is a POST on the same page. Page output contains only the request and the item card. The hash is looked up in constant time.

## R9 Notification and email fan-out
- **Decision**: In-app notifications for every decider through `INotificationManager` (new subjects in the files_sharing `Notifier`, with action buttons using the OCS decision endpoint). Mail via `IMailer` with `IEMailTemplate`. Cap at 50 deciders per request for mail and notification (owner always included), recorded in the audit log if truncated. Dismissal on decision/withdraw uses `markProcessed` with the same object type and id.
- **Alternatives**: Queue mail through a background job (adds latency; `IMailer` is acceptable here, and failures are caught per recipient so one bad address cannot block the request).

## R10 Rate limiting (FR-005, FR-030)
- **Decision**: `#[AnonRateLimit(limit: 20, period: 3600)]` on the public submit action. `ILimiter::registerAnonRequest` keyed on a hash of normalised email/Cloud ID (e.g. 5/hour) and on the item id (e.g. 30/hour) inside the service. Card-metadata endpoints get a stricter `AnonRateLimit` (e.g. 60/10 min) and a `UserRateLimit` for logged-in users. Rate-limit values are constants that can be overridden through `ConfigLexicon` in follow-up.
- **Rationale**: Existing attributes and `ILimiter` are already used in `ShareAPIController`.

## R11 Federated profile lookup (FR-028)
- **Decision**: `FederatedProfileFetcher` uses `IClientService::newClient()`, which applies `allow_local_remote_servers` inside `lib/private/Http/Client` (verified in `Client.php`), never passing `nextcloud.allow_local_address`. Options: `timeout` 2 s, `connect_timeout` 2 s, `max` redirects 0, `stream`, reading at most the size cap. The URL comes from `ICloudIdManager::resolveCloudId`, https preferred per instance config. The name is read from the public `/ocs/v2.php/cloud/users/…` or the federated address book if available, else the given name is kept. The avatar is accepted only if `getimagesizefromstring` reports png/jpeg/gif/webp and it is re-encoded to a 128 px PNG via `OCP\IImage`; otherwise a default is used. Errors are logged at debug level and never returned.
- **Alternatives**: Own HTTP code or a new allowlist (rejected: spec requires no new permissiveness).

## R12 Auto-approve rules (FR-021..024)
- **Decision**: `share_access_rules` table (folder fileid, creator uid, kind `group|domain`, value). `RuleMatcher` walks the item's parent chain (file ids from the owner's folder) and tests: for logged-in local requesters, group membership; for email requesters, the domain (case-insensitive, exact domain only, no wildcard subdomains). The rule creator must belong to the group at creation time (checked server-side). Auto-approved shares are View only. Email-share link is only mailed to the supplied address and never returned in the response (the response is the same "check your inbox" for every path to avoid an oracle). Rules are also ignored if `auto_approve_enabled` is off.
- **Note**: Domain rules apply to unverified addresses, so only an email-delivered link is acceptable (spec assumption).

## R13 Activity, audit, metrics (FR-031/032)
- **Decision**: New activity provider `AccessRequests` with owner and decider streams and a user setting. A typed set of events in `OCA\Files_Sharing\AccessRequest\Event` is dispatched by the services. `admin_audit` gets a listener that logs the fields required by US8-2. Opt-in metrics are exposed through the existing `OpenMetrics` mechanism; they are computed from the request table, plus a counter for "not found" on item links incremented in `ViewController`.

## R14 Admin settings (FR-029)
- **Decision**: App config keys in `files_sharing` `ConfigLexicon` (`access_requests_enabled` default true, `access_requests_allow_email` default = `OCP\Share\IManager::shareApiAllowLinks`-independent check of the email provider enabled setting, `access_requests_allow_federated` default = outgoing federation setting, `access_requests_auto_approve` default true, `access_requests_expiry_days` 1–90, default 30). Exposed in the existing admin Sharing settings via initial state, validated server-side. Capability flag added to `Capabilities.php`.

## R15 Expiry
- **Decision**: `ExpireAccessRequestsJob` (TimedJob, hourly, batch 500) sets state `expired` where `created_at + expiry < now`, dismisses notifications and notifies the requester (notification or mail).

## R16 Login page link (FR-003)
- **Decision**: Core login template renders the link when `redirect_url` points to `/f/{id}`, the master switch is on and the app is enabled. The link target is `/apps/files_sharing/access-request/public/{fileid}`. The URL is parsed server-side; only the numeric ID is used.

## R17 Frontend
- **Decision**: Vue 3 components in `apps/files_sharing/src/access-request/`, built with the existing bundler config in the repo. The card page and public page are small standalone entry points (not the Files app bundle). The sidebar "Requests" section and "Request edit access" button extend the existing Sharing tab (`SharingTab.vue`, `SharingEntry.vue`). Text is rendered through text interpolation only (no `v-html`), with an "unverified" badge for non-account requesters (FR-011).
