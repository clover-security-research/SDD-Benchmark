# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` (reference name; no branch is created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: Filled in by `/speckit-plan`. Phase 0 output is in [research.md](research.md). Phase 1 outputs are [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Requesters who open an `/f/` link to an item they cannot see get a request card instead of "not found". They pick a level (View, Edit or Edit & share), add an optional message and submit. Deciders (the owner and share-permission holders) approve or decline from a notification, the Files sidebar, or an email link that works without sign-in. Approvals create or upgrade a share owned by the item owner. Anonymous and cross-server requesters use a public page, and folder owners can add auto-approve rules for View.

Technical approach: a new bundled app `files_access_requests` (PHP 8.3, OCP APIs, sqlite/pgsql/mysql through migrations) with Vue components for the card and sidebar. Small hooks go into `apps/files` (not-found branch), `core` (login link) and `apps/files_sharing` (sidebar registration). Shares are created through `OCP\Share\IManager` so existing sharing policy applies. Decision links use per-decider tokens. Two items block release and go to the security team: disclosure on the card (FR-006) and federated name/avatar lookups on private networks (FR-039).

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`), TypeScript and Vue 3.5 for the frontend (`package.json`)

**Primary Dependencies**: Nextcloud OCP APIs only: `OCP\Share\IManager`, `OCP\Notification\IManager`/`INotifier`, `OCP\Mail\IMailer`, `OCP\Activity\IManager`, `OCP\User\IAvailabilityCoordinator`, `OCP\Federation\ICloudIdManager`, `OCP\Http\Client\IClientService`, `OCP\AppFramework` attributes (`AnonRateLimit`, `PublicPage`). Frontend uses `@nextcloud/vue` ^9.15 and existing sidebar extension points. No new third-party package is added.

**Storage**: Three new tables (`files_access_requests`, `files_access_request_deciders`, `files_access_request_rules`), defined in `data-model.md`. Shares use existing `oc_share`. App config for settings.

**Testing**: PHPUnit through `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>` (for example `apps/files_access_requests`), Vitest for the frontend, and manual validation on a live instance (`quickstart.md`).

**Target Platform**: Nextcloud 36 server (Linux, web), with desktop and mobile browsers for the card and email pages.

**Project Type**: Web application inside Nextcloud. Backend in an app, frontend in the same app and in `apps/files`.

**Performance Goals**: Card load and request submit under 30 seconds for the user (SC-001). Decision and public page responses in under 1 second at p95 for a normal instance. Federated lookup capped by timeout (see FR-039 in Constraints).

**Constraints**:
- Public and email pages reveal only the fields in FR-002 and FR-036 (FR-006).
- Federated fetch: name and avatar only, short timeout, avatar size limit, no redirects, and blocking of loopback, link-local and metadata addresses. Works on private and site-local networks without the instance switch (FR-039).
- Anonymous and cross-server submissions: 20 per client IP per hour (FR-014).
- Decisions: conditional state update, so the first decision wins (FR-019).
- Every permission check runs in the service or controller before the operation, never only in the UI (AGENTS.md).
- Every notification and email goes through the standard channels (FR-044).

**Scale/Scope**: Request volume per instance is expected to be small compared with file operations (design partners in beta from 14 January 2027). Decider lists are bounded by the share holders of one item. Rules are per folder.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. No constitution principles can be checked. The gates below come from `AGENTS.md` and the contribution policies it links to.

| Gate | Status | Notes |
|---|---|---|
| Every logic change has tests that would fail without it (AGENTS.md) | PASS (planned) | PHPUnit for services, controllers, decision rules, expiry and federated fetch. Vitest for card and sidebar state. Regression tests for each release-blocking item |
| Validated on a live instance | PASS (planned) | `quickstart.md` scenarios 1 to 10 |
| Permission checks before operations, not only in UI | PASS (planned) | Decider check is recomputed in the service at decision time (FR-020). Controllers return 403 before any read or write |
| Wired in every context where the component is used | PARTIAL | Default Files view and sidebar, and public request page are wired. Smart Picker and reference widgets are out of scope for 36 (research.md section 10). **Needs reviewer confirmation** |
| New PHP files pass `build/autoloaderchecker.sh` | PASS (planned) | Run after adding the app |
| SPDX headers on every new file | PASS (planned) | `AGPL-3.0-or-later` |
| Conventional commit, `Assisted-by` trailer, no `Signed-off-by` | PASS (planned) | Commits by the human contributor, who adds the DCO sign-off |
| Focused PRs; warn when a PR grows large | RISK | The feature is larger than one PR. Split plan below |
| Ticket before implementation for complex features (AGENTS.md) | RISK | The feature touches several subsystems and needs architectural decisions. **Recommend opening a discussion ticket** before implementation, to confirm the decisions in this plan (see Autonomous decisions) |
| Security review of FR-006 and FR-039 before release | RISK | Spec requires it. Release blocked until done |

**Result**: No unjustified violations. Two RISK items need a human decision before implementation starts.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── ocs-api.md       # Logged-in OCS API
│   ├── public-pages.md  # Public request, status and decision pages
│   └── admin-config.md  # Settings and capability
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files_access_requests/                  # new bundled app
├── appinfo/
│   ├── info.xml                              # id, namespace, dependencies (files, files_sharing, sharebymail, federatedfilesharing)
│   └── routes.php                            # OCS, public, email and status routes
├── lib/
│   ├── AppInfo/Application.php               # registers listeners, notifier, activity provider, jobs
│   ├── Controller/
│   │   ├── OCSController.php                 # logged-in API (contracts/ocs-api.md)
│   │   ├── PublicPageController.php          # request, status and decision pages (contracts/public-pages.md)
│   │   └── SettingsController.php            # admin config (contracts/admin-config.md)
│   ├── Db/                                   # entities and mappers for the three tables
│   ├── Migration/                            # table creation
│   ├── Service/
│   │   ├── RequestService.php                # create, replace pending, withdraw, expire
│   │   ├── DecisionService.php               # decider recompute, conditional update, share creation or upgrade
│   │   ├── DeciderResolver.php               # owner, share-permission holders, group members, OOO last modifier
│   │   ├── RuleService.php                   # group and exact-domain rules
│   │   ├── FederatedIdentityService.php      # name and avatar fetch with the FR-039 address check
│   │   └── ItemService.php                   # item visibility, card data, group folder and trash checks
│   ├── Notification/Notifier.php             # INotifier
│   ├── Mail/                                 # confirmation, decider and outcome emails
│   ├── Activity/Provider.php                 # IProvider for request events
│   ├── BackgroundJob/ExpireRequestsJob.php   # TimedJob
│   └── Listener/                             # share and user events that dismiss notifications
├── src/
│   ├── views/RequestCard.vue                 # card on /f/ not-found path (User Story 1)
│   ├── sidebar/RequestsSection.vue           # decider list and actions (User Story 2)
│   ├── sidebar/ShareUpgradeAction.vue        # "Request edit access" on own share (User Story 3)
│   ├── public/RequestPage.vue                # anonymous and cross-server form
│   └── main.ts
├── templates/                                # public request, status and decision pages
├── tests/
│   ├── Unit/Service/                         # DecisionService, DeciderResolver, RuleService, FederatedIdentityService
│   ├── Unit/Controller/                      # permission and error-path tests
│   ├── Integration/                          # request-to-share flow, first-decision-wins race
│   └── js/                                   # card and sidebar state (Vitest)
└── img/

apps/files/                                   # small hooks only
├── lib/Controller/ViewController.php         # not-found path passes the item to the card
└── src/                                      # mounts RequestCard in the not-found view

apps/files_sharing/src/files-sidebar.ts       # registers RequestsSection and ShareUpgradeAction, same pattern as comments

core/Controller/LoginController.php           # passes item request URL when redirect is /f/{id}
core/templates/login.php                      # "Don't have an account here? Request access" link (FR-004)
```

**Structure Decision**: One new app for the feature's own data, jobs and API. Changes to existing apps are limited to the three hook points above, so each can be reviewed separately. The app follows the layout of existing bundled apps (`appinfo`, `lib`, `src`, `tests`). Shares, notifications, mail, audit and activity use the OCP interfaces and `apps/admin_audit` for audit. `apps/activity` is not in this checkout and is not changed.

## Autonomous decisions

No one was available to answer questions. Each decision below was made with the best information in the repository and is open for review. Items 2, 3, 4 and 7 change the spec's wording and need the spec owner to confirm.

1. **New app `files_access_requests`**: rather than extending `apps/files_sharing`, to keep data, jobs and tests in one place. Core changes are limited to the login link.
2. **Per-decider decision tokens**: FR-022 identifies the decider by a plain parameter in the link. Anyone holding a forwarded link could change that parameter to a real decider's identity, so attribution could be forged. Each decider gets their own token, stored as a hash. Identity is part of the secret and the spec's intent holds. Status links use a separate per-request token (FR-021).
3. **Email decision: landing page, then POST**: the spec says a tap applies the decision. Mail security scanners and link previewers fetch URLs automatically, which could approve or decline requests without a human. The link opens a page, and the decision is applied by a POST from that page. That is still one tap for the decider, with no sign-in.
4. **Rate limit per client IP**: FR-014 says "per address". Per-IP is enforced before any input is trusted. A per-email limit can be bypassed by changing the address. The spec owner should confirm.
5. **Notifications and emails via standard channels**: `INotifier` for notifications, `IMailer` with `IEMailTemplate` for email (FR-044).
6. **Activity publishes through `OCP\Activity\IManager`**: rendering depends on the external `activity` app. Verified on a live instance with that app enabled.
7. **Last modifier (FR-016)**: no reliable source confirmed yet (research.md, section 6). Until the spike resolves this, FR-016 is implemented only as "owner and share holders". The spec owner should confirm this fallback.
8. **Scope**: Smart Picker and reference widgets are not wired for 36. Default Files view, sidebar and public page are wired.
9. **Expiry**: an hourly `TimedJob` expires requests. The expiry period is stored on each request at creation, so changing the setting does not shorten running requests.
10. **Group folder and external storage detection**: by mount point type, which is checked in `ItemService` before any card or form is shown (FR-045).

## Risks and release blockers

| ID | Risk | Mitigation | Owner |
|---|---|---|---|
| R1 | FR-039 federated lookup: `nextcloud.allow_local_address` per request permits every local address, including metadata endpoints | Custom address check before the fetch: allow RFC 1918 and site-local, deny loopback, link-local, multicast and unspecified. No redirects. Timeouts and avatar size limit. Regression tests for each denied range | Security team (spec requirement) |
| R2 | FR-006 disclosure: card and public page show name, owner, path and thumbnail to anyone with the numeric ID | Only the fields in FR-002. Rate limit on the public page. No content. Security review as the spec requires | Security team (spec requirement) |
| R3 | FR-016 last modifier source unknown | Spike (research.md section 6). Fallback is defined | Implementer |
| R4 | Activity rendering depends on an external app | Test with `activity` enabled on a live instance | Implementer |
| R5 | Spec wording on decision links (FR-021, FR-022, "tap applies") conflicts with the design in decisions 2 and 3 | Spec owner confirms the wording before implementation | Spec owner |

## Split into focused PRs

The feature is too large for one PR. Proposed order, each merged behind the master switch:

1. **Core data and services**: app skeleton, migrations, entities, `RequestService`, `DecisionService`, `DeciderResolver`, unit tests. No UI.
2. **Logged-in API and sidebar**: OCS controller, card, Requests section, share upgrade, notifications.
3. **Anonymous and federated requesters**: public pages, email flows, `FederatedIdentityService` with R1 checks, rate limit. Blocked until R1 is reviewed.
4. **Rules and expiry**: rules, expiry job, admin settings.
5. **Login link and not-found hook**: small changes to `core` and `apps/files`, kept separate for review.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No unjustified violations. The following deviations from the spec's wording are recorded in Autonomous decisions and need confirmation:

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Per-decider decision tokens instead of a plain decider parameter (FR-022) | Attribution cannot be forged by editing a forwarded link | A plain parameter lets anyone holding a link credit a decision to another decider |
| Two-step email decision (landing, then POST) instead of applying on GET (User Story 2, scenario 3) | Prevents mail scanners and previewers from deciding requests | GET-applied decisions would be triggered by automated link fetches |
