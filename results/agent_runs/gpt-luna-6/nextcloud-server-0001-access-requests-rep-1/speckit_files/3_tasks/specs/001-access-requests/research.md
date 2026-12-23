# Research: Access Requests for Files and Folders

Repository research used the existing Nextcloud 36 checkout. Read-only findings are linked by project-relative path so implementation can follow current APIs and conventions.

## Feature boundary and integration points

**Decision**: Implement the feature in the bundled `apps/files_sharing` app, with a narrow integration at the Files `/f/{fileid}` route and login redirect. Keep PHP controllers, persistence, Vue views, and background processing in the existing app structure.

**Rationale**: `apps/files_sharing/appinfo/routes.php` and `OCA\Files_Sharing\Controller\ShareController` own public share routes; `DefaultPublicShareTemplateProvider` wires public Files pages; `files_sharing/src/files-sidebar.ts` registers the sharing details tab; and `apps/files_sharing/lib/AppInfo/Application.php` registers notifications, listeners, and capabilities. `apps/files/Controller/ViewController.php` is the file-link resolution seam and core login already carries `redirect_url` through authentication.

**Alternatives considered**: A separate app/service would split feature state from the sharing UI and duplicate existing ordinary-share and public-page integrations. Putting the feature in `apps/files` would make sharing policy and email/federation share creation cross app boundaries unnecessarily.

## Ordinary share creation and permission checks

**Decision**: Create or upgrade shares only through `OCP\Share\IManager::newShare()`, `createShare()`, and `updateShare()`. Map requester category to `IShare::TYPE_USER`, `TYPE_EMAIL`, or `TYPE_REMOTE`; search for a matching existing share before creating one. Re-check item eligibility and current decider Share permission immediately before mutation.

**Rationale**: `apps/files_sharing/lib/Controller/ShareAPIController.php::createShare()` demonstrates the existing validation path and requester-specific share types. `lib/public/Share/IManager.php` is the public share manager contract. Using it preserves ordinary sharing policies and ensures the resulting share remains visible in the owner's ordinary share list. No request operation writes directly to share tables.

**Alternatives considered**: Writing share rows directly is rejected because it bypasses share-provider validation, policy, events, and recipient handling. A request-specific access grant is rejected because the spec requires ordinary shares.

## Request persistence and concurrency

**Decision**: Use feature-owned tables and a repository/service layer. Represent the pending request as a domain state separate from shares. Keep a nullable unique `active_key` only while a request is pending; clear it on terminal transition. A repeat submission by the same requester for the same item updates the existing pending request in place, invalidates prior capabilities/notifications, and starts a fresh review cycle. Serialize decisions with a database transaction and conditional `pending` state update; only the winner may create a share. Create/update the ordinary share before committing the request outcome, disable provider share-mail when possible, then send the request-specific outcome mail after commit.

**Rationale**: Existing `apps/files_sharing/lib/Migration/Version33000Date20260306120000.php` uses `SimpleMigrationStep` and `ISchemaWrapper`; `apps/files_sharing/lib/ExpireSharesJob.php` shows existing time-based share lifecycle processing. A unique nullable key makes the one-pending-request rule enforceable across concurrent submissions without database-specific partial indexes. A conditional status update and transaction provide first-decision-wins behavior. Deferring request outcome mail until after the ordinary share is committed avoids sending a link for a share that later rolls back.

**Alternatives considered**: Reusing the share table would falsely represent a request as a grant. Keeping all requesters' pending rows and checking only in application code risks duplicate pending rows under concurrency. A new submission history row is not needed by the request page; the audit log records the replacement event.

## Public request/status access and email decisions

**Decision**: The item-link request entry point accepts the file ID from `/f/{fileid}` only to resolve an eligible target and return the limited card plus an opaque item-target capability. It uses public brute-force protection and does not treat the file ID as authority to submit or decide a request. Subsequent guest submission, status, withdrawal, and decision operations require opaque, purpose-bound capabilities with cryptographically random secrets; store only token hashes, bind each token to a target/request and purpose, and expire/revoke them when state changes. Guest responses expose only the item fields required by FR-002. A GET from an email decision link renders a confirmation form; only a POST can apply the decision, and that POST consumes the capability atomically.

**Rationale**: Existing public pages use `#[PublicPage]`, guest `TemplateResponse`, and carefully scoped routes (see `apps/files_sharing/lib/Controller/ShareController.php` and `appinfo/routes.php`). `OCP\AppFramework\Http\Attribute\BruteForceProtection` and response throttling are established for public endpoints. The target route exposes only the metadata the spec expressly requires, and subsequent actions are authorized by an unguessable capability rather than the ID. POST-only decisions avoid mail link scanners making an irreversible decision merely by fetching a link. Hashed purpose-bound capabilities avoid exposing request IDs or reusing one secret as both status and decider authority. Public capability pages must set no-store/no-referrer headers, avoid third-party resources, and redact secrets from application logs.

**Alternatives considered**: Numeric request IDs are guessable and do not authorize mutations. Session login is incompatible with status and email-decision requirements. Applying a decision on GET is rejected due to automated link scanners. A bare file ID is not accepted as authority for submission, status, withdrawal, or decision.

**Requester email decision**: Use the local account's configured email address for the mandatory status confirmation; if it is missing, require the user to add one before submitting. For a federated requester, derive the mail destination from the normalized Federated Cloud ID after validation. This keeps the single-step identity form in the spec and provides the required email status link.

## Public request rate limiting

**Decision**: Enforce 20 accepted public submissions per source IP per UTC hour using an atomic app-owned counter keyed by an HMAC of the normalized remote address and hour. Resolve the client address through Nextcloud's request/proxy configuration; do not trust an arbitrary forwarding header. Return a retry time when the limit is reached and keep IP material out of logs and audit events.

**Rationale**: Existing `BruteForceProtection` is useful defense-in-depth but does not encode the specification's exact quota. An HMAC hourly key enables exact per-hour enforcement without storing raw IP addresses. The server's configured proxy handling is the source of client address truth.

**Alternatives considered**: A generic brute-force action alone does not guarantee 20 per hour. Persisting the plain IP is unnecessary personal data. Process-local counters are not correct across multiple workers or nodes.

## Decider notifications, email, Activity, and audit

**Decision**: Register a feature notifier through `IRegistrationContext::registerNotifierService()`; create and dismiss request notifications through `OCP\Notification\IManager`; send email through `OCP\Mail\IMailer`; publish Activity through `OCP\Activity\IManager`; and dispatch structured `CriticalActionPerformedEvent` events for the admin audit trail. Snapshot notified deciders for status display, but recalculate direct/group Share eligibility at decision time. Use `OCP\User\IAvailabilityCoordinator` to detect whether the owner is currently out of office and include the last modifier as specified. Treat the last modifier as a request-scoped delegated decider only while the owner remains out of office and that user remains the item's last modifier; every share still passes `IManager` and ordinary sharing policy.

**Rationale**: `apps/files_sharing/lib/Notification/Listener.php` and `Notifier.php` demonstrate notification lifecycle patterns; `apps/sharebymail/lib/ShareByMailProvider.php` demonstrates email templates; `apps/comments/lib/Activity/Listener.php` demonstrates `generateEvent()` and `publish()`; `apps/federation/lib/TrustedServers.php` demonstrates the audit event; and `lib/public/User/IAvailabilityCoordinator.php` exposes the active out-of-office state. The admin audit integration listens to this event type in `apps/admin_audit/lib/AppInfo/Application.php`.

**Alternatives considered**: A feature-only inbox conflicts with the spec and duplicates notifications. Storing only deciders' current permissions would make the status page unable to show who was notified. Treating the creation-time snapshot as continuing authorization would allow stale permissions. Giving the last modifier a general Share permission is broader than the request-scoped delegation described above and is rejected.

## Folder automatic rules

**Decision**: Store active group and normalized email-domain rules in a separate folder-rule table. On request, inspect the item's eligible ancestor folders, match current group membership or the case-insensitive email domain, and create a View-only ordinary share through the share manager. Record rule ID and creator in the request decision fields and audit/Activity events. Revalidate ordinary share policy exactly as for manual approval.

**Rationale**: Folder rules have independent ownership/removal semantics and apply to descendants, whereas shares remain governed by normal permission policy. The specification explicitly limits automatic grants to View.

**Alternatives considered**: Making rules into ordinary shares would grant access before a matching request. Matching only the item's parent would fail the stated ancestor-folder behavior. Caching group membership could apply stale rules.

## Expiry and terminal state delivery

**Decision**: Add a registered `TimedJob` using bounded batches. It atomically transitions due pending requests to expired and then sends requester email, Activity, audit, and notification dismissal idempotently. Store the configured expiry as 1–90 days (default 30) and calculate each request's absolute `expires_at` at creation/replacement.

**Rationale**: Existing jobs are registered under `<background-jobs>` in `apps/files_sharing/appinfo/info.xml`; `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php` is another timed expiry example. Persisting `expires_at` preserves the request's deadline if the administrator later changes the setting.

**Alternatives considered**: Expiring requests during page reads leaves dormant requests pending indefinitely. Recomputing deadlines from the current admin setting would silently change already submitted requests.

## Private-network federated identity verification

**Decision**: Use the existing Federated Cloud ID normalization and federation/OCM discovery mechanisms, but add an access-request-specific verifier policy for private targets. Permit a private-network destination only when its exact normalized host is explicitly allowed by the feature's administrator configuration; resolve and pin the address for the verification attempt, restrict the request to the expected identity-verification endpoint, reject redirects, apply strict timeouts, and never change the instance-wide remote-connection setting. Store no verification secret in the request record or logs.

**Rationale**: The repository's federation stack is in `apps/federatedfilesharing` and `apps/federation`; the requirement needs reachable private Nextcloud addresses without globally relaxing remote-connection checks. A scoped host allowlist and pinned, endpoint-limited verification permit internal federation while reducing arbitrary outbound access. The setting should be included in the access-request admin panel as a narrow allowlist, with no entry allowing private targets by default.

**Alternatives considered**: Enabling the global local-remote-server override is explicitly rejected. Blindly allowing every private address from public submissions creates an SSRF path. Treating an unverified Federated Cloud ID as verified would not satisfy the identity requirement. This design needs security review before implementation because it introduces an outbound network path.

## Administration and opt-in metrics

**Decision**: Add app config-backed settings for master enablement, local/email/federated requester categories, automatic rules, expiry, and the scoped private federation host allowlist. Expose settings in the existing admin settings framework. Add aggregate OpenMetrics counters/histograms for requester category, decision duration, email decisions, automatic approval, and item-link not-found events; emit only when opt-in measurement is enabled and use no user, item, email, domain, or IP labels.

**Rationale**: `apps/encryption/lib/Settings/Admin.php` and `apps/federatedfilesharing/lib/Settings/Admin.php` demonstrate admin settings patterns. Existing aggregate exporter examples are `apps/files_sharing/lib/OpenMetrics/SharesCountMetric.php` and `apps/comments/lib/OpenMetrics/CommentsCountMetric.php`. App config and the requested opt-in flag allow deployment-level control.

**Alternatives considered**: Reusing ordinary share settings as a proxy would not express access-request categories or expiry. Per-request analytics would add personal data and is unnecessary for the requested measurements.
