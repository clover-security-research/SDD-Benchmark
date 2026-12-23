# Research: Offboarding and Handover

## Decisions

### App boundary and persistence

**Decision**: Implement the workflow as a dedicated bundled app at `apps/offboarding`. Keep plan, personal designation, note, connector, event, callback-attempt, cutoff-step, and report metadata in app-owned tables using app migrations, entities, and mappers.

**Rationale**: `apps/user_status` demonstrates the bundled-app layout, `IBootstrap` registration, app-owned DB entities, and migrations. `apps/files_reminders` demonstrates persisted notification work. A separate app gives the feature a focused API and authorization boundary without overloading `provisioning_api` or moving unrelated file logic into core.

**Alternatives considered**: Implement the whole feature in `apps/settings` or `apps/provisioning_api`; rejected because the work owns a durable domain workflow, inbound HR API, scheduled execution, and user-facing preparation UI. Implement everything in core; rejected because app-level behavior and schema fit existing bundled-app patterns.

### Plan uniqueness and state transitions

**Decision**: Enforce one open plan per leaver with a nullable unique open-plan key on the plan table, populated with the leaver ID while the plan is in an open state and cleared on terminal states. Creation/update runs in a transaction and reloads the winner after a uniqueness conflict. Use explicit state transitions among scheduled, in handover, executing, completed, cancelled, and failed.

**Rationale**: The database must guard concurrent API and HR event submissions across supported database engines. App-level prechecks alone cannot guarantee FR-003. Keeping transition rules in one plan service makes manual and HR flows share validation and timing behavior.

**Alternatives considered**: Pre-query then insert only; rejected because concurrent submissions can create duplicates. A partial unique index; rejected because availability and syntax differ across supported database engines.

### Cutoff, reminders, and callback work

**Decision**: Persist each ordered cutoff step and its attempts/results, and use a `TimedJob` dispatcher to enqueue bounded `QueuedJob` work for due cutoffs, reminders, and callbacks. Persist per-item outcomes for long file, share, and group work. Retry a failed step only after reconciliation through the step adapter's idempotency key; never rerun completed prior steps.

**Rationale**: Existing Nextcloud `IJobList`, `TimedJob`, and `QueuedJob` patterns support background execution. `apps/files/lib/Service/OwnershipTransferService.php` performs transfer work synchronously and is not a resumable workflow, so the app must own orchestration and progress. Callback attempts need their own timestamps, response status, capped excerpt, and retry schedule.

**Alternatives considered**: Execute all cutoff work in the plan HTTP request; rejected because file operations and remote callbacks can be slow or fail mid-flight. Rely on the generic job queue alone for recovery; rejected because it does not record business-step completion or ensure idempotent resume.

### File operations and preview integration

**Decision**: Use public Files APIs and focused adapters. Reuse `OwnershipTransferService` only for operations whose behavior meets the feature semantics; coordinate extensions in `apps/files`, `apps/files_sharing`, `apps/files_trashbin`, `apps/files_versions`, and `apps/dav` for a live read-only preview and source-item sharing. Never manipulate file-cache or share tables directly.

**Rationale**: The ownership transfer service already handles much of file/share transfer, but its operation is synchronous and does not model personal-item exclusions or resumable steps. Repository research found no single existing API that exposes a current read-only tree plus deleted items and versions to all Files clients and WebDAV. This is the primary design risk and needs a maintainer-approved extension point.

**Alternatives considered**: Build a second file system or grant successor ordinary source access; rejected because either duplicates Nextcloud file semantics or violates read-only access. Use a static copy at plan creation; rejected because the spec requires current files and deleted/version state.

### Account, group, remote wipe, and out-of-office work

**Decision**: Disable accounts through `IUser::setEnabled(false)`, invalidate all user tokens through `OCP\Authentication\Token\IProvider`, request wipe through the existing `OC\Authentication\Token\RemoteWipe`, and use `IGroup`/`ISubAdmin` APIs for group and group-administrator changes. Extend the DAV absence storage/service to represent an indefinite interval and use that service with the configured message template. The current `AbsenceService::createOrUpdateAbsence` requires a concrete last day, so it cannot directly satisfy the no-end-date requirement.

**Rationale**: These existing APIs preserve Nextcloud's account, token, remote-wipe, group, and absence semantics. The account-disable path alone does not express all immediate revocation requirements, so token invalidation and remote-wipe marking are separate recorded steps. The DAV absence model currently requires a last day; add an explicit indefinite state and ensure its event consumers do not enqueue an end event. Leave the disabled leaver's group memberships intact and omit instance-admin membership from transfer.

**Alternatives considered**: Direct SQL or user backend edits; rejected because they bypass service events and backend rules. Reuse the logged-in-user OOO controller for the leaver; rejected because it acts on the current session user, whereas cutoff must update a different account through the service layer. Store a far-future last day as a substitute for an indefinite absence; rejected because it creates a preset end date and eventual expiry.

### Authorization and team lead scope

**Decision**: Centralize checks in an `OffboardingAuthorizer`. Instance admins and configured delegated offboarding administrators have global access. Team-lead authority maps to Nextcloud sub-admin authority over a group the leaver belongs to; the administrator setting controls whether this role can initiate plans, defaulting to enabled. A plan's leaver, successor, creator, eligible team leads, and administrators are the only viewers. Only the leaver can see personal paths and contents.

**Rationale**: Existing sub-admin/group APIs provide a server-side authority model and avoid trusting UI state. The spec explicitly lists viewer roles and private personal items.

**Alternatives considered**: Trust arbitrary client-supplied team-lead or viewer lists; rejected because it would permit privilege escalation. Treat any member of the leaver's group as a team lead; rejected because membership does not convey management authority.

### HR webhook security and idempotency

**Decision**: Expose a public POST event route keyed by connector ID. In setup state accept unsigned events for mapping tests, but only a valid signed event with a timestamp no more than five minutes old moves the connector to live. Use HMAC-SHA256 over `timestamp + "." + raw request body`, a constant-time signature comparison, and a timestamp/signature header pair. Persist `(connector_id, event_id)` uniquely in the same transaction as plan effects. Encrypt connector secrets at rest, show each generated secret only at creation/rotation, and require signatures in live state. Repeated event IDs return the original acknowledgement without repeating effects.

**Rationale**: The repository has outbound webhook and federation-signature patterns, but neither is this connector-secret HR contract. `hash_hmac`, `hash_equals`, an injected clock, raw-body verification, and transaction-level idempotency directly meet the spec's timestamp and replay requirements.

**Alternatives considered**: Accept unsigned live requests; rejected because account changes are privileged. Use a shared federation signature abstraction without connector-secret semantics; rejected because it does not meet the signed HR event requirement. Deduplicate only in application memory; rejected because retries and concurrent deliveries cross requests/workers.

### Callback and event log handling

**Decision**: Deliver callbacks asynchronously with Nextcloud's `IClientService`, persisted attempts, bounded exponential backoff ending at 24 hours, and a maximum 2 KiB stored response excerpt. Keep at most the latest 500 event records exposed for each connector. Apply an administrator-managed callback host allowlist to both default and per-event callback addresses, use HTTPS, disable redirects, and limit response size/time to prevent the callback feature becoming an SSRF or resource-exhaustion path.

**Rationale**: `apps/webhook_listeners` and `apps/lookup_server_connector` show HTTP-client and retry patterns, but the feature needs durable delivery history and safer response retention. Per-event callback precedence is preserved within the configured host policy.

**Alternatives considered**: Send callbacks inline; rejected because remote latency would hold HR requests/cutoff work open. Store full response bodies indefinitely; rejected because responses can contain sensitive information and exceed the specified excerpt.

### Notifications, archives, and PDF

**Decision**: Use `OCP\Notification\IManager` and `IMailer` templates for in-app and email updates. Use `ZipResponse` for a single personal-item archive after service-level ownership and pre-cutoff checks. Render a report DTO into PDF behind an app service adapter using `dompdf/dompdf`; lock an appropriate compatible version and review license and dependencies before adding it.

**Rationale**: Existing notification and mail APIs cover notices; `ZipResponse` streams archives. No shared HTML-to-PDF service or PDF generation dependency was found in the checked-in composer manifests, while the requirement explicitly calls for a PDF. Packagist confirms `dompdf/dompdf` is a PHP HTML-to-PDF package whose declared PHP range includes PHP 8.3; the concrete locked version and dependency review remain an implementation prerequisite.

**Alternatives considered**: Treat the PDF as a print-only browser view; rejected because the spec calls for a PDF report to be available. Add an unverified PDF package; rejected by repository contribution rules. A server-side renderer adapter keeps report generation isolated if dependency review requires a different approved implementation.

### Settings and audit

**Decision**: Implement administrator UI with the app's `ISettings` and `IInitialState` pattern, persist settings in `IAppConfig`, and audit each plan mutation, cutoff step, retry, and connector lifecycle/security change via typed critical-action audit events and stable admin-audit operation names.

**Rationale**: `apps/updatenotification` and `apps/settings` show admin settings patterns; `apps/admin_audit` and settings controllers show typed audit events and operation IDs. Event-based audit integrates with existing sinks rather than introducing another log store.

**Alternatives considered**: Log only to a feature-specific text file; rejected because it would not appear in the administrative audit log or consistently identify actors/connectors.

## Repository references examined

- `apps/user_status/lib/AppInfo/Application.php`, `apps/user_status/lib/Db/UserStatus.php`, `apps/user_status/lib/Migration/Version0001Date20200602134824.php`: app bootstrap and DB schema patterns.
- `apps/files/lib/Service/OwnershipTransferService.php`: existing transfer/share service and its synchronous scope.
- `lib/private/User/User.php`, `lib/public/Authentication/Token/IProvider.php`, `lib/private/Authentication/Token/RemoteWipe.php`: disable, token invalidation, and device-wipe APIs.
- `apps/provisioning_api/lib/Controller/UsersController.php`: user enablement, remote wipe, sub-admin and admin group behavior.
- `apps/dav/lib/Service/AbsenceService.php`, `apps/dav/lib/Controller/OutOfOfficeController.php`: out-of-office service boundary and logged-in-user controller limitation.
- `apps/webhook_listeners/lib/Controller/WebhooksController.php`, `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php`, `apps/lookup_server_connector/lib/BackgroundJobs/RetryJob.php`: API, HTTP client, and retry patterns.
- `apps/files_reminders/lib/BackgroundJob/ScheduledNotifications.php`, `apps/files_reminders/lib/Service/ReminderService.php`: scheduled work and notification manager.
- `apps/admin_audit/lib/Operation.php`, `apps/admin_audit/lib/IAuditLogger.php`: administrative audit operation conventions.
- `apps/updatenotification/lib/Settings/Admin.php`: admin settings UI pattern.
