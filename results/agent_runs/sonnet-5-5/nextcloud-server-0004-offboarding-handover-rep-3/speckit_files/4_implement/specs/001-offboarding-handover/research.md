# Research: Offboarding and Handover

No `NEEDS CLARIFICATION` markers remain. Each decision below was made without a human available and is recorded here.

## R1 Where the feature lives
- **Decision**: New bundled app `apps/offboarding`, listed in `core/shipped.json` under `defaultEnabled` (FR-047), modelled on `apps/files_reminders`.
- **Rationale**: The feature needs its own tables, jobs, settings and events. A bundled app keeps core Files untouched.
- **Alternatives**: Extending `apps/files` (couples an optional workflow to core); an external app (spec requires it to ship enabled).

## R2 Moving files and re-creating shares (cutoff steps 3 and 4)
- **Decision**: Call `OCA\Files\Service\OwnershipTransferService::transfer()` with `move: true` and a destination folder named "Handover from <leaver> (<date>)" for the files. The service already transfers shares, including public links, and keeps tokens. Verify in implementation that email, federated and group shares survive; add a thin step-level check and fill gaps in the new app rather than changing the service.
- **Rationale**: FR-026 keeps the existing transfer unchanged, and reuse is required by AGENTS.md. SC-002 demands links keep working.
- **Alternatives**: Re-implementing the move (duplicates risky logic); shelling out to `occ files:transfer-ownership` (poor error handling).
- **Note**: The service refuses a destination that has never logged in when encryption is on. This surfaces as a failed step 3 with a clear message (edge case: unready successor).

## R3 Preview folder
- **Decision**: An `IMountProvider` in the successor's mount set adds a mount "Handover from <leaver name>" at the root. The mount is backed by a storage wrapper around the leaver's home storage with `PermissionsMask` (read and share only, no update, create or delete) plus a filter that hides paths of marked personal folders in the file listing, trash and versions. A Sabre plugin exposes the leaver's notes as a DAV property for the sidebar.
- **Rationale**: Live view with no copy (FR-014); works for web, clients and WebDAV because it is a mount. Share-ability is kept (FR-015) and mapped to the transferred files at cutoff.
- **Carry-over of preview shares**: Preview shares are stored with the leaver's file ids and a `source=handover_preview` marker in the plan's own table. Step 4 re-creates them under the successor on the transferred files, mapping old to new paths by relative path.
- **Alternatives**: Sharing the leaver's root with the successor (cannot hide personal folders, no trash or versions view); copying (not live).
- **Spike outcome (code reading, no PHP runtime available)**: `PreviewStorage` extends `OC\Files\Storage\Wrapper\PermissionsMask` (mask read+share) over a `Jail` rooted at the leaver's `files` folder, so only `files/` is exposed. The leaver's trash bin (`files_trashbin/`) and versions (`files_versions/`) live outside that jail and are never reachable through the mount; versions of a file are only resolved through the file's own path, so the hidden personal folders cannot be reached either. Hiding is done by `PreviewCache` (cache entries below marked paths are dropped) plus overrides in `PreviewStorage` (`file_exists`, `fopen`, `getDirectoryContent` and others). The mount is a `PreviewMountPoint` carrying the plan id, which the share listener uses to record preview shares. Still to be confirmed on a live instance: sharing from the mount (owner resolution through the jail) and client sync of the mount.
- **Risk**: The wrapper and trash/version exposure touch core internals. Prototype first (spike task) and keep the personal-folder filter fail-closed: if the mark list cannot be read, the mount is not offered.

## R4 Permanent deletion of personal folders (step 2)
- **Decision**: Delete with the trashbin and versions hooks suppressed for this operation. Add a small request-scoped flag in the new app that the `files_trashbin` and `files_versions` storage wrappers already respect if one exists. If none exists, the minimal change is an OCP-level event or setting read by those wrappers, kept as a separate, reviewable change. After deletion, purge any trash and version rows for the folder's file ids as a verification pass, and fail the step if any remain.
- **Outcome**: `files_trashbin` already dispatches `OCA\Files_Trashbin\Events\MoveToTrashEvent` before moving a node and honours `disableTrashBin()`, so no core change is needed. `TrashVersionsFilterListener` disables the trash bin for file ids registered in the request-scoped `PermanentDeleteGuard`; the files_versions delete hook then removes the versions with the file. `DeletePersonalFoldersStep` verifies afterwards that no `files_trash` row (matched by in-memory names and the step start time) and no `files_versions` row (matched by in-memory file ids) remains, and fails the step otherwise.
- **Rationale**: FR-019 and SC-004 require unrecoverability. A verification pass makes the guarantee testable.
- **Alternatives**: Delete then empty trash for the user (also destroys unrelated trashed files).

## R5 Cutoff execution model
- **Decision**: `PlanTickJob` (TimedJob, every minute) finds due plans and queues `CutoffJob` (QueuedJob). The runner executes ordered `Step` classes and stores per-step state (pending, done, failed, with result JSON) on `oc_offboarding_steps`. A failed step sets the plan to `failed`. Retry re-queues the job, which skips done steps. An immediate cutoff (FR-004) queues the job at save time. Locking uses an atomic status transition (`scheduled|in_handover` to `executing`) in one UPDATE so concurrent runs cannot both start.
- **Rationale**: Runs without a signed-in actor (FR-023) and is idempotent. Time-to-cutoff accuracy depends on cron frequency, which is acceptable under SC-005.
- **Alternatives**: One job per step (more rows, little gain).

## R6 Connector secret storage
- **Decision**: Generate 32 random bytes, show hex once, store the secret encrypted with `OCP\Security\ICrypto` (the server must recompute the HMAC, so a one-way hash cannot work). Rotation replaces it and writes an audit entry.
- **Rationale**: "Stored only in protected form" (FR-031) with HMAC verification needs a recoverable secret.
- **Alternatives**: Hashing (breaks verification); plain text (rejected).

## R7 Event authentication (FR-035, FR-036)
- **Decision**: Headers `X-Offboarding-Timestamp` (unix seconds) and `X-Offboarding-Signature` (`sha256=` + hex of HMAC-SHA256 over `timestamp + "." + raw body`). Compare with `hash_equals`. Accept timestamps within -300 s to +60 s of server time. The route is public and CSRF-exempt, brute-force protected (`#[AnonRateLimit]`/`#[BruteForceProtection]`), and looks the connector up by an unguessable id in the URL. Events are stored when the connector is in Setup even if unsigned, but processing into plans requires a valid signature in every state.
- **Rationale**: Closes the PRD's Setup-mode hole and replay risk (spec Assumptions).
- **Alternatives**: Signature over body only (replayable with new timestamp).

## R8 Callback SSRF guard (FR-037, FR-038)
- **Decision**: `CallbackUrlGuard` accepts an event-supplied URL only if its scheme is https (http only for explicitly allowed hosts) and host is in the connector's callback host(s) or the admin allow-list. Sending uses `IClientService` with `nextcloud.allow_local_address` true only when the host is explicitly allow-listed; otherwise the client's built-in local-address protection applies. Redirects are followed manually, at most 3 hops, each re-checked against the guard. The recorded response excerpt is truncated to 2 KB and never parsed. Retries come from `CallbackDeliveryJob` with the 1/5/15/60 minute then hourly schedule up to 24 hours.
- **Rationale**: Uses the repo's existing HTTP client protections (`LocalServerException`, DNS pinning) rather than custom IP checks.
- **Alternatives**: Custom IP filtering (error prone).

## R9 PDF report
- **Decision**: No PDF library is present in `3rdparty`. Use a small internal `PdfRenderer` that writes a simple single-font, text-only PDF from the report data (the report is tabular text). In-app and email versions use the same `ReportBuilder` output. If a maintainers' discussion prefers a library, it must be vetted against the registry first.
- **Rationale**: Avoids adding an unverified dependency (AGENTS.md).
- **Alternatives**: Adding dompdf/TCPDF (needs vetting, large); HTML-only (does not meet "PDF").

## R10 Permissions (FR-009 to FR-012)
- **Decision**: `PermissionService::canManage(IUser $actor, IUser $leaver)` is the single decision point. Instance admin: yes. Member of the "offboarding admin" delegated group (`IDelegatedSettings` mechanism, group stored in app config): yes. Delegated user admin: via the existing settings delegation check, non-admin leavers only. Team lead: allowed only if the setting is on and `ISubAdmin::isUserAccessible($actor, $leaver)` is true and the leaver is not an admin. Same check applies to edit and cancel. View rights are a second method. Leaver-only operations compare the session user to the plan's leaver.
- **Alternatives**: Per-controller checks (drift risk).

## R11 Role handover (step 6, FR-027 to FR-029)
- **Decision**: Use `IGroupManager` and `ISubAdmin`. Skip the `admin` group always. For plans whose creator is a team lead, restrict to groups where `ISubAdmin::isSubAdminOfGroup(creator, group)`; list the rest in the report. The leaver's memberships are not touched.

## R12 Incoming shares (step 5, FR-024)
- **Decision**: Find shares where `shareWith` is the leaver. If the sharer is a member of any of the leaver's groups, call the share manager to change the recipient to the successor (as the transfer service does for incoming shares today); otherwise send a notification to the sharer with a one-click action that calls an OCS endpoint to create the share for the successor (permissions identical to the original, capped by the sharer's own rights).

## R13 Out-of-office (step 7)
- **Decision**: `AbsenceService::createOrUpdateAbsence` from `apps/dav` with first day = cutoff date, no end date, short message from the template. The template supports placeholders `{name}`, `{organisation}`, `{successor}` and is length-limited by the absence API.
- **Note**: `dav` is a hard dependency declared in `info.xml`.

## R14 Session and device termination (step 1)
- **Decision**: Disable via `IUser::setEnabled(false)`, then `IProvider::invalidateTokensOfUser` for sessions and app passwords, and mark tokens for remote wipe through the token provider before invalidation, using the same mechanism as the existing remote wipe feature. Already-disabled accounts mark the step done.

## R15 Notifications, activity, audit, events
- **Decision**: `INotifier` for plan, reminder, re-share and report notifications (requires the `notifications` app, which is shipped; absence only degrades in-app delivery); `IMailer` for email; activity `IProvider`/`ISetting`; typed OCP events `PlanCreated`, `PlanUpdated`, `PlanCancelled`, `CutoffStarted`, `CutoffCompleted` (FR-045) listened to by `admin_audit` through a new `Actions` class following existing patterns. Delivery failures are caught and recorded, never thrown out of a step.

## R16 Delivery log
- **Decision**: Table `oc_offboarding_hr_events`; `EventLogCleanupJob` trims to the newest 500 per connector.

## R17 Frontend
- **Decision**: Vue 3 components following `files_reminders` (`@nextcloud/files` file actions, `@nextcloud/vue`). Entry points: personal settings section "My offboarding", admin settings section with connector UI, a "Start offboarding" action in the user management list (for admins and team leads) and a Files sidebar tab for notes. All user-visible strings use the repo's translation helpers.

## R18 Timezone
- **Decision**: Cutoff uses the instance default time zone (`default_timezone` config), per spec Assumptions.
