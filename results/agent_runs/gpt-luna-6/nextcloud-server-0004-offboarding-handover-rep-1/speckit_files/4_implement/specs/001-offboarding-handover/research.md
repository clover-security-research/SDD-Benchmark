# Research: Offboarding and Handover

**Date**: 2026-12-22  
**Scope**: Resolve implementation choices against this Nextcloud Server checkout and the feature specification.

## Repository Baseline

- The server root requires PHP `^8.3` (`composer.json`); the checked-in app metadata targets Nextcloud 36. The existing frontend uses Vue 3 and TypeScript (`package.json`).
- Bundled apps own their routes, migrations, mappers, jobs, notifications, settings and tests under `apps/<app-id>`. `apps/files_reminders` is a compact reference for OCS endpoints, migrations, scheduled jobs and notifications. `apps/provisioning_api` demonstrates user/group APIs and delegated authorization patterns.
- `.specify/memory/constitution.md` is an unfilled template. It contributes no additional project-specific design gates; the repository `AGENTS.md` rules remain binding.

## Decisions

### 1. Implement as an app-owned workflow

**Decision**: Put plan state, HR connectors/events, handover notes, personal folder designations, step history, reports and app UI in a new bundled app at `apps/offboarding`. Use app schema migrations and query-builder mappers. Expose user/admin operations through authenticated OCS routes and use Nextcloud background jobs for due cutoffs and retries.

**Rationale**: This follows the existing app structure and gives the feature a clear owner for lifecycle, authorization, audit and persistence. It avoids adding unrelated feature state to settings, DAV or Files.

**Alternatives considered**: Put all workflow state in core; rejected because the feature is cohesive and app-shaped. Store feature state in user config or Files metadata; rejected because open-plan uniqueness, ordered progress, connector idempotency and callback retries need relational constraints and transactional updates.

### 2. Reuse server services through agreed boundaries

**Decision**: Use OCP user, group, share, database, notification and crypto APIs where available. Treat `OCA\Files\Service\OwnershipTransferService` and `OCA\DAV\Service\AbsenceService` as repository precedents, not stable public contracts. The design ticket must settle narrow integration APIs for ownership transfer, permanent personal-folder deletion and open-ended absence before implementation. Do not write directly to another app's tables.

**Rationale**: The existing ownership transfer service (`apps/files/lib/Service/OwnershipTransferService.php`) is substantial and handles mounts, shares, encryption readiness and transfer events, but is app-internal and its behavior does not cover every required share type or the required dated destination folder. DAV's `AbsenceService` already supports replacement identities and dispatches events, but its current data path requires a last day.

**Alternatives considered**: Call internal services or controllers directly; rejected as brittle coupling and, for controllers, incorrect auth/context. Reimplement file/share transfer in offboarding; rejected because it would bypass mature Files behavior and risk corrupting share semantics.

### 3. Persist cutoff as ordered, resumable steps

**Decision**: Store a fixed ordered step list for each plan and advance it in a queued background job. Claim due work with a lease/lock, persist per-step start/result/checkpoint, stop on first failure, and retry the failed step only. Each step must be idempotent or reconcile persisted markers with the underlying resource before repeating an effect. Use deterministic transfer destinations and operation identifiers.

**Rationale**: The spec requires retries without duplicate effects and forbids later work after a failure. A single long web request or an in-memory workflow cannot meet that contract for large accounts or process interruptions.

**Alternatives considered**: One atomic transaction for the entire cutoff; rejected because filesystem, group, notification and remote callback effects do not share a database transaction. Blindly rerun all steps; rejected because moving/deleting/sharing again can duplicate or destroy data.

**Initial ordered steps**: validate/preflight; disable account and revoke credentials/sessions; permanently remove marked personal content and versions; transfer remaining files; reconcile outgoing and incoming shares; transfer eligible group memberships and subadmin roles; set the open-ended out-of-office reply; finalize the report and notifications. Implementations may split a step into checkpointed batches, but the external order and stop-on-failure behavior stay stable.

### 4. Separate account disable, token revocation and device wipe

**Decision**: Treat account disable, authentication-token invalidation, remembered-login cleanup, and remote-wipe requests as distinct verified actions in the first cutoff step. Report each result independently; do not infer that disabling a user revokes every credential.

**Rationale**: `IUser::setEnabled(false)` is the account-disable primitive. Provisioning API's wipe path uses `OC\Authentication\Token\RemoteWipe::markAllTokensForWipe`, which requests a wipe that devices later poll for; it is not immediate erasure. The token provider exposes user token invalidation, while remembered-login cleanup currently appears in user-deletion cleanup. The behavior for disabled users must be verified explicitly.

**Alternatives considered**: Treat `setEnabled(false)` as sufficient; rejected because current code paths do not establish that all sessions, app passwords and remembered logins are invalidated.

### 5. Use core share/group APIs and report per-type outcomes

**Decision**: Use `OCP\Share\IManager`, `IShare`, `IGroup`, and `OCP\Group\ISubAdmin` operations rather than direct writes. Preserve supported share types through the Files transfer integration; record unsupported, invalid-recipient, expired-link or asynchronous federated outcomes as explicit report results. Exclude `admin` membership from transfer and keep the leaver's memberships. Keep share owners/initiators and recipients distinct when recreating a share.

**Rationale**: The existing transfer service has per-type behavior and already handles user, group, link, remote, room, email, circle and deck shares in some cases. Federated shares may require asynchronous requests; there is no safe assumption that every share can be recreated synchronously. Group membership and subadmin assignment have public interfaces.

**Alternatives considered**: Clone share rows or group membership rows; rejected because provider behavior, events and validation would be bypassed.

### 6. Use background jobs for all scheduled and retried work

**Decision**: Register jobs in `apps/offboarding/appinfo/info.xml`. Use a due-plan job for reminders and cutoff claims; use separate queued jobs for callback attempts and large-account batches. Persist callback attempt number, next-attempt time, HTTP outcome and final result; use increasing delays capped at 24 hours.

**Rationale**: This matches `TimedJob`/`QueuedJob` patterns in the repository and makes work survive web-worker restarts. The webhook response should acknowledge durable receipt, not wait for a complete transfer or outbound callback.

**Alternatives considered**: Process callbacks inline; rejected because HR availability must not determine whether plan changes are persisted and because retries need durable state.

### 7. Authorize in services, using the provisioning authority model

**Decision**: Centralize plan and connector authorization in app services and run checks before loading protected details or performing mutations. Reuse existing distinctions between instance administrators, delegated administrators and subadmins/team leads; resolve team-lead authority for the exact leaver at request time. Apply per-role field filtering so non-leavers see personal-folder count and size only.

**Rationale**: `apps/provisioning_api/lib/Controller/UsersController.php` is the closest existing example for instance/delegated/subadmin management. A visible UI or route restriction is not an authorization boundary.

**Alternatives considered**: UI-only filtering or a broad “logged in” permission; rejected because the spec requires strict non-disclosure and existing group-scoped authority.

### 8. Keep HR ingestion separate from OCS and make receipt idempotent

**Decision**: Use a dedicated raw-body webhook route. Verify timestamped HMAC-SHA256 over the canonical bytes `timestamp + "\n" + raw body`, compare signatures in constant time, reject timestamps outside the five-minute window, enforce JSON/content-size limits and connector state, then validate identity and event schema. Add a unique key on `(connector_id, event_id)` and persist the receipt before returning success. Resolve leaver/successor by normalized primary email only when exactly one account matches. Encrypt connector secrets with `OCP\Security\ICrypto`; show plaintext only during creation/rotation. Polling requests use the same connector authentication. Outbound callbacks must use HTTPS and configured egress/host restrictions, and include an event identifier so receivers can deduplicate.

**Rationale**: A public HR webhook has different authentication and CSRF requirements than a session-authenticated OCS route. Persist-before-acknowledgement gives duplicate deliveries a durable, idempotent result. URL restrictions avoid making a configurable callback an unrestricted server-side request.

**Alternatives considered**: Accept HR events on authenticated OCS routes; rejected because HR systems do not share Nextcloud sessions. Store connector secrets in plaintext; rejected because they authorize event creation and status polling. Resolve ambiguous primary-email matches by choosing the first result; rejected by FR-029.

### 9. Security decision: unsigned setup events

**Decision**: An unsigned event on a connector in `setup` may be parsed, identity-matched and shown as a non-mutating preview, but it MUST NOT create/update/cancel a plan or enqueue cutoff. The first correctly signed event transitions the connector to `live` and is processed normally. Pause blocks all new processing; deletion/rotation invalidate old credentials and outstanding authentication state.

**Rationale**: FR-031 currently says unsigned setup events are processed normally. Combined with same-day/past-dated plans entering cutoff immediately (FR-005), this allows an unauthenticated webhook request to disable an account and transfer or delete data. A preview-only setup path keeps setup usable while preventing a pre-authentication event from causing destructive changes.

**Alternatives considered**: Implement FR-031 literally; rejected because it creates a destructive unauthenticated endpoint. Require all setup events to be signed; safer but removes the spec's unsigned setup flow. The chosen behavior is the fail-closed compromise.

**Spec follow-up**: This is a deliberate discrepancy from FR-031 and its acceptance scenario. The design ticket should update the spec before task generation/implementation, or obtain an explicit security-approved alternative. Do not treat the current FR-031 wording as implementable unchanged.

### 10. Provide the report as a print-ready PDF download without a new renderer

**Decision**: Render the report as an authorized, print-styled HTML page with a browser Print/Save as PDF action and link it from in-app and email notifications. Keep report data persisted in the plan/step journal; render the same snapshot on each access.

**Rationale**: This checkout does not contain a general-purpose server-side PDF generation service or library. A print-ready report satisfies user download through browser PDF output without introducing a package dependency into the feature.

**Alternatives considered**: Add a server-side PDF library; deferred because no repository standard exists and the feature does not currently justify a new dependency. Generate a separate PDF per email; rejected because it duplicates sensitive report data and complicates access control.

### 11. Keep a read-only preview integrated with existing Files contexts

**Decision**: Expose a read-only virtual view through the agreed Files integration so the successor uses Files navigation and item contexts; the preview service permits reads of current files, trash and versions, but denies writes/deletes. Shares created from a preview item must be associated with the source object and reconciled to the transferred object at cutoff. Personal-folder labels and notes are shown only to the leaver; successor sees notes and the permitted live work view.

**Rationale**: FR-009 and FR-010 require normal Files contexts and share continuity. A standalone file browser would miss those contexts, while direct mounting of the leaver's storage would expose mutation paths unless it is explicitly read-only.

**Alternatives considered**: Build a separate app-only browser; rejected because it does not satisfy usual Files contexts. Grant the successor ordinary access to the leaver's home; rejected because it is broader than the scoped read-only preview.

**Design-ticket validation**: Repository inspection did not establish a ready-made public extension point that simultaneously exposes trash, versions and live Files contexts. Agree the smallest supported Files integration before implementation.

### 12. Keep audit details app-owned and minimize retained HR data

**Decision**: Store append-only plan and connector audit records plus step and callback outcomes in the offboarding schema. Store normalized event fields, payload hash, receipt status and outcome rather than the raw webhook body unless a later retention decision requires it. Audit actor, timestamp, event/plan identifiers, action and result; never include secrets or personal folder paths in administrative events.

**Rationale**: The built-in admin audit app records broad system events, but the feature needs durable ordered per-step outcomes for retries and report generation. Minimizing payload retention reduces exposure of HR data.

**Alternatives considered**: Rely only on general admin audit logs; rejected because they do not provide feature-specific workflow state. Retain raw HR bodies indefinitely; rejected because parsed fields and a hash are enough for idempotency and diagnosis.

## Validation and Open Design Work

- Add unit coverage for authorization, lifecycle, idempotency, HMAC verification, due-time calculation and each retry boundary; integration coverage for files/shares/groups/DAV; Vue tests for role-filtered rendering.
- Validate runtime behavior on a live Nextcloud instance before submission, especially delegated access, no-data-leak responses, remote-wipe requests, permanent version removal, federated/public share outcomes and the read-only preview in every Files context.
- Open a maintainer design ticket before implementation because the feature crosses multiple subsystems and needs agreement on Files preview/transfer APIs, DAV open-ended absence support, and the FR-031 security discrepancy.
- Verify that app disablement or uninstall does not strand due plans in an ambiguous state; define cleanup and migration behavior in the design ticket.

## Implementation-time Resolution

No maintainer was available to review the design prerequisite. Per the feature owner's instruction to make decisions and proceed, the implementation uses these conservative defaults; they are implementer decisions, not maintainer approval:

- Keep the successor preview and ownership/share transfer behind app-owned integration boundaries. Do not call Files private services or mutate other apps' tables. If the supported Files extension points in this checkout cannot safely provide a read-only view or transfer, fail closed and record the step as unavailable rather than granting broad home access.
- Keep the DAV absence integration behind an app-owned boundary. Do not write DAV data directly. If the public DAV API cannot express an open-ended absence, fail that step with a sanitized result rather than silently setting an inaccurate end date.
- Keep unsigned setup events preview-only; a valid signed event is required before a connector can become live or mutate a plan.
- Disabling the app pauses scheduled processing. Preserve app-owned workflow records on disable/uninstall; do not perform destructive cleanup or continue cutoff work while disabled. Administrators must resume the app and inspect pending plans before uninstalling.

These defaults intentionally favor confidentiality and recoverability when an integration cannot be provided through a supported API. A maintainer review is still needed before enabling cross-app destructive integrations in a release.
