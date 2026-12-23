# Research: Access Requests for Files and Folders

Research used the current Nextcloud 36 server checkout and the feature specification. No dependencies or external packages are proposed.

## Decisions

### Keep the feature in `files_sharing`

**Decision**: Implement the request domain, persistence, routes, UI, expiry job, activity, and decider notifications in the bundled `apps/files_sharing` app. Integrate the inaccessible `/f/{fileId}` journey through `apps/files/lib/Controller/ViewController.php` and the sign-in redirect through `core/Controller/LoginController.php`. Extend the existing admin sharing settings and have `admin_audit` consume typed request events.

**Rationale**: `files_sharing` already owns `appinfo/routes.php`, public share controllers, share-related migrations, a timed expiry job, notification preparation, activity providers, Vue sharing surfaces, and corresponding tests. The item-link journey begins in Files and login, while the administrative controls and audit log already belong to their respective apps.

**Alternatives considered**: A new app would split a lifecycle tightly coupled to share creation and existing Files UI. Putting request records in core `share` rows would conflate a request with an actual granted share and bypass the public share interface. Neither fits the current architecture.

### Use platform share APIs and permission checks

**Decision**: Create, upgrade, and revoke resulting access with `OCP\Share\IManager` and `IShare`. Resolve the item and validate its owner, storage kind, and permissions before any mutation. Re-evaluate a decider's current `Constants::PERMISSION_SHARE` access on each decision. Commit the first valid decision with a conditional state transition inside a database transaction.

**Rationale**: `apps/files_sharing/lib/Controller/ShareAPIController.php` demonstrates share creation and update through the public share manager, including permission and policy validation. `lib/public/Share/IManager.php` and `IShare.php` define the provider-neutral interface. A conditional update makes simultaneous approvals/declines single-winner; permission checks prevent a stale notification from authorizing a former decider.

**Alternatives considered**: Direct SQL writes to the core `share` table would skip provider behavior and existing share policies. Treating notification delivery as authorization would allow stale deciders to act. Both are rejected.

### Persist requests, deciders, rules, and events separately

**Decision**: Add `files_sharing` migrations and app-owned request, notified-decider, folder-rule, and lifecycle-event records. Enforce one pending request per `(item, requester identity)` with a unique active key that is populated only while pending. When a new request replaces an older pending one, close the old request as withdrawn with a `replaced` reason, dismiss its pending notifications, and retain the lifecycle event.

**Rationale**: Existing migrations use the app migration structure under `apps/files_sharing/lib/Migration`; request state is not an ordinary share. An app-owned event history can support a request timeline and provide stable inputs to both user-facing activity and admin audit. An indexed/unique active key protects the invariant under concurrent submissions.

**Alternatives considered**: A single mutable request row cannot retain replacement and decision history. Relying on activity or notification rows as the system of record would not provide durable lifecycle state or transactional uniqueness.

### Reuse existing notification, email, activity, and audit mechanisms

**Decision**: Use `OCP\Notification\IManager` plus a registered `files_sharing` notifier for in-product decider/requester notifications; use Nextcloud's mail APIs for confirmations, outcomes, and decision messages; publish request activity through a new activity provider; dispatch typed lifecycle events for `admin_audit` to record.

**Rationale**: Existing patterns are in `apps/files_sharing/lib/Notification/Notifier.php`, `lib/Activity/Providers/`, `apps/files_sharing/lib/SharesReminderJob.php`, and `apps/admin_audit/lib/Listener/SharingEventListener.php`. Activity is user-facing and does not alone satisfy the spec's administrative audit requirement, so the event history and audit consumer remain distinct.

**Alternatives considered**: A feature-specific email/notification framework would duplicate Nextcloud localization and delivery APIs. Writing only activity entries would not produce the required admin audit record.

### Query out-of-office state through the public availability API

**Decision**: Inject `OCP\User\IAvailabilityCoordinator` and include the last identifiable item modifier among deciders only when `getCurrentOutOfOfficeData()` returns a current record for which `isInEffect()` is true.

**Rationale**: The public API is declared in `lib/public/User/IAvailabilityCoordinator.php` and implemented by `lib/private/User/AvailabilityCoordinator.php`. It avoids parsing status text or duplicating availability rules.

**Alternatives considered**: Looking for the `out-of-office` presence status in `apps/user_status` is insufficient because status presence and an active out-of-office period are distinct; inferencing from profile text is not reliable.

### Scope public access to the item card and bearer-token actions

**Decision**: Add token-scoped guest routes for the one-step request form, status page, and email decision confirmation. Store hashes of generated status and decider-action tokens; check the corresponding request state and current decider eligibility on every mutation. Render the item card through file/node/preview APIs and return an icon if preview generation is unavailable. Do not expose file contents. Guest mutations use POST; GET renders the confirmation only.

**Rationale**: Existing public endpoints are registered in `apps/files_sharing/appinfo/routes.php`; public controllers such as `ShareController` and `PublicPreviewController` use framework public-page protections. A bearer token is necessary for an unauthenticated status page and for the required no-sign-in email action, while hashing reduces damage from database disclosure. GET-only decision links can be followed by mail scanners, so a separate confirmation and POST is safer.

**Alternatives considered**: Requiring sign-in for status or email decisions contradicts the feature scenarios. A raw stored token increases exposure; making GET mutate state risks unintended action by link scanners.

### Apply the exact anonymous submission limit at the endpoint

**Decision**: Put `#[OCP\AppFramework\Http\Attribute\AnonRateLimit(limit: 20, period: 3600)]` on the public request-submission action, and keep existing share and abuse-policy validation in the request service.

**Rationale**: `lib/public/AppFramework/Http/Attribute/AnonRateLimit.php` and `lib/private/AppFramework/Middleware/Security/RateLimitingMiddleware.php` provide an exact anonymous limit annotation for controller methods. This directly expresses the spec's 20 submissions per source address per hour.

**Alternatives considered**: Brute-force progressive delays do not express a fixed hourly maximum. A custom counter would duplicate the framework limiter.

### Store admin controls in existing sharing settings

**Decision**: Extend the existing administrator sharing settings surface in `apps/settings/lib/Settings/Admin/Sharing.php` and its Vue/TypeScript assets. Persist values via the existing Nextcloud app-config APIs. Keep the master setting on by default, external-request defaults aligned with current external share settings, auto-approval enabled by default, and expiry set to 30 days with validation from 1 to 90.

**Rationale**: The current sharing policy controls are already presented in Settings' Sharing section and supplied to its frontend as initial state. Centralizing related policy choices makes admin behavior discoverable and avoids an unrelated settings page.

**Alternatives considered**: A new admin section adds navigation and duplicates related sharing controls. Per-user settings would be incorrect for instance policy.

### Support local, email, and federated ordinary shares; reject unsupported storage

**Decision**: Map local requesters to user shares, external email requesters to email shares, and federated requesters to remote shares through existing share providers. For upgrades, update the existing share. Reject group-folder and external-storage items before request creation, with the administrator guidance message. Apply existing sharing policies at approval time, including password and expiration requirements.

**Rationale**: `IShare` defines user, email, and remote share types and `ShareAPIController` already routes ordinary share creation through providers. The specification explicitly excludes group folders and external storage.

**Alternatives considered**: Granting a link share to an external requester would not provide the identity-bound access required by the feature. Supporting unsupported storage would silently widen the specified release scope.

## Resolved Implementation Unknowns

- **Expiry**: A timed job in `apps/files_sharing` expires pending requests, writes an event, dismisses pending decider notifications, and emails the requester. It uses the configured 1–90 day expiry value, default 30.
- **Request transitions**: `pending` may transition once to `approved`, `declined`, `withdrawn`, or `expired`. Replacement closes the prior request as `withdrawn` with reason `replaced`; later decisions fail without changing state.
- **Permission mapping**: Map View/Edit/Edit & share to the native permission bits for the actual node type. Files use READ; READ+UPDATE; and READ+UPDATE+SHARE. Folders use the platform's valid read/write directory permission combination, adding SHARE for Edit & share. Never grant more than requested, and accept only requested or lower access.
- **Auto-approval**: Match group rules against current local group membership and domain rules against normalized email domains. Check folder ancestors so the rule applies to descendants. Auto-approval grants View only and still passes through the normal share manager and policy checks.
- **Metadata**: Build the common item card from item name/type, owner profile, owner-relative path, size, mtime, and preview or type icon. Do not expose child listings, file contents, or arbitrary storage metadata.
- **Missing item**: Resolve the node at page load and again before submission/decision. Treat deleted/trash items as unavailable and never create a share for them.
- **Configuration source**: Read existing sharing settings for whether email and server-to-server sharing are allowed; the feature-specific admin controls cannot widen those existing policies.

No research unknown remains unresolved. The spec supplies no numeric performance SLO or data-retention interval; retain lifecycle/audit records under the repository's normal instance database and audit-log retention behavior.
