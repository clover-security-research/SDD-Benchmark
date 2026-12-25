# Research: Offboarding and Handover

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each entry gives the decision, the reason, and the alternatives considered. Items marked **OPEN** are not resolved by the repository and need a confirmation step; the plan says how each one is handled in the meantime. No `NEEDS CLARIFICATION` marker is left unanswered. Each open item has a decision for the plan, and the decision is the one to revisit if confirmation goes the other way.

## Repository findings used by these decisions

- Version is Nextcloud `36.0.0.3` (`version.php`). PHP floor is `8.3` (`composer.json`).
- Ownership transfer: `apps/files/lib/Service/OwnershipTransferService.php` implements `transfer()` with `move` and copy modes. The copy mode creates a folder named "Transferred from …". `apps/files/lib/BackgroundJob/TransferOwnership.php` is the queued job that runs it.
- Absence: `apps/dav/lib/Service/AbsenceService.php` (`createOrUpdateAbsence`, `clearAbsence`, `getAbsence`). Storage is `apps/dav/lib/Db/Absence.php`, where `lastDay` is a non-null string.
- Tokens: `lib/private/Authentication/Token/IProvider.php` provides `getAllTokensByUser`, `invalidateTokenById` and `invalidateToken`. `IWipeableToken::wipe()` is implemented by `PublicKeyToken` and `RemoteWipe`.
- Audit: `lib/public/Log/Audit/CriticalActionPerformedEvent.php` is dispatched through `IEventDispatcher`. `apps/admin_audit` consumes it.
- Shares: `OCP\Share\IManager` has `createShare`, `deleteShare`, `moveShare`, `getSharesBy`, `getSharedWith`. Events `BeforeShareCreatedEvent`, `ShareCreatedEvent` and `ShareTransferredEvent` live in `lib/public/Share/Events/`.
- Mounts: `OCP\Files\Config\IMountProviderCollection::registerProvider()` is called from `Application::registerMountProviders()`, as `apps/files_sharing` does. `IRegistrationContext` has no `registerMountProvider`.
- Wrappers: `OC\Files\Storage\Wrapper\PermissionsMask` and `Jail` exist and can be extended.
- Users and groups: `IUser::setEnabled()`, `IUser::isEnabled()`, `OCP\IGroupManager`, `OCP\IGroup`, and `OCP\IUserManager`. Team-lead scope uses `OCP\IGroupManager::getSubAdmin()`.
- Security: `OCP\Security\ICrypto` and `OCP\Security\ISecureRandom` exist.
- Settings: `OCP\Settings\IDelegatedSettings`, `IIconSection`, `ISettings` exist. `apps/encryption/lib/Settings/Personal.php` is a personal-settings example.
- Background jobs: `OCP\BackgroundJob\TimedJob` and `QueuedJob` exist.
- Sidebar: `apps/files_versions/src/sidebar_tab.ts` and `apps/comments/src/files-sidebar.ts` show the Files sidebar tab pattern.
- Telemetry: no telemetry plumbing was found in `lib/public` or `apps/*/lib`.
- PDF: no PDF library is vendored in `3rdparty/` or `lib/composer`, and `composer.json` declares none.
- Test tooling: `npm run test` is `vitest run`. PHPUnit runs through `autotest.sh`.

---

## R-01: Place the feature in a new bundled app, `offboarding`

**Decision**: Create `apps/offboarding` (app id `offboarding`, namespace `OCA\Offboarding`, min-version 36).

**Rationale**: The feature is self-contained and depends on several apps (`files`, `dav`, `admin_audit`, `settings`). Core code should not depend on those apps. The repo already packages separate features this way (`files_reminders`, `webhook_listeners`, `weather_status`). A separate app can also be disabled, and the feature can be tested in isolation.

**Alternatives considered**: (a) Put it in `lib/private` as core code. Rejected: it would make core depend on `files` and `dav`, and the feature is too large for core. (b) Extend the `files` app. Rejected: HR connectors, admin settings and the cutoff run are not file features.

---

## R-02: Reuse `OwnershipTransferService` for the file step, with one extension

**Decision**: The file step calls `OCA\Files\Service\OwnershipTransferService::transfer()` in move mode. Add an optional parameter for the target folder name, so the file step can place everything under "Handover from <leaver> (<cutoff date>)". The method currently hard-codes the destination as the successor's root in move mode and as "Transferred from …" in copy mode. The change is backwards compatible, and it gets a regression test in `apps/files/tests`.

**Rationale**: The service already handles cross-user moves between separate storages, which a plain `rename()` cannot do. It also handles encryption readiness, external storage and share transfer events. Reimplementing those paths would duplicate the riskiest part of the feature. The spec requires a named folder with a numeric suffix on collision (FR-025, Edge Cases). The extension adds the folder and the suffix, and the service's existing path validation still applies.

**Alternatives considered**: (a) Create the named folder first, then move each top-level entry with `IRootFolder`. Rejected: cross-user moves are not safe with plain node moves, and the spec needs the same encryption and external-storage handling as ownership transfer. (b) Copy then delete. Rejected: it changes file IDs, and shares are keyed by file ID (see R-06).

**Dependency note**: Move mode preserves file IDs. The plan relies on that to carry shares over without re-keying them. This is verified by the integration tests listed under Testing in plan.md's Technical Context.

---

## R-03: Preview as a live, read-only mount

**Decision**: An `IMountProvider` (`Mount/HandoverMountProvider.php`) is registered in `Application::registerMountProviders()`. For each successor, it mounts the leaver's `files` root at `Handover from <leaver display name>` in the successor's root. The mount is a `PermissionsMask` that allows read and share and removes create, update and delete. A `PersonalFilterWrapper` storage wrapper on top of the mount hides personal folders from listings, lookups and existence checks. The mount is active only while the plan is in a pre-cutoff state.

**Rationale**: A mount reflects the leaver's changes without a sync job, which satisfies FR-012 and SC-003. A mount works in web, desktop and mobile clients, because all of them use the same WebDAV and Files layer (FR-011). `PermissionsMask` already gives the read-only behaviour required by FR-013. Filtering is a separate wrapper, because `PermissionsMask` cannot hide arbitrary folders.

**Alternatives considered**: (a) Copy or hard-link files into a folder for the successor. Rejected: it duplicates data, breaks FR-012, and leaks deleted content. (b) A Files-app virtual view in the frontend only. Rejected: it would not reach desktop or mobile clients, and it would fail AGENTS.md's rule against UI-only checks.

**Gate outcome (T066): reduced scope, files only.** The preview shows the leaver's current files. It does not show deleted files or versions. Reason: trash is stored at `/<uid>/files_trashbin/files` (`apps/files_trashbin/lib/Trash/LegacyTrashBackend.php`) and versions at `/<uid>/files_versions` (`apps/files_versions/lib/Storage.php`). Both sit beside `/<uid>/files`, so the mount, which is rooted at `files`, cannot reach them. The backends also act for the owner: `ITrashBackend::listTrashRoot(IUser $user)` and `IVersionBackend::getVersionsForFile(IUser $user, FileInfo $file)`. Showing them in the preview needs a new read view in `files_trashbin` and `files_versions`, which is outside this phase. The quickstart "known gap" note stays. Trash and versions are a planned follow-up for FR-012, and PR 2 may merge with files only.

---

## R-04: Preview shares are limited to users and groups

**Decision**: A `BeforeShareCreatedListener` refuses public-link shares when the node is inside a handover mount. User, group, email and federated shares are allowed, per FR-013 and the Assumptions.

**Rationale**: The spec forbids new public links from the preview before cutoff (Assumptions, "Successor cannot create public links"). A listener on `BeforeShareCreatedEvent` enforces this in the sharing path, not in the UI, as AGENTS.md requires.

**Alternatives considered**: (a) Remove the share permission from the preview mount. Rejected: user and group shares must still be allowed (FR-013). (b) Enforce only in the Files UI. Rejected: it fails the rule against UI-only enforcement.

---

## R-05: Permission checks in one service, before every plan change

**Decision**: `Service/PlanPermissionService` decides who can start, edit, cancel, view, retry and confirm, using the permissions table in the spec. Every method in `PlanService`, `PersonalFolderService`, `NoteService`, `CutoffService` and `ConnectorService` calls it before doing any work.

**Rationale**: AGENTS.md requires permission checks before the guarded operation and in the service layer. The spec table has five roles. The "team lead" rule (FR-009) means the user is a group admin of at least one group the leaver belongs to, so the check uses `IGroupManager::getSubAdmin()`. The "could already disable" rule reuses the same check that `OCA\Settings` uses for user disabling, so it cannot drift from the existing rule.

**Alternatives considered**: (a) Check roles in each controller. Rejected: the rules would drift and each check would have to be remembered. (b) Use a generic policy class. Rejected: a single service with explicit methods is easier to test.

---

## R-06: Cutoff engine with a per-step record and idempotent steps

**Decision**: A `TimedJob` (`CutoffRunnerJob`) runs every 5 minutes and processes due plans. A plan is due when its status is `scheduled` or `in_handover`, its cutoff time has passed, and it is not unverified. Claiming a plan is a conditional update (`status = 'executing' WHERE id = ? AND status IN (...)`), so two runs cannot process the same plan. Steps run in the order fixed in FR-021. Each step writes a row to `offboarding_plan_steps` before and after it runs. Each step is idempotent: it checks its own completion and skips work already done.

**Rationale**: FR-021, FR-022 and FR-031 need ordered, recorded steps and a retry from the failed step. Idempotent steps make an interrupted run safe to resume (Edge Cases). The conditional claim keeps the 5-minute job safe if two cron runs overlap. A `QueuedJob` per step would make the retry order harder to reason about than a single runner over a step table.

**Per-step idempotency**:
- Disable: no-op when the account is already disabled.
- Delete personal folders: a missing folder counts as done.
- Transfer files: skip nodes already in the target folder, keyed by file ID.
- Transfer shares: an existing share with the same recipient, node and permissions is treated as done.
- Incoming shares: a share already owned by the successor is treated as done.
- Roles: `IGroup::addUser()` and the sub-admin assignment are checked first.
- Out-of-office: `createOrUpdateAbsence` is an upsert.
- Report: written once per run, and the step records completion.

**Alternatives considered**: (a) One long transaction for all steps. Rejected: file moves and external calls cannot be rolled back, and a long transaction holds locks. (b) Separate job per step. Rejected: harder to order and to retry.

**Long run**: Each run processes the remaining steps for its plan. If one plan exceeds the job's time budget, the step record lets the next 5-minute run continue. This is the expected behaviour for large leavers, and it is recorded in the report.

---

## R-07: Disable, sessions and remote wipe

**Decision**: The disable step runs in this order: (1) request a remote wipe for each wipeable token (`IWipeableToken::wipe()`); a failure is recorded in the report and does not stop the cutoff; (2) disable the account with `IUser::setEnabled(false)`; (3) invalidate every token of the user (sessions, app passwords, remembered logins) through `IProvider::invalidateTokenById`. The last-admin check runs before (1): it counts enabled members of the `admin` group, and if the leaver is the last one, the step fails with a reason.

**Rationale**: Remote wipe must run while the tokens still exist. The check on the last admin must happen before the account is disabled, so a refusal leaves the account untouched. This matches FR-023, FR-024 and the Edge Cases.

**Alternatives considered**: (a) Invalidate tokens first, then request wipe. Rejected: wipe needs the token record. (b) Disable with a Nextcloud "suspend" mechanism. Rejected: none exists in this repo; `setEnabled` is the existing mechanism.

---

## R-08: Out-of-office and the "no end date" representation

**Decision**: The out-of-office step calls `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` for the leaver, with `firstDay` set to the cutoff date and the template text from the admin settings. `lastDay` is a far-future date sentinel, `9999-12-31`, because `Absence::lastDay` is a non-null string and there is no "no end date" value. The sentinel is stored as the absence's last day.

**Rationale**: The existing absence store is the one the groupware apps already read, so the reply uses it instead of a new store. The sentinel avoids a schema change in `apps/dav`, which is outside this feature's scope.

**OPEN**: (a) Whether the Mail app sends the reply to a disabled account. The reply is sent by the Mail app, which is not in this repository. Spec Dependencies already marks this "to be confirmed in planning". The plan cannot confirm it from this repository. Decision: the out-of-office step is built and tested here, and the live validation in quickstart.md includes a mail check against a Mail app installed on the test instance. If the Mail app does not reply to disabled accounts, this is a blocker for SC-011 and for the out-of-office acceptance scenario, and it must be raised with the Mail app maintainers. (b) Whether the `9999-12-31` sentinel is acceptable to the Absence UI in `apps/dav`. Decision: check the UI shows "no end date" correctly; if not, the alternative is a nullable `lastDay` migration in `apps/dav`, which needs its own PR.

**Gate status (checked 2026-12-24)**: (a) OPEN, T122. (b) OPEN, T123. Neither can be checked without a live Nextcloud 36 instance with the Mail app and the Absence UI, which this review did not have. Until both are confirmed in a live run, the out-of-office step is not accepted. Record the result here when it is done.

**Alternatives considered**: (a) A new out-of-office store in `offboarding`. Rejected: the Mail app would not read it. (b) A nullable `lastDay` now. Rejected: it changes `apps/dav` in this feature's PR.

---

## R-09: Handover report PDF

**Decision**: Use `dompdf/dompdf` for the report PDF, added as a dependency of `apps/offboarding` through its own `composer.json`. Render the report from an HTML template.

**Rationale**: No PDF library is vendored in the repository, so one must be added. `dompdf/dompdf` is on Packagist. HTML-to-PDF keeps the report template in one place.

**Gate result (T073, checked on 2026-12-24)**: Not yet cleared. The package exists on Packagist (43 versions, the latest stable is v3.1.6). Its Packagist `license` field is `["LGPL-2.1"]`. The upstream `LICENSE.LGPL` file is the GNU Lesser General Public License version 2.1 and has no "any later version" grant. The earlier note "LGPL-2.1-or-later" came from search results and is not supported by the upstream license text, so the license is LGPL-2.1 only. Whether LGPL-2.1-only is acceptable for an AGPL-3.0-or-later app is for the contributor to confirm. Until then `dompdf/dompdf` is not in `apps/offboarding/composer/composer.json`, and T079 and its test T070 stay open.

**Alternatives considered**: (a) TCPDF. Not verified for this plan, and not in the repo. (b) No PDF, HTML only. Rejected: FR-032 requires PDF download. (c) Generating PDF in the browser. Rejected: the report must reach the creator and successor by email too (FR-032, SC-009).

---

## R-10: HR signatures and connector authentication

**Decision**: For a Live connector, the signature is `sha256=` + HMAC-SHA256 of the string `<timestamp> . "." . <raw body>` with the connector's secret. The timestamp is the value of `X-Nextcloud-HR-Timestamp` (Unix seconds). The request is rejected with `401` if the timestamp is more than five minutes from the server time. The comparison uses `hash_equals`. The raw body is read before any JSON parsing. The secret is generated with `ISecureRandom` and stored encrypted with `ICrypto`. Connector identifiers in event URLs are opaque random values, 32 characters from `ISecureRandom`.

**Rationale**: FR-041 covers the timestamp and body together, so a replayed request with a fresh timestamp fails. The `.` separator prevents ambiguity between the timestamp and the body. Reading the raw body before parsing makes the signature cover the bytes the partner sent. Random identifiers meet the requirement that connector identifiers not be guessable (Assumptions).

**OPEN, a partner contract change**: FR-041 differs from PRD §8.2, which signs only the body. The spec already requires confirmation with design partners before the design review. This is a blocker for PR 5 (Live mode), but not for Setup-mode processing, which needs no signature.

**Gate status (T091)**: open: needs design-partner confirmation. Setup-mode processing and the code ship. Production Live mode is gated on this item.

**Alternatives considered**: (a) Sign only the body, as PRD §8.2 says. Rejected by the spec: it makes the five-minute window useless against replay. (b) A bearer token per connector. Rejected: the spec requires a signature with a timestamp.

---

## R-11: Telemetry (FR-055)

**Decision**: Telemetry is out of scope for PRs 1 to 5. In PR 6 it is implemented as a set of counters emitted through whatever opt-in telemetry mechanism the instance exposes. The metric names and values are fixed by FR-055, and names and contents are excluded.

**Rationale**: No telemetry plumbing exists in this repository (`lib/public` and `apps/*/lib` contain no telemetry API). Inventing one here would create a second mechanism. The plan does not guess the mechanism.

**OPEN, blocker for PR 6**: Identify the opt-in telemetry API that Nextcloud 36 exposes to apps, or confirm that the feature needs a new one. This needs a maintainer decision before PR 6 starts.

**Gate status (checked 2026-12-24)**: OPEN, T120. No maintainer has named an opt-in telemetry API, so `TelemetryService` has not been added.

**Alternatives considered**: (a) Build a telemetry sender inside the app. Rejected: it would bypass the instance's opt-in and privacy handling. (b) Drop FR-055. Rejected: it is a requirement.

---

## R-12: Callback outbox, retries and SSRF handling

**Decision**: Callbacks are stored in `offboarding_callbacks` with the URL, payload, attempt count and next attempt time. A `TimedJob` (`CallbackDispatcherJob`) runs every minute, sends due callbacks with `OCP\Http\Client\IClientService`, and reschedules failures at 1, 5 and 15 minutes, then hourly, until 24 hours after the first attempt (FR-049). A callback URL supplied in an event is used only if the event was signed (FR-048). The URL must be an absolute `http` or `https` URL. Redirects are followed. Local addresses are allowed (FR-048). The last attempt's time, HTTP status and first 2 KB of the body are stored on the event (FR-050).

**Rationale**: An outbox table keeps retries across restarts and makes the delivery log simple to query. Honouring URLs only for signed events prevents an unsigned Setup-mode event from directing requests to arbitrary addresses (Assumptions). Local addresses stay allowed because on-premises HR systems need them (PRD §9.5).

**Alternatives considered**: (a) A `QueuedJob` per retry. Rejected: harder to inspect and to cancel. (b) Block local addresses. Rejected: the spec requires local targets to work.

---

## Summary of open items

| ID | Item | Plan handling | Blocks |
|---|---|---|---|
| R-03 | Trash and versions in the preview | Delegate to the trash and versions backends, filtered; confirm in PR 2 | PR 2 merge (scope may shrink to files only) |
| R-08(a) | Mail app replies to disabled accounts | Verify live with the Mail app; raise with Mail maintainers if not | Out-of-office acceptance |
| R-08(b) | `9999-12-31` sentinel in the Absence UI | Check the UI; fall back to a nullable `lastDay` in `apps/dav` | PR 4 |
| R-09 | `dompdf/dompdf` license and live registry check | Contributor confirms before adding | PR 4 |
| R-10 | FR-041 partner contract change | Confirm with design partners | PR 5 Live mode |
| R-11 | Telemetry API | Maintainer decision | PR 6 |
