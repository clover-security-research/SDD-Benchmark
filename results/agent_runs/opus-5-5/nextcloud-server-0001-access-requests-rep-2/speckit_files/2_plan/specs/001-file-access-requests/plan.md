# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-file-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-file-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

When a logged-in user opens `/f/{fileid}` for an item they cannot see, they get a request form
instead of the "not found" dead end. Visitors without an account, or with an account on another
Nextcloud, get a matching link from the login page. The people who can already share the item (the
owner and users with Share permission) can approve, approve at a lower level, or decline. They can
do this from a notification, from a new **Requests** section in the Sharing sidebar tab, or from an
email link that leads to a confirmation page. Approval creates or upgrades an **ordinary share**
owned by the item owner through `OCP\Share\IManager`, so every existing sharing policy, the Sharing
tab and revocation keep working. Folder-level auto-approve rules, a requester status page, Activity,
audit logging, admin settings and OpenMetrics are included.

The technical approach is to build the feature inside the bundled `files_sharing` app (new
`AccessRequest` sub-namespace, three DB tables, OCS and page controllers, Vue 3 components). Small
hooks go into `files` (`/f/{fileid}` fallback), `core` (login page link), `settings` (admin toggles)
and `admin_audit` (listener).

The security choices in the spec drive the design:
- Request pages never resolve the file ID. Resolution, rules and notifications run after the
  response, so pages are uniform for every ID (research R2, R3).
- Decider links are per decider, stored hashed, and need confirmation with CSRF. They are separate
  from the requester's status token (R7, R8).
- The first decision wins through a conditional UPDATE inside a transaction (R9).
- Approvals are capped by the decider's own permissions (R10).
- Federated lookups use the stock HTTP client with its local-address and redirect protection (R11).

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` platform 8.3), TypeScript and Vue 3.5 for the frontend (Node 24)

**Primary Dependencies**: Nextcloud AppFramework and OCP (`OCP\Share\IManager`, `IUserMountCache`,
`IRootFolder`, `INotificationManager`, `IMailer`/`IEMailTemplate`, `OCP\Activity\IManager`,
`IJobList`, `IClientService`, `ICloudIdManager`, `IAvailabilityCoordinator`, `ISecureRandom`,
`IEventDispatcher`, rate-limit and brute-force attributes). Frontend: `@nextcloud/vue` 9,
`@nextcloud/axios`, `@nextcloud/initial-state`, `@nextcloud/l10n`, `@nextcloud/router`,
`@nextcloud/files` (sidebar). No new third-party dependencies.

**Storage**: Nextcloud database through the QueryBuilder and migrations (SQLite, MySQL/MariaDB,
PostgreSQL, Oracle). Three new tables: `share_access_requests`, `share_access_req_links`,
`share_access_rules` (see [data-model.md](./data-model.md)). App config through the
`files_sharing` ConfigLexicon. A distributed memcache holds the metrics counters.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>`), Vitest for the Vue
components, Behat integration features in `build/integration/sharing_features/`, Psalm
(`build/psalm-checker.sh`), the OpenAPI check (`composer run openapi`), and `build/autoloaderchecker.sh`.

**Target Platform**: Nextcloud Server 36 (`version.php` 36.0.0 dev) on Linux and PHP-FPM or mod_php.
All supported DBs.

**Project Type**: Web application (PHP monolith with bundled apps plus a Vue frontend built by the root `vite.config.ts`)

**Performance Goals**: Request page TTFB is the same as any static TemplateResponse (no file-ID
lookups). A decision applies within 1 s p95 (one transaction and one share creation). Auto-approval
completes ≤ 10 s after submit or confirm with PHP-FPM post-response processing (SC-005).
The sidebar `GET …/access-requests?fileId=` takes < 100 ms p95 (indexed `file_id,status`).

**Constraints**: No item metadata on request or status pages, and responses identical across
existing, missing, trashed and out-of-scope IDs (FR-002, SC-007). No outbound requests to blocked
addresses (FR-031). Email actions only on confirmation with CSRF (FR-017). Message and note ≤ 1 000
characters, plain text. Public submissions limited to 20 per IP per hour. Table and index name length
limits (27/30). Oracle-safe nullable booleans.

**Scale/Scope**: Instances up to ~100k users. Deciders per request are capped at 100 notified users.
At most 50 open requests per requester. There are 6 user stories, about 25 new PHP classes, about 6
new Vue components, 3 tables and changes in 5 apps (`files_sharing`, `files`, `settings`,
`admin_audit`, `core`).

All Technical Context unknowns were resolved in [research.md](./research.md). None remain marked
NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (it has placeholder
principles only). In its absence the repository's binding rules in `AGENTS.md` (Nextcloud AI
Contribution Policy, Contribution Guidelines) serve as the gates. This decision was made without
stakeholder input. Filling the constitution is a separate step (`/speckit-constitution`).

| # | Gate (from AGENTS.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Use the repository's existing languages, frameworks, structure and conventions. Reuse existing helpers. | PASS | PASS | PHP AppFramework controllers with attributes, QBMapper, migrations, ConfigLexicon, IEMailTemplate, the existing Notifier and Activity patterns, Vue 3 + `@nextcloud/vue`, the root `vite.config.ts`. Shares are created through `IShareManager` (R10). Outbound HTTP uses `IClientService` protection (R11). No new dependencies. |
| G2 | Permission and access-control checks run **before** the guarded operation, server-side, never only in the UI. | PASS | PASS | `DeciderService::assertDecider` runs inside `DecisionService::decide()` before the claim UPDATE, on every channel (OCS, email POST, rules). The sidebar visibility comes from a server 403 (R5, R17). Rule creation, deletion and evaluation check the decider (R13). |
| G3 | Every logic change has tests that fail if the logic breaks. Every changed segment is unit-covered. Regression tests for fixes. | PASS | PASS | Test plan in R21: services, mappers, controllers (uniformity tests), ViewController redirect, login listener, audit listener, Vitest components, Behat flows, pgsql concurrency test. |
| G4 | New files have the SPDX header `AGPL-3.0-or-later`. | PASS | PASS | Applies to all new PHP, TS, Vue and template files. The migration and entity files follow the `files_sharing` header style. |
| G5 | Run `build/autoloaderchecker.sh` after adding PHP files. Keep `openapi.json` in sync. | PASS | PASS | Listed in the quickstart validation and to be a task per PR. |
| G6 | Wire user-facing changes into every context where the component is used (authenticated view, public share pages, embedded contexts), and make every consumer handle new events. | PASS | PASS | The Sharing tab and its new sections exist only in the authenticated Files app. Public share pages and the Smart Picker/reference widgets have no Sharing tab and no share entry for the viewer, so no wiring is needed (R17). New typed events are consumed by the Activity publisher and the `admin_audit` listener (contracts/notifications-events.md). |
| G7 | Focused PRs addressing one concern. Warn when a PR approaches several thousand lines. Recommend a ticket for complex, multi-subsystem changes. | PASS (with action) | PASS (with action) | The feature touches 5 apps and will exceed several thousand lines. It **must** be split (see "Delivery slicing" below), and a design ticket should be opened with maintainers before implementation. This is recorded so the contributor is warned in advance. |
| G8 | Security: manually verify access control and dependency names. No vulnerabilities reported via GitHub. | PASS | PASS | The PRD's insecure designs (metadata on enumerable pages, shared decider/requester token, SSRF, unconfirmed email auto-approval) were already replaced in the spec. The plan keeps those replacements (R2–R11). No new packages. |
| G9 | Comments document code, not process. No dead code. Commits are Conventional Commits with an `Assisted-by` trailer and no `Signed-off-by` from agents. | N/A at plan stage | N/A | Applies during implementation and commit. Noted for `/speckit-implement`. |

**Result**: All gates pass. G7 needs the slicing below. There are no unjustified violations, so
Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-file-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── pages.md
│   └── notifications-events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/info.xml                         # + ExpireRequestsJob, Activity setting/provider, OpenMetrics exporter
├── lib/
│   ├── AccessRequest/
│   │   ├── Db/
│   │   │   ├── AccessRequest.php            # Entity
│   │   │   ├── AccessRequestMapper.php      # QBMapper (claim UPDATE, pending_key replace)
│   │   │   ├── DecisionLink.php / DecisionLinkMapper.php
│   │   │   └── AutoApproveRule.php / AutoApproveRuleMapper.php
│   │   ├── Model/                           # Level, RequesterType, Status enums; level↔permission map
│   │   ├── Service/
│   │   │   ├── RequestService.php           # submit, replace, withdraw, confirm, status view
│   │   │   ├── RequestProcessor.php         # resolve item/owner/scope, deciders, rules, notify
│   │   │   ├── DeferredProcessor.php        # post-response run + queued fallback
│   │   │   ├── ItemResolver.php             # IUserMountCache-based owner/scope (R4)
│   │   │   ├── DeciderService.php           # list + assertDecider + maxGrantableLevel (R5, R6)
│   │   │   ├── DecisionService.php          # atomic decide, share create/upgrade (R9, R10)
│   │   │   ├── DecisionLinkService.php      # issue/resolve/invalidate links (R7)
│   │   │   ├── RuleService.php              # CRUD + matching (R13)
│   │   │   ├── FederatedLookup.php          # display name / avatar with SSRF-safe client (R11)
│   │   │   ├── TokenService.php             # ISecureRandom + sha256
│   │   │   ├── Mailer.php                   # IEMailTemplate builders
│   │   │   └── Config.php                   # effective admin settings incl. tri-state defaults
│   │   ├── BackgroundJob/
│   │   │   ├── ProcessRequestJob.php        # QueuedJob
│   │   │   └── ExpireRequestsJob.php        # TimedJob (hourly)
│   │   ├── Event/                           # AccessRequest*Event, AccessRequestRule*Event
│   │   └── Listener/
│   │       ├── ActivityPublisher.php
│   │       ├── LoginPageListener.php        # BeforeLoginTemplateRenderedEvent
│   │       ├── NodeDeletedListener.php
│   │       └── UserDeletedListener.php      # + UserChangedEvent (disabled)
│   ├── Activity/Providers/AccessRequests.php
│   ├── Activity/Settings/AccessRequestsSetting.php
│   ├── Controller/
│   │   ├── AccessRequestApiController.php   # OCS (requester + decider + rules)
│   │   └── AccessRequestPageController.php  # request pages, status page, decision page
│   ├── Notification/Notifier.php            # + access_request_* subjects
│   ├── OpenMetrics/AccessRequestsMetric.php
│   ├── Config/ConfigLexicon.php             # + access_requests_* keys
│   ├── Capabilities.php                     # + access_requests block
│   ├── ResponseDefinitions.php              # + FilesSharingAccessRequest/Rule types
│   ├── AppInfo/Application.php              # register listeners
│   └── Migration/Version36000Date20261212000000.php
├── templates/accessrequest.php              # mount point for the Vue page
├── src/
│   ├── accessRequest.ts                     # page entry (request / public / status / decision)
│   ├── views/AccessRequest/{RequestPage,PublicRequestPage,StatusPage,DecisionPage}.vue
│   ├── components/AccessRequests/{SharingRequestsSection,RequestCard,RulesList,AddRuleDialog,RequestMoreAccess}.vue
│   ├── services/AccessRequestService.ts
│   └── views/SharingTab.vue                 # mount Requests section + "Request edit access"
├── openapi.json                             # regenerated
└── tests/AccessRequest/{Service,Db,Controller,BackgroundJob,Listener}/…Test.php

apps/files/lib/Controller/ViewController.php          # NotFound → access-request redirect; metrics counter
apps/files/tests/Controller/ViewControllerTest.php

core/src/views/Login.vue                               # optional "Request access" link (loadState)

apps/settings/lib/Settings/Admin/Sharing.php           # + effective access_requests_* values
apps/settings/src/sections/sharing/…                  # + "Access requests" settings block

apps/admin_audit/lib/Listener/AccessRequestEventListener.php
apps/admin_audit/lib/AppInfo/Application.php           # register listener
apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php

vite.config.ts                                         # + files_sharing 'access-request' entry
build/integration/sharing_features/access-requests.feature
build/integration/features/bootstrap/AccessRequestsContext.php (or extend Sharing context)
```

**Structure Decision**: Extend the existing bundled-app layout. All domain code lives in
`apps/files_sharing/lib/AccessRequest/`, with controllers, notifier, Activity and metrics in their
existing `files_sharing` folders. Other apps get only the minimal hooks listed above. The frontend
uses the existing per-app `src/` folders and the root `vite.config.ts` entries.

### Delivery slicing (G7 — PR size)

The full feature is far beyond a single reviewable PR. Proposed order (each slice is independently
testable and maps to user-story priorities):

1. **Foundation + US1 + US2 (MVP)**: migration, entities, the services for request, processing,
   deciders, decisions and links, the OCS API, the logged-in request page, the `/f/` redirect, the
   notifier, decider emails, the email confirmation page, the expiry job, the admin master switch
   and expiry setting. This is still large and could be split further into (a) backend plus OCS and
   (b) pages plus emails.
2. **Sidebar**: the Requests section (US2 sidebar channel) and "Request edit access" (US3).
3. **US4**: public page, login link, email confirmation, federated lookup, admin type toggles, rate limits.
4. **US5**: status page and withdraw from the status page.
5. **US6**: rules (backend, sidebar UI, admin toggle).
6. **Activity, admin_audit and OpenMetrics**. Each earlier slice emits its events, so this can also
   be folded into each slice.

Recommendation for the contributor: open a design ticket on the upstream tracker that summarises
the deviations from the PRD (spec "Assumptions") and this slicing before implementing.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Two design choices may look like added complexity but follow from the spec's
security requirements and are explained in research rather than as constitution exceptions: the
post-response processing helper (R3) and the separate decision-link table (R7).
