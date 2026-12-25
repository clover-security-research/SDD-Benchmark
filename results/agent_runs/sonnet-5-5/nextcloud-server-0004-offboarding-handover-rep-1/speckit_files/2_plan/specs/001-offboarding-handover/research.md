# Research: Offboarding and Handover

No `NEEDS CLARIFICATION` markers remain. Where the spec left a technical choice open, the decision is recorded here. File references were checked against the repository at the time of planning.

## R1. Delivery vehicle
- **Decision**: A new bundled app `apps/offboarding` (`OCA\Offboarding`), enabled by default, `nextcloud min/max-version 36`, laid out like `apps/files_reminders`.
- **Rationale**: Assumptions in the spec require it. It keeps core changes minimal and uses the same autoloader, migration and settings conventions as other bundled apps.
- **Alternatives**: Extending `apps/files` (it would bloat an app that owns ownership transfer, and FR-060 requires that code to stay unchanged). Core changes (they are harder to review and to disable).

## R2. Plan execution
- **Decision**: A `TimedJob` running every minute selects plans with status `in_handover` and `cutoff_at <= now`. It runs each through `CutoffRunner`. The runner persists `step_index` and `step_state` per plan and starts at the first incomplete step. Plans are claimed with an atomic status update (`in_handover` to `executing`) so concurrent cron workers cannot double-run. Interrupted runs (stale `executing` with no heartbeat) are resumed by the next run.
- **Rationale**: Gives the 5-minute start guarantee with the standard cron interval, and resumability for FR-031 and the very-large-storage edge case.
- **Alternatives**: A `QueuedJob` per plan (cannot express "run at time T" without a timed wrapper). An external scheduler (not available on all installs).

## R3. Files and share transfer (steps 3 and 4)
- **Decision**: Call `OCA\Files\Service\OwnershipTransferService::transfer()` with `$move = true`, so files land under `Handover from <leaver> (<date>)` in the successor's home. The transfer service already re-owns the leaver's shares in place, so share tokens, passwords, expiry and recipients are kept (FR-028). Step 4 then verifies every pre-transfer share by id and reports the count. Federated and mail shares are verified in the same pass. Any share that did not keep its token or recipient fails the step.
- **Rationale**: FR-060 and the assumptions require reuse. Verification protects SC-004.
- **Alternatives**: Re-creating shares through `IManager::createShare` (new tokens would break links). Copying files (size, and trashed items would be lost).
- **Open risk**: `transfer()` takes a path argument and a `firstLogin` flag, so the step needs to handle a successor who has never logged in. Task: add a unit test for the never-logged-in successor and for encryption-enabled instances (the service refuses them).

## R4. Handover preview mount (FR-013 to FR-018)
- **Decision**: An `IMountProvider` registered by the app returns, for a user who is a successor of an open plan, a mount at `/<successor>/files/Handover from <leaver name>`. The mount uses the leaver's home storage wrapped in a read-only wrapper (`PermissionsMask` to read and share only) plus a `PersonalFilterWrapper` that hides personal paths. Share permission is kept so FR-016 works. Shares created from the preview are ordinary shares by the successor on nodes of the leaver's storage. Cutoff re-points them (R3 moves the files; the transfer service updates the share owner). Cancellation deletes them through `IManager`.
- **Rationale**: Live content with no copy (FR-014) and every client works because it is a normal mount.
- **Alternatives**: A share of the leaver's home to the successor (exposes personal folders, FR-015, and appears in "shared with you"). A DAV-only virtual node (fails desktop and mobile clients that use the filesystem layer).
- **Risk**: Cutoff must remove the mount before moving files so the successor's own view is not doubled. Task: assert the order in the runner test.

## R5. Trash and versions in the preview, and personal-folder erase
- **Decision**: The preview exposes the leaver's trash and versions through the existing trashbin and versions DAV providers for the mount, filtered by the personal-path list. `PersonalFolderService` deletes personal folders at step 2 by removing the node while the trashbin and versions listeners are suppressed (they key off the `OCP\Files\Events\Node\BeforeNodeDeletedEvent`, so the service sets a request-scoped "no trash" flag consumed by a small listener in this app), then deletes any residual `files_versions` and `files_trashbin` rows and files by path.
- **Rationale**: FR-021 and SC-006 require no recoverable copies. The final sweep makes this verifiable independent of listener behaviour.
- **Alternatives**: Overwriting content before deletion (not needed for the stated threat model, since this is about access and not forensics). Modifying core trashbin (higher review cost).
- **Risk**: This is the most core-adjacent piece. Flag for maintainer review and cover with integration tests that look at the trash, versions and `filecache` after cutoff.

## R6. Sessions, app passwords, devices (step 1)
- **Decision**: `IUser::setEnabled(false)`, then `IProvider::invalidateTokensOfUser`, after `RemoteWipe::markAllTokensForWipe` for devices registered for wipe. This order is chosen so wipe marks are applied before the tokens are removed. Remembered logins are cleared through the login-token provider. The step first checks the last-enabled-admin rule (FR-007).
- **Rationale**: Existing, supported mechanisms. SC-005 can be tested directly.
- **Alternatives**: Relying on disable alone (existing tokens are rejected by the disabled check, but FR-026 requires explicit wipe and revocation).

## R7. Role handover (step 6)
- **Decision**: `RoleHandoverStep` reads the leaver's groups with `IGroupManager::getUserGroups`, subtracts the `admin` group and any group present in the settings-delegation table (`authorized_groups` entries from the `settings` app), and, for team-lead plans, intersects with `ISubAdmin::getSubAdminsGroups($creator)`. The remainder goes to `addUser` and `createSubAdmin`. Withheld groups are listed in the report with the reason (`protected`, `awaiting administrator`).
- **Rationale**: FR-033 to FR-036 and the spec's privilege-escalation departure.
- **Alternatives**: Handing over all groups (rejected in the spec).

## R8. Out of office (step 7)
- **Decision**: Use the DAV `AbsenceService` to create an absence starting at cutoff, with no end date, from the configured template. If the service requires an end date, use the maximum supported date and note the limitation in the plan's open tasks.
- **Rationale**: Existing capability (the spec says to reuse it). The absence service is in `apps/dav/lib/Service`.
- **Risk**: Absence sets a status in `user_status`. For a disabled user this must still be visible to others. Verify on a live instance (quickstart scenario 2).

## R9. Handover report and PDF
- **Decision**: `ReportBuilder` produces a structured array stored on the plan (JSON column). The in-app view and email render from it. PDF download uses a small text-only PDF renderer inside the app (`Report/PdfRenderer`), because no PDF library is bundled with the server (no `tcpdf`, `dompdf` or `mpdf` in `vendor/`).
- **Rationale**: Avoids a new third-party dependency, which AGENTS.md says must be registry-verified and justified. The report is plain text and tables.
- **Alternatives**: Adding `dompdf` (heavy, a new supply chain surface). Browser print-to-PDF (fails the "downloadable as PDF" requirement for email recipients).

## R10. HR signature and replay (FR-045 to FR-047, FR-053)
- **Decision**: Signature is `HMAC-SHA256(secret, timestamp + "." + rawBody)`, compared with `hash_equals`. For the poll endpoint the signed string is `timestamp + "." + eventId`. The timestamp window is 300 seconds against the server clock, in both directions. Duplicate detection is a unique key `(connector_id, event_id)`. The state moves Setup to Live on the first valid signature inside one transaction.
- **Rationale**: Meets the spec's changed signature rule. A unique key makes concurrent duplicates safe.
- **Alternatives**: Body-only HMAC (rejected in the spec). Nonce store (the unique event id already provides replay safety inside the window).

## R11. Setup-state handling (FR-046)
- **Decision**: In Setup, unsigned events are stored with `signature_valid = false`, status `received`, and the HTTP response is a fixed `202` without a plan id or any plan detail. Only an admin action `POST .../events/{id}/release` runs `EventProcessor`. Rejected unsigned events on a Live connector return `401` and are not stored (to avoid log flooding by unauthenticated callers).
- **Rationale**: Matches the spec's departure 1 and does not leak data to unauthenticated callers.

## R12. Callback destinations (FR-051, FR-052)
- **Decision**: `CallbackClient` resolves the host, checks it against the connector's allow-list, then calls `IClientService` with `allow_local_address` true only when the host is on the list. Otherwise it uses the default (local addresses blocked, which the HTTP client enforces through DNS pinning). Redirects use a Guzzle `on_redirect` hook that re-checks the allow-list and aborts otherwise. The response body is truncated to 2 KB when stored. The retry schedule is stored as `next_attempt_at` computed from the attempt count (1, 5, 15, 60 minutes, then hourly), and the `CallbackJob` (every minute) sends due attempts and stops 24 hours after the first failure.
- **Rationale**: Reuses the HTTP client's SSRF protection (`lib/private/Http/Client/DnsPinMiddleware.php`).
- **Alternatives**: A custom resolver (duplicates protection and risks drift).

## R13. Permissions
- **Decision**: One `PlanPermissionService` answers `canStart/Edit/Cancel(actor, leaver)`, `canView(actor, plan)`, `canManageConnectors(actor)`, and is called first in every controller method and every step that acts on behalf of a user. Team-lead rule: `ISubAdmin::isUserAccessible($actor, $leaver)` and the admin setting. Delegated user admins: `isUserAccessible` and a non-admin leaver. "Offboarding admins" are members of the groups delegated for the app's admin section through `IDelegatedSettings`.
- **Rationale**: AGENTS.md requires access checks before the guarded operation and not only in the UI.

## R14. Time handling
- **Decision**: Cutoff time is converted to a UTC instant when the plan is saved, using the instance default time zone (`default_timezone`), and stored in `cutoff_at` (BIGINT epoch). Later time zone changes do not affect existing plans.

## R15. Notes in the sidebar (FR-017)
- **Decision**: A Files sidebar tab registered with `@nextcloud/files` `registerSidebarTab`, backed by an OCS call that returns notes by file id. The tab appears only for nodes inside the preview mount.
- **Alternatives**: DAV properties on the node (the leaver's storage cannot be extended with writable props cleanly and the successor has read-only access).

## R16. Telemetry (FR-061)
- **Decision**: Expose aggregate counters through an `OCP\Telemetry`-style provider only if the existing opt-in telemetry mechanism is present in 36. During implementation, locate it (the `updatenotification`/`serverinfo` pattern). If it is absent, ship the counters as a repository query service and record the gap. No personal data is included.

## R17. Audit and activity
- **Decision**: App events (FR-059) are dispatched by `PlanService` and `CutoffRunner`. `admin_audit` gets a new `Actions/Offboarding.php` listener. The app registers an activity provider. Secrets are never passed to events.
