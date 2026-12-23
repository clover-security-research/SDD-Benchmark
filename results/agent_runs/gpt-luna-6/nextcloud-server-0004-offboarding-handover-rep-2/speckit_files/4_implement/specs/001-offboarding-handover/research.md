# Research: Offboarding and Handover

## Application boundary

**Decision**: Put lifecycle orchestration, its database records, administration UI, signed HR API, notifications, and reporting in a new bundled `apps/offboarding` app. Add narrow integration seams to Files and DAV when their current app APIs cannot implement the required behavior.

**Rationale**: The server uses bundled apps with `appinfo/`, `lib/`, `src/`, `tests/`, and per-app OpenAPI contracts. `apps/webhook_listeners` demonstrates app-scoped controllers, database entities/mappers, migrations, jobs, and OCS routes. Keeping plan state in one app allows permission checks, state transitions, and audit/report assembly to be tested together. Files and DAV should retain ownership of their data and behaviors.

**Alternatives considered**: Put everything in `apps/files` (mixes account/HR administration into Files); extend only `provisioning_api` (does not own Files preview and lifecycle); create a new server core subsystem (broader public API and maintenance surface than this feature requires).

**Repository references**: `apps/webhook_listeners/appinfo/info.xml`, `apps/webhook_listeners/lib/Controller/WebhooksController.php`, `apps/webhook_listeners/lib/Db/WebhookListener.php`, `apps/webhook_listeners/lib/Migration/Version1500Date20251007130000.php`.

## Runtime and framework

**Decision**: Use PHP 8.3 and Nextcloud AppFramework/OCP APIs for server behavior, PHP entities/mappers and migrations for persistence, app-scoped PHPUnit coverage, and Vue 3/TypeScript for the UI.

**Rationale**: Root `composer.json` requires PHP `^8.3`; app examples in this checkout use AppFramework, typed OCS controllers, schema migrations, and Vue components. `apps/webhook_listeners` is a useful model for admin APIs, `apps/workflowengine` for app migration and job registration, and `apps/settings` for delegated admin patterns.

**Alternatives considered**: Add a separate service or framework (requires deployment and dependencies absent from this repository); implement the UI as legacy templates (does not match the current app UI conventions).

## Authorization and account lifecycle

**Decision**: Centralize scope checks in an offboarding permission service and call it from every controller and cutoff action before mutation. Reuse `IUser::setEnabled(false)`, Settings authorized-group delegation, group/subadmin scope APIs, and existing remote-wipe support. Add explicit integrations for session, app-password, remembered-login, and token revocation; do not assume disabling a user revokes every credential in the requirement.

**Rationale**: `core/Command/User/Disable.php` uses `IUser::setEnabled(false)`. Provisioning API uses `IGroupManager`, subadmin accessibility checks, and `OC\Authentication\Token\RemoteWipe::markAllTokensForWipe()`. Settings has an authorized-group service and `#[AuthorizedAdminSetting]` route pattern. The active-session and token stores have separate semantics, so each must be verified and covered.

**Alternatives considered**: UI-only permission checks (not an access-control boundary); direct writes to token/session tables (bypasses core behavior and audit events); relying on disabled status alone (does not establish all required revocation behavior).

**Repository references**: `core/Command/User/Disable.php`, `apps/provisioning_api/lib/Controller/UsersController.php`, `lib/private/Authentication/Token/RemoteWipe.php`, `lib/private/User/Session.php`, `apps/settings/lib/Service/AuthorizedGroupService.php`.

## Cutoff scheduling and recovery

**Decision**: Persist plan state and each ordered cutoff step. Use Nextcloud background jobs for due-plan execution, reminders, and callback retries. Lock a plan transition while editing or executing; persist a step's running/result state and only advance after success. Retry resumes at the first failed step and requires idempotent step operations or a reconciliation check for ambiguous external effects.

**Rationale**: `OCP\BackgroundJob\IJobList` and the app `<background-jobs>` registration are established scheduling mechanisms. A persisted state machine survives request/process interruption and meets the required visible failure and resume behavior. The native Files ownership-transfer service performs a large operation as one call, can continue after some share restore errors, and does not expose per-step checkpoints.

**Alternatives considered**: A single long-running request (timeouts and no durable progress); one uncheckpointed cutoff job (cannot reliably resume without repeating completed operations); call the existing ownership transfer service as the entire cutoff (does not meet personal-folder filtering, all share policy, or per-step failure semantics).

**Repository references**: `apps/settings/lib/BackgroundJobs/VerifyUserData.php`, `apps/files/lib/Service/OwnershipTransferService.php`, `apps/files/lib/BackgroundJob/TransferOwnership.php`.

## Files, trash, versions, and shares

**Decision**: Use a Files mount/preview integration with read-only enforcement at the storage/node permission layer, and use supported Files, Trashbin, Versions, and share services for transfer and permanent deletion. Keep per-file or per-share progress under a plan step so the orchestration can report counts and retry safely. Do not manipulate subsystem tables directly.

**Rationale**: `OCP\Files\Config\IMountProvider` is a mount extension seam. Files ownership transfer has quota, encryption, mount setup, share collection/restoration, and incoming-share helpers but is monolithic and its behavior is broader than the HR requirements. Trash and version storage have their own APIs and backends; ordinary file deletion may enter trash and deleting a folder alone may leave versions. The full preview must also account for DAV and trash/version access paths.

**Alternatives considered**: A normal folder share (does not provide historical/deleted content and is not a live read-only preview); direct storage or database copying (bypasses storage backends, encryption, cache, and share behavior); use `OwnershipTransferService` without an adapter (does not provide ordered failure checkpoints, guaranteed per-share outcome, or marked-personal subtree rules).

**Repository references**: `apps/files/lib/Service/OwnershipTransferService.php`, `lib/public/Files/Config/IMountProvider.php`, `apps/files_trashbin/lib/Trash/ITrashManager.php`, `apps/files_versions/lib/Versions/IVersionManager.php`.

## Out-of-office integration

**Decision**: Add or expose a supported DAV service operation for the cutoff workflow to set an open-ended absence with the configured replacement user and message. Keep the feature's message template in offboarding settings and translate the handover into DAV's current absence representation.

**Rationale**: DAV already has `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` and records the replacement user and display name, but it requires a finite end date and is an app-internal class. Offboarding must avoid writing `dav_absence` directly and must agree with DAV maintainers on how open-ended status is represented.

**Alternatives considered**: Write to the DAV absence table (unsupported coupling); create an independent mail auto-reply mechanism (duplicates DAV behavior and does not meet the Nextcloud out-of-office contract).

**Repository references**: `apps/dav/lib/Service/AbsenceService.php`, `apps/dav/lib/Db/Absence.php`, `apps/dav/lib/Controller/OutOfOfficeController.php`.

## HR authentication, idempotency, and callbacks

**Decision**: Expose versioned connector event and polling endpoints. Use HMAC-SHA256 over the timestamp, uppercase method, exact path/query, and exact raw request body, with a five-minute timestamp window and constant-time signature comparison. Permit unsigned setup events as required, then switch the connector to live on its first valid signed event. Uniquely constrain `(connector_id, event_id)`; persist a payload digest so replays are acknowledged and same-ID/different-content requests are flagged for review. Encrypt connector secrets with `OCP\Security\ICrypto`.

**Rationale**: The spec requires a cryptographic signature, event-level idempotence, one-time secret display, and clear mismatch behavior. `apps/webhook_listeners/lib/Db/WebhookListener.php` demonstrates encrypted sensitive fields with `ICrypto`. Storing raw request bytes only for signature verification avoids alternate JSON encodings changing the signed meaning; store a sanitized/minimized event representation for the delivery log.

**Alternatives considered**: Basic auth or an unsigned connector ID (does not meet signature requirement); timestamp-only deduplication (does not protect event identity); reapplying repeated event identifiers (violates exactly-once effects); storing a plaintext secret or logging signatures and secrets (unnecessary exposure).

**Callback behavior**: Use Nextcloud's HTTP client and certificate bundle; accept only HTTPS callback URLs unless instance policy explicitly allows HTTP; validate DNS/IP destinations and redirects to prevent server-side request forgery. Persist each attempt, status code, and a response excerpt capped to 2 KiB. Retry at the specified delays and stop after 24 hours while leaving polling status available.

**Repository references**: `apps/webhook_listeners/lib/Db/WebhookListener.php`, `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php`, `apps/webhook_listeners/lib/Controller/WebhooksController.php`.

## Notifications, audit, and activity

**Decision**: Use `OCP\Notification\IManager` and an app notifier for in-app notices; use the configured Nextcloud mail service for email; emit `CriticalActionPerformedEvent` for security-sensitive lifecycle actions and persist a feature-specific append-only event/step history. Use Activity APIs only for the user-facing activity feed in addition to the audit history.

**Rationale**: Notifications, audit, and activity have distinct Nextcloud services and audiences. The audit event covers administrative accountability, while the app history provides exact step results, callback attempts, and report counts needed for retry and review.

**Alternatives considered**: Treat audit events as the full step store (audit is not the plan's mutable execution state); use activity feed as administrative audit (different retention and authorization needs); send email without in-app notifications (does not meet both channels).

## PDF handover report

**Decision**: Place PDF generation behind a small `ReportPdfRenderer` service and use Dompdf as the first candidate through app-scoped Composer dependencies, with remote resource loading disabled and a fixed local font/template set. Keep report data generation separate from rendering. Add dependency and license/security review to the design ticket before packaging it.

**Rationale**: The checkout has no general-purpose server-side PDF renderer. Packagist lists `dompdf/dompdf` v3.1.6 under LGPL-2.1 with PHP 8 support and required DOM/mbstring extensions, which are already required by the root project. Its own documentation warns about remote-resource access and rendering limits; the renderer should process only server-controlled HTML. A thin adapter keeps the reporting service testable and permits a maintainer-approved replacement.

**Alternatives considered**: Return HTML or CSV (fails the specified PDF download); require browser print-to-PDF (not a server-generated downloadable report); hand-build PDF syntax (unnecessary maintenance risk); use a new rendering dependency without dependency/license review.

**Registry reference**: [Packagist package metadata for dompdf/dompdf](https://packagist.org/packages/dompdf/dompdf).

## Time and date semantics

**Decision**: Persist the last-working-day date separately from the configured cutoff wall-clock time and interpret both in the instance time zone captured when the plan is created. Resolve the actual execution instant at save/update; an instance timezone change does not silently shift an existing plan. An authorized edit before cutoff uses the current instance timezone/default. Plans due today or earlier enter cutoff immediately. Use UTC instants for persisted job scheduling and retain the source timezone and wall time for display/audit. After cutoff begins, only an audited successor reassignment is allowed when a failed pre-transfer validation identifies that the selected successor has become disabled; date, cutoff, and cancellation remain locked.

**Rationale**: The spec explicitly defines instance timezone behavior and same-day/past immediate execution. Storing both wall-clock inputs and resolved UTC instants makes DST and audit behavior reviewable.

**Alternatives considered**: Use each user's timezone (conflicts with the spec); store only a local timestamp (ambiguous at DST transitions); use server process timezone (may differ from instance configuration).

## Opt-in aggregate telemetry

**Decision**: Derive the specified aggregate measures from plan and cutoff history only when the instance opts in to telemetry. Submit aggregate counts/durations/failure-step and preview-use values through the server's supported telemetry integration after maintainers identify the appropriate platform seam; do not add a separate collector or include user, connector, plan, or file identifiers.

**Rationale**: The requirement is for opt-in instance-level measures, not user-level analytics. No general `OCP\Telemetry` interface was found in the checked-out source, so the design ticket must confirm the supported telemetry contribution point before implementation.

**Alternatives considered**: Send events directly to a new external service (adds infrastructure and privacy scope); collect individual activity records without opt-in (contradicts the requirement); store telemetry separately from the plan/audit history (duplicates data without a known consumer).

## Architectural alignment before implementation

The feature is intentionally broad and current app-private APIs do not fully expose the required resumable transfer, trash/version preview, permanent deletion, and open-ended DAV absence operations. Before coding, get maintainers to approve the narrow Files and DAV integration interfaces, ownership-transfer semantics for federated/public/mail shares, and the selected PDF dependency. This is a design risk and sequencing requirement, not an unresolved Spec Kit clarification.


## Implementation decisions recorded for this worktree

No maintainer decision or design ticket was available in this implementation session. To proceed as requested, the following are provisional implementation choices and must not be read as maintainer approval:

- Preview and transfer remain behind app-owned service boundaries. The implementation uses core Files APIs where they provide the needed behavior and does not write Files, Trashbin, Versions, sharing, or DAV tables directly. Missing subsystem capabilities are reported as unsupported instead of emulated with direct storage access.
- Preview shares are ordinary successor-owned shares created through supported sharing APIs; when the native API cannot preserve a share across transfer, the operation reports the limitation rather than silently claiming continuity. Federated, public, and mail shares are not rewritten without an approved contract.
- The report renderer remains an adapter. No PDF package is added until dependency and license review is complete; the configured renderer can be injected by a supported package later.
- There is no general telemetry OCP interface in this checkout. Aggregate values remain local and opt-in until maintainers identify an official submission point; no external collector is introduced.
- DAV absence updates use the existing DAV service only behind a narrow adapter and do not write DAV storage directly. Open-ended absence support is not assumed until DAV exposes a supported API.
