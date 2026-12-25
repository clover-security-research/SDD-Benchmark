# Research: Access Requests

All unknowns from the Technical Context were resolved from the repository and the spec; no NEEDS CLARIFICATION remain.

## R1. Where the feature lives
- **Decision**: `apps/files_sharing`, namespace `OCA\Files_Sharing\AccessRequest`; minimal hooks in `apps/files` and `core`.
- **Rationale**: Spec assumes no new app; files_sharing owns notifications, activity, settings, migrations and share APIs already.
- **Alternatives**: new app (rejected by spec); putting logic in `files` (no sharing knowledge).

## R2. Detecting "exists but inaccessible"
- **Decision**: In `ViewController::showFile`, when the user's folder has no node, ask `AccessRequest\CardBuilder` which uses `IUserMountCache::getMountsForFileId()` to find the owner's mount, then loads the node via `IRootFolder::getUserFolder(owner)`. Items whose path is not under `files/` (trash) or whose storage is a group folder or external storage (checked via mount provider class / `IStorage::instanceOfStorage`) give the "no longer exists" / "Ask the folder administrator" states. If the feature is off, today's redirect is kept unchanged (SC-008).
- **Rationale**: Existing, supported way to resolve a file ID across users without scanning.
- **Alternatives**: direct filecache SQL (private API, rejected).

## R3. Entry URL
- **Decision**: One route `GET /apps/files_sharing/request/{fileid}` marked `#[PublicPage]`; logged-in sessions get the local card, anonymous visitors get the public form. `/f/{fileid}` keeps working (logged-in redirect from `showFile`; anonymous already goes to login, whose "Request access" link targets this route with the same numeric ID).
- **Rationale**: Same ID for both (FR-001); no change to existing pasted links.
- **Alternatives**: two routes (duplicated logic).

## R4. Login page link
- **Decision**: `LoginController::showLoginForm` already parses `redirect_url`; add an initial-state value `accessRequestUrl` only when the path matches `^/(index\.php/)?f/(\d+)$` and the feature is enabled; the login Vue/template renders the link.
- **Rationale**: Satisfies FR-003 with no impact on other redirects.

## R5. Credentials (FR-019, FR-020)
- **Decision**: 32-byte random tokens (`ISecureRandom`), stored only as SHA-256 hashes in `share_access_request_tokens` with `purpose` (`decider`|`requester`), optional `decider_uid`, `request_id`. Looked up by hash. Decider identity comes only from the token row. A requester token never matches the decide endpoints (purpose check) and vice versa. Tokens die when the request leaves `pending` (status token stays valid for read-only status until the request is closed or retention ends, but never authorises actions on a non-pending request). Email link: `GET /apps/files_sharing/request/decide/{token}?action=..&level=..` shows a confirmation page only; `POST` with CSRF-independent but token-bound form applies the decision. Level from the URL is parsed, then capped to requested level and decider permissions.
- **Rationale**: Fixes PRD's shared-token and `by=` issues; hashing means a DB leak cannot be replayed.
- **Alternatives**: signed HMAC links (no revocation/state), one token per request (violates FR-020).

## R6. Atomic first-decision-wins (FR-017)
- **Decision**: `UPDATE share_access_requests SET status='deciding' ... WHERE id=? AND status='pending'`; affected rows = 1 wins. Then create the share; on exception, set back to `pending` and surface the reason (US2.7); on success set `approved` with share ID. Same pattern for decline/withdraw/expire.
- **Rationale**: Portable across all DBs, no table locks.

## R7. Share creation (FR-016)
- **Decision**: `IManager::createShare` with `sharedBy = shareOwner = current owner`, share type USER / EMAIL / REMOTE, permissions from `Level` capped by requested level and by the decider's own permissions (`$node->getPermissions()` for the decider). For raise requests (US6), update the existing share via `IManager::updateShare`; if gone, create new. Manager enforces policies (password policy, enforced expiry, sharing disabled); failures keep the request pending.
- **Alternatives**: direct provider calls (bypass policies; rejected).

## R8. Deciders
- **Decision**: `DeciderResolver` uses `IManager::getAccessList($node, true, true)` for candidates, then re-checks each user's effective permissions on the node (`PERMISSION_SHARE`) so group/team shares are covered; at most 50 are notified (all can still decide in the sidebar). Out-of-office is read through `OCP\User\IAvailabilityCoordinator`. The last modifier is taken from the file's latest version author (`IVersionManager`) when the Versions app is enabled; if unavailable the fallback is skipped. The fallback user is only added if they currently hold Share permission.
- **Rationale**: Reuse existing access list computation; fallback is best-effort and always gated on Share permission (FR-014).

## R9. Notifications, email, activity, audit
- **Decision**: `Notification\Notifier` handles `access_request` objects (actions: approve, approve_view, decline). `Mailer` builds emails with `IMailer::createEMailTemplate`; all user content escaped by the template engine and length-limited. Activity provider `AccessRequests` with settings entry. Typed events (`AccessRequestCreated/Decided/Withdrawn/Expired`, `RuleAdded/Removed`) are dispatched; `admin_audit` `SharingEventListener` maps them to log lines (requester type/id, file ID, path, level, decider, share ID).
- **Rationale**: Existing extension points; single source of events for Activity and audit (SC-005).

## R10. Federated lookup (FR-026, SC-007)
- **Decision**: `FederatedProfileFetcher` parses the Cloud ID, resolves host, and decides per hop: public address → allowed; private address → allowed only if it matches `TrustedLookupHosts` (admin list of CIDR ranges and host suffixes stored in app config `access_requests_lookup_hosts`); otherwise no connection. Uses `IClientService` with `allow_redirects=false`, manual redirect loop (max 3) re-validating each hop, DNS resolved once and pinned with `CURLOPT_RESOLVE`-style option to prevent rebinding, 5 s total timeout, 256 KiB cap, image re-encoded via `IImage` (non-images dropped). Uses OCM discovery (`/ocm-provider` / `/.well-known/ocm`) then public `/index.php/avatar` / OCS user lookup. Failure is silent to the visitor; request still accepted with the typed name, labelled unverified. Never touches `allow_local_remote_servers`.
- **Alternatives**: toggling `allow_local_remote_servers` (spec forbids), `IRemoteHostValidator` only (all-or-nothing).

## R11. Domain rules & email verification (FR-024)
- **Decision**: No-account requests first send a verification email with a one-time verify token (distinct purpose `verify`). Rule matching runs on verification: exact, case-insensitive match of the part after the last `@` against `value` (no suffix or substring matching, IDN normalised). Verified match auto-approves at View and emails the share link; the visitor page polls/shows the link after verification. Unverified requests still notify deciders immediately (labelled unverified); only rule-based auto-approval waits for verification.
- **Rule validity**: evaluated at match time: creator must still hold Share permission on the folder; rule covers ancestors via path prefix on the folder's fileid ancestry (`$node->getParent()` walk, bounded depth).

## R12. Rate limiting and enumeration (FR-027)
- **Decision**: `#[AnonRateLimit]`/`#[UserRateLimit]` on card/preview/status; submission uses `#[AnonRateLimit(limit: 20, period: 3600)]` plus `#[BruteForceProtection(action: 'accessrequest')]`; confirmation emails throttled per address and per item via `ICache`-backed counters. Non-existent and inaccessible items return the same neutral response shape for anonymous visitors.

## R13. Settings (FR-028)
- **Decision**: New `ConfigLexicon` keys: `access_requests_enabled`, `_allow_email`, `_allow_federated`, `_allow_rules`, `_expiry_days` (1–90), `_lookup_hosts`. Email/federated defaults read the existing `shareapi_allow_links`/mail-share and `outgoing_server2server_share_enabled` values when unset.

## R14. Expiry, cool-down
- **Decision**: `ExpireAccessRequestsJob` (`TimedJob`, daily). Cool-down by querying the latest `declined` row per (requester key, file ID) within 24 h in `RequestService`.

## R15. Frontend
- **Decision**: Vue 3 pages built by the existing files_sharing build config (`access-request` entry), sidebar section added to `FilesSidebarTab`/`SharingTab` area, "Request edit access" as an action on the user's own share entry. Strings via `t()`.

## R16. Metrics (FR-030)
- **Decision**: Existing `OpenMetrics` collectors (opt-in by design); the `/f/` not-found counter is stored in `IAppConfig` counters incremented in `showFile`.
