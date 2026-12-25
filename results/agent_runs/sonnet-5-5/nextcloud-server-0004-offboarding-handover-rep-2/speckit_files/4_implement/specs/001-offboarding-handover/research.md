# Research: Offboarding and Handover

All Technical Context items are resolved; no `NEEDS CLARIFICATION` remain. Items are Decision / Rationale / Alternatives.

## R1 – Where the code lives
- **Decision**: New bundled app `apps/offboarding` (namespace `OCA\Offboarding`), structured like `apps/files_reminders`.
- **Rationale**: Feature is cohesive, needs migrations, jobs, settings, commands. Core stays untouched, matching repo convention for features.
- **Alternatives**: Extending `apps/files` (too unrelated, already large); core `lib/` (public API burden).

## R2 – Live read-only handover preview
- **Decision**: `HandoverMountProvider` implementing `OCP\Files\Config\IMountProvider` returns, for the successor, a mount "Handover from <name>" backed by the leaver's home storage wrapped with a read-only/permission-masking wrapper (`PERMISSION_READ|PERMISSION_SHARE`), excluding paths of personal markers by hiding them in the wrapper (also from trashbin/versions views by registering the same exclusion in the plan's marker lookup used by the wrapper). Mounts exist from plan save, so web, desktop, mobile and WebDAV all see it without sync.
- **Rationale**: Mount providers are how shares/group folders appear in every client; the permission mask enforces FR-011 server-side; live view satisfies FR-010. Shares created by the successor on preview items are normal shares owned by the leaver's files via the successor's reshare permission; at cutoff the share step re-points them (R5). On cancel the plan listener deletes such shares.
- **Alternatives**: Per-file copy (stale, costly); real user-to-user share (needs share row per item, appears in "shared with you", would be reshared into the leaver's own share list).
- **Open implementation risk**: Deleted files/versions visibility is provided by exposing the leaver's trashbin and versions through the preview mount view; verify in tasks that `files_trashbin`/`files_versions` honour the wrapper. Personal-marker exclusion must also be applied there (SC-004).

## R3 – Personal markers
- **Decision**: Store `file_id` (not path) in `offboarding_markers`, so marks follow renames/moves. Validate on mark: owned by leaver, not shared with others (`IShareManager::getSharesBy`), not a received share mount, not under a group folder mount, not the home root. Cutoff deletion uses `Node::delete()` then purges trashbin/versions entries for the subtree (existing `OCA\Files_Trashbin\Trashbin::deleteAll`/versions expire helpers) before the transfer step.
- **Rationale**: Handles FR-014/15 and the rename edge case; ids avoid leaking names in the DB queries used for reports (only count/size is aggregated).
- **Alternatives**: Path-based markers (break on rename); tag-based (visible to others through system tags APIs).

## R4 – Cutoff execution engine
- **Decision**: `CutoffJob` (a `TimedJob`, 1-minute interval) selects due plans and atomically moves status `in handover → executing` (UPDATE … WHERE status = …, checks affected rows) to guarantee one run per plan (FR-021). `CutoffRunner` iterates ordered `StepInterface` implementations, writing a `offboarding_steps` row (pending/done/failed, message, attempt) per step; a failed step sets plan `failed` and stores `current_step`. Retry (UI/occ) resets to `executing` and resumes at the first non-done step. Every step is idempotent (e.g. share re-creation keyed by original share id in a mapping column).
- **Rationale**: Satisfies FR-019–021, SC-006. Uses the standard job list (works with cron).
- **Alternatives**: One `QueuedJob` per step (more bookkeeping, harder retry); long single transaction (not resumable).

## R5 – File and share transfer
- **Decision**: Step 3 calls `OwnershipTransferService::transfer($leaver, $successor, '/', null, move: true, …)`; that service already migrates shares owned by the source (user, group, mail, link, federated) preserving tokens. Destination folder naming "Handover from <leaver> (<date>)" is already the service's default pattern; the plan passes its own `useUserId=false`. Step 4 verifies and fixes shares not handled (e.g. successor-made preview shares) and records counts. Step 5: incoming shares whose sharer belongs to a leaver's group are re-targeted to the successor through `IShareManager`; others produce a notification with a "Re-share with successor" action calling an endpoint authorised for the sharer.
- **Rationale**: Reuse mandated by AGENTS.md; FR-050 keeps manual transfer unchanged because the service is only called, not modified. The only change allowed to it is a minimal return/report hook if counting is not available (to be verified).
- **Alternatives**: Re-implementing transfer (duplication, risk).

## R6 – Account lockout and device wipe
- **Decision**: Step 1: `IUser::setEnabled(false)`; `IProvider::invalidateTokensOfUser` (sessions, app passwords) ; remember-me tokens via same token store; remote wipe by marking tokens wipe-requested through `OCP\Authentication\Token\IProvider::markTokenForWipe` where tokens are wipeable (existing RemoteWipe mechanism) before invalidating.
- **Rationale**: Existing remote wipe flow; wipe must be requested before deletion of tokens, hence ordering inside step.
- **Alternatives**: Custom session store handling (unneeded).

## R7 – Out-of-office
- **Decision**: `AbsenceService::createOrUpdateAbsence` with start = cutoff day, end far-future/none as supported, message from admin template with placeholders `{name}`, `{organisation}`, `{successor}` (organisation = theming name). The step is skipped with a report note if the DAV app absence feature is unavailable.
- **Rationale**: FR-022, FR-051 limit groupware processing to this.
- **Alternatives**: Writing Sieve directly (bypasses the app).

## R8 – Role handover
- **Decision**: `IGroupManager` + `ISubAdmin`. Handover set = leaver groups minus `admin` and minus groups returned by `OCP\Settings\IManager`/delegation records (`admin_delegation` table via `OCA\Settings\Service\AuthorizedGroupService`). If creator is a team lead (not admin/offboarding admin/HR), intersect with `ISubAdmin::getSubAdminsGroups($creator)`. Memberships of leaver unchanged.
- **Rationale**: Exactly FR-023–026; reuses existing delegation service.
- **Alternatives**: Copy everything (privilege escalation; rejected per spec).

## R9 – Permissions
- **Decision**: `PlanPermissionService` centralises: instance admin → allow; offboarding admin (member of group delegated the Offboarding section; resolved via `AuthorizedGroupService`) → allow; delegated user admin (`IManager::isDelegatedAdmin` style check on user-management section) for non-admin leavers; team lead → `ISubAdmin::isUserAccessible($creator, $leaver)` plus app config `team_leads_can_start` (default `yes`). Visibility (FR-007) uses the same service. Check runs first in each entry point.
- **Rationale**: "Same rule as disabling the account" is exactly `isUserAccessible`.

## R10 – Report and PDF
- **Decision**: `ReportService` builds a structured report (JSON stored in `offboarding_reports`; personal folders as count+size only), sends in-app notification and `IMailer` email, and serves `GET …/report.pdf`. PDF is produced with a library already present in `3rdparty` if available (to be confirmed at task time); otherwise a print-styled HTML download is the fallback, noted in tasks. No new dependency is added without verifying it on Packagist.
- **Alternatives**: Adding a new PDF dependency (supply-chain and review cost).

## R11 – HR endpoint and signatures
- **Decision**: Public route `POST /apps/offboarding/hr/{connectorToken}/events` (`#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit]`), body capped (e.g. 64 KB). Signature = HMAC-SHA256 over `timestamp + "." + rawBody` with the connector secret (timestamp in the signed material prevents replay with altered timestamp, FR-034), headers `X-Offboarding-Timestamp`, `X-Offboarding-Signature`; compared with `hash_equals`; max skew 5 min. Secret generated with `ISecureRandom`, stored via `ICrypto::encrypt`, displayed once. Connector address token is a random, unguessable id separate from the secret. Failure responses are uniform and never reveal account existence.
- **Rationale**: Meets FR-028–037 with core primitives. A Setup-state connector accepts unsigned events but marks `signature_valid=false`; resulting plans are created in `scheduled` held state (FR-040) with no preview/notifications other than to admins.
- **Alternatives**: Reusing `OCP\Security\Signature` (HTTP-signature for federation, wrong shape for vendor integrations).

## R12 – Callbacks and polling
- **Decision**: `CallbackDispatcher` queues a callback per status change; `CallbackRetryJob` (TimedJob 1 min) delivers using `IClientService` with `nextcloud.allow_local_address` enabled only when host ∈ connector allowed-hosts; `CallbackHostPolicy` validates per-event URL host against the list (default callback host implicit), limits redirects (≤3) and rechecks the host on every hop. Backoff 1, 5, 15, 60 min then hourly for 24 h; last attempt saved with response truncated to 2 KB. Polling: `GET /apps/offboarding/hr/{connectorToken}/events/{eventId}` with the same signature scheme (timestamp + empty body).
- **Rationale**: FR-041–044 with SSRF mitigation reusing the HTTP client's local-address guard.

## R13 – Admin settings and delegation
- **Decision**: `Settings\Admin` implements `IDelegatedSettings`; section "Offboarding". Config keys in app config. Connectors/plan list via OCS endpoints guarded with `#[AuthorizedAdminSetting(settings: Admin::class)]`.
- **Rationale**: Same pattern as `files_external` and `federatedfilesharing`.

## R14 – Notifications, activity, audit, events
- **Decision**: Notifier (`INotifier`), Activity provider (leaver/successor streams), typed events in `OCP`-style `OCA\Offboarding\Events\Plan{Created,Updated,Cancelled}Event`, `CutoffStartedEvent`, `CutoffCompletedEvent` dispatched through `IEventDispatcher` (FR-048); `admin_audit` gets a listener writing entries (FR-049). Personal folder names never enter event payloads.
- **Alternatives**: Direct log lines only (no cross-app consumption).

## R15 – Scheduling and time zone
- **Decision**: Cutoff timestamp stored in UTC, computed from instance default timezone (`default_timezone` system config). Reminder job fires 3 days before.

## R16 – Telemetry (FR-052)
- **Decision**: Aggregated counters exposed through the existing opt-in usage-reporting mechanism if present on this branch; otherwise a `OCP\Support`-style provider is deferred to tasks with verification. No personal data.

- **Status (T088)**: No opt-in usage-reporting mechanism exists in `lib/public` on this branch (no telemetry or usage-report provider interface). FR-052 is deferred: no `TelemetryService` was added. The aggregates it needs (plans per month, share from HR, days between creation and cutoff, failures per step, successors who opened the preview) are derivable from `offboarding_plans` and `offboarding_steps`, so a provider can be added once such a mechanism lands.

## R17 – Frontend
- **Decision**: Vue 3 with `@nextcloud/vue`, entry points for "My offboarding", Start-offboarding Files action (`@nextcloud/files` context action visible on user lists in Settings > Accounts via script injection), admin settings, Files sidebar notes tab. L10n via `t()`.
