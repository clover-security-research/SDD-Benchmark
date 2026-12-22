# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Replace the `/f/{fileid}` "file could not be found" dead end with an access-request flow. Local
users, people without an account (verified email) and users of other Nextcloud servers (verified
Cloud ID) request View, Edit or Edit & share. Deciders (owner + everyone who currently has Share
permission, recomputed at decision time) approve within their own permissions or decline from a
notification, the Files sidebar or a per-decider email link with a confirmation step. Approval
creates the matching share type (user / email / federated) through the existing share manager,
owned by the item owner, or raises the requester's direct share for upgrade requests. Folder
auto-approve rules grant View only, only while the rule creator is still a decider and only for
verified identities. Everything is logged to Activity and the admin audit log, and is configurable
in Admin settings → Sharing.

Technical approach: implement in `apps/files_sharing` (new `AccessRequest` service layer, three
tables, OCS + page controllers, notifier/activity/mail, background jobs, Vue 3 pages and sidebar
sections), plus small hooks in `apps/files` (event on inaccessible `/f/`, reference widget link),
`core` (login page link) and `apps/admin_audit` (listener). Key design decisions are in
[research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.3+ (server code base of Nextcloud 36, `declare(strict_types=1)`); TypeScript + Vue 3.5 for the frontend

**Primary Dependencies**: Nextcloud AppFramework (`OCP\AppFramework` controllers, attributes `#[PublicPage]`, `#[AnonRateLimit]`, `#[UserRateLimit]`, `#[BruteForceProtection]`, `#[PasswordConfirmationRequired]`), `OCP\Share\IManager` + share providers (user, `sharebymail`, `federatedfilesharing`), `IRootFolder`, `IGroupManager`, `ICloudIdManager`, `IClientService` (with built-in local-address protection), `OCP\Security\Ip\IFactory`, `IAvailabilityCoordinator`, `INotificationManager`, `IActivityManager`, `IMailer`, `IEventDispatcher`, `IJobList`/`TimedJob`/`QueuedJob`, `IAppConfig` + `ConfigLexicon`; frontend `@nextcloud/vue` 9, `@nextcloud/axios`, `@nextcloud/initial-state`, `@nextcloud/l10n`, `@nextcloud/files`, built with Vite 7. No new third-party packages.

**Storage**: Nextcloud database via `OCP\DB` migrations (SQLite, MySQL/MariaDB, PostgreSQL, Oracle): `share_access_requests`, `share_access_req_deciders`, `share_access_req_rules` ([data-model.md](./data-model.md)); app config for settings; app data for stored federated avatars; distributed cache for `/f/` counters.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>`), vitest (`npm test`), optional Behat scenario in `build/integration/sharing_features/`; manual validation on a live instance ([quickstart.md](./quickstart.md)).

**Target Platform**: Nextcloud server 36 on Linux (PHP-FPM/Apache), modern browsers; mobile browsers for email decision pages.

**Project Type**: Web application inside a monorepo (PHP backend app + Vue frontend in the same app directory).

**Performance Goals**: `/f/` for accessible items unchanged (one event dispatch only on the not-found path); request card and submit < 300 ms p95 locally (mail sending queued); decider computation bounded by number of shares on the item's ancestors; federated lookup ≤ 5 s timeout.

**Constraints**: No disclosure of item existence/details to visitors without a session (FR-003, FR-005, SC-007); identical responses for unknown/ineligible IDs; secrets stored hashed; SSRF protections kept on all redirect hops (FR-037); all requester text rendered as plain text; every permission check server-side before the guarded operation; first-decision-wins on all supported databases.

**Scale/Scope**: Instances from a few to 100k+ users; expected volume ≈ 7% of `/f/` opens; ≤ 1 pending request per requester and item; 7 user stories, 43 FRs; ~15 new PHP classes + 3 controllers, ~8 Vue components; estimated several thousand changed lines → split into multiple PRs (research R19).

All NEEDS CLARIFICATION items were resolved in [research.md](./research.md); remaining product questions are recorded there as **Spec follow-up** (R5, R7, R11, R14, R17) and do not block design.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The
repository's binding rules (`AGENTS.md`, contribution guidelines) are used as gates instead:

| Gate (source: AGENTS.md) | Pre-design | Post-design | How the design satisfies it |
|---|---|---|---|
| Permission/access checks run server-side before the guarded operation, not only in UI | PASS | PASS | `AccessRequestService` re-computes deciders and caps on every decision (R5, R6); UI only mirrors `allowedLevels` |
| Every logic change has behaviour tests (PHPUnit + vitest); regression tests for fixes | PASS | PASS | Test files listed in Project Structure; quickstart lists commands |
| Wire user-facing functionality in all contexts (authenticated view, public pages, embedded widgets); new events have consumers | PASS | PASS | `/f/`, login page, Files sidebar, reference widget (Smart Picker/link previews); public share pages unaffected (R18); each event consumed by Activity/notifications/audit (contracts) |
| Reuse existing helpers instead of re-implementing | PASS | PASS | Share manager for share creation and policy checks, `IClientService` SSRF guard, `IRange`, `IAvailabilityCoordinator`, existing Notifier/Activity patterns |
| New PHP files → run `build/autoloaderchecker.sh`; SPDX headers (AGPL-3.0-or-later) | PASS | PASS | Included in quickstart static checks |
| No unverified dependencies | PASS | PASS | No new packages |
| Live-instance validation and contributor test steps | PASS | PASS | [quickstart.md](./quickstart.md) |
| PR size warning / discuss complex features in a ticket first | WARN | WARN | Feature spans `files_sharing`, `files`, `core`, `admin_audit`, `settings` UI and is several thousand lines. **Action for the contributor**: open a discussion ticket before implementation and ship as the PR series in research R19. Justified in Complexity Tracking. |
| Security issues are not reported publicly | N/A | N/A | Security-relevant deviations from the PRD are documented in the spec; no vulnerability in existing code was found during planning |

Result: no unjustified violations; one WARN tracked below.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── public-pages.md
│   └── events-notifications.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/info.xml                         # version bump, background jobs, activity provider/setting, admin settings
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessLevel.php                  # enum + permission mapping (R6)
│   │   ├── AccessRequestService.php         # create/replace/verify/approve/decline/withdraw/expire, state machine
│   │   ├── DeciderResolver.php              # deciders + per-decider caps (R5)
│   │   ├── ItemResolver.php                 # file ID → owner node, eligibility (R4)
│   │   ├── ShareGranter.php                 # create/upgrade shares via IManager (R7)
│   │   ├── RuleService.php                  # auto-approve rules (R12)
│   │   ├── FederatedRequesterVerifier.php   # Cloud ID lookup, SSRF allowlist, avatar (R11)
│   │   ├── SecretService.php                # secret generation + hashing (R9)
│   │   ├── AccessRequestSettings.php        # typed access to config incl. effective values (R15)
│   │   ├── AccessRequestNotifications.php   # notify/dismiss, mail enqueueing (R13)
│   │   ├── Db/{AccessRequest,AccessRequestMapper,DeciderLink,DeciderLinkMapper,Rule,RuleMapper}.php
│   │   └── Exceptions/*.php                 # NotDecider, AlreadyDecided, PolicyRefused, Unavailable, …
│   ├── Controller/
│   │   ├── AccessRequestAPIController.php   # OCS (contracts/ocs-api.md)
│   │   ├── AccessRequestSettingsController.php
│   │   └── AccessRequestController.php      # pages + public POSTs (contracts/public-pages.md)
│   ├── BackgroundJob/{AccessRequestExpireJob,AccessRequestMailJob,AccessRequestStatsJob}.php
│   ├── Listener/{FileIdNotAccessibleListener,AccessRequestCleanupListener}.php
│   ├── Event/AccessRequest/*.php            # typed events (contracts/events-notifications.md)
│   ├── Activity/Providers/AccessRequests.php, Activity/Settings/AccessRequests.php
│   ├── Notification/Notifier.php            # new subjects
│   ├── OpenMetrics/AccessRequestsMetric.php
│   ├── Settings/AdminAccessRequests.php
│   ├── Config/ConfigLexicon.php             # new keys
│   ├── Capabilities.php, ResponseDefinitions.php, AppInfo/Application.php
│   └── Migration/Version36000Date20261212120000.php
├── templates/access-request.php
├── src/
│   ├── access-request/                      # entry: card, public form, verify, status, decide pages
│   │   ├── main.ts, views/*.vue, services/AccessRequestService.ts, *.spec.ts
│   ├── admin-access-requests/                # entry: admin settings form
│   ├── components/SharingAccessRequests*.vue # sidebar Requests + Rules sections
│   └── views/SharingTab.vue                  # mounts Requests section, "Request more access"
├── openapi.json                              # regenerated
└── tests/AccessRequest/                      # PHPUnit: service, resolvers, granter, rules, verifier, controllers, jobs, migration

apps/files/lib/Event/FileIdNotAccessibleEvent.php        # new event (R2)
apps/files/lib/Controller/ViewController.php             # dispatch event on NotFound in showFile()
apps/files/src/views/ReferenceFileWidget.vue             # "Request access" link
apps/files/tests/Controller/ViewControllerTest.php

core/Controller/LoginController.php                      # loginAccessRequestUrl initial state (R3)
core/src/views/Login.vue (+ spec)
tests/Core/Controller/LoginControllerTest.php

apps/admin_audit/lib/Listener/AccessRequestEventListener.php
apps/admin_audit/lib/AppInfo/Application.php
apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php

vite.config.ts                                            # new files_sharing entries
build/integration/sharing_features/access_requests.feature  # optional API-level scenarios
```

**Structure Decision**: The feature extends the existing `files_sharing` app (backend in
`apps/files_sharing/lib`, frontend in `apps/files_sharing/src`, tests in
`apps/files_sharing/tests`), following that app's conventions (AppFramework controllers with
attribute routes, `QBMapper` entities, typed events, Vite entries in the root `vite.config.ts`).
Cross-app touch points are limited to an event in `files`, a login-page flag in `core`, a
listener in `admin_audit`, and the reference widget — no other app depends on `files_sharing`
classes except `admin_audit` by event class name.

## Phase 0 / Phase 1 Outputs

- [research.md](./research.md) — 19 decisions (R1–R19), including spec follow-ups.
- [data-model.md](./data-model.md) — tables, validation, state machine, relationships.
- [contracts/ocs-api.md](./contracts/ocs-api.md) — OCS endpoints, capability, admin settings API.
- [contracts/public-pages.md](./contracts/public-pages.md) — `/f/`, login link, public form, verify, status, decide pages.
- [contracts/events-notifications.md](./contracts/events-notifications.md) — events, audit lines, notifications, Activity, mail.
- [quickstart.md](./quickstart.md) — automated checks and live-instance scenarios.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature touches 5 components (`files_sharing`, `files`, `core`, `admin_audit`, settings UI) and is several thousand lines | Spec requires entry points in `/f/`, the login page and embedded widgets, plus audit logging | One monolithic PR would exceed reviewable size; mitigated by a discussion ticket and the 6-PR split in research R19 |
| Two secret types plus a confirmation step for every emailed link | Prevents self-approval via URL editing and decisions/verifications by mail scanners (spec deviations) | A single token with GET actions (PRD) lets the requester or a scanner decide |
| Intermediate `approving` state | First-decision-wins across all supported DBs while share creation does mail/HTTP work | DB transaction with row locks is not portable through the query builder and would hold locks across network calls |

### Discussion ticket

- Ticket: _pending — the contributor opens it in `nextcloud/server` before the first PR and adds the link here._
  The agent does not open it (AGENTS.md).

### PR series (research R19)

The implementation is left uncommitted in the working tree. The contributor creates the commits
(Conventional Commits, `Assisted-by: ClaudeCode:claude-opus-5-5` trailer, own `Signed-off-by` via
`git commit -s`) and opens the PRs in this order:

| PR | Scope | Tasks |
|----|-------|-------|
| 1 | `feat(files_sharing): request access to files and folders` — data model, service, local request and in-app decisions, master switch, Activity and audit | T001–T062 except T056 mail part, T059, T060; T114–T116, T122, T123 |
| 2 | `feat(files_sharing): decide access requests from email` — decider mail links, requester status page, withdraw, expiry | T056 (mail), T059, T060, T088–T099 |
| 3 | `feat(files_sharing): access requests from guests and federated users` — public form, verification, federated verifier, login link | T063–T079 |
| 4 | `feat(files_sharing): request more access on a share` — upgrade requests | T080–T087 |
| 5 | `feat(files_sharing): auto-approve access requests by rule` — folder rules | T100–T111 |
| 6 | `feat(files_sharing): admin settings and telemetry for access requests` — settings page, metrics, polish | T112, T113, T117–T121, T124–T132 |
