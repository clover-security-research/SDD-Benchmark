# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` (per `setup-plan.sh`; the worktree is currently on a detached HEAD and no branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Phase 0**: [research.md](research.md) | **Phase 1**: [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

## Summary

Users who open a `/f/{fileid}` link to an item they cannot see currently hit a "not found" dead end. This
feature replaces that dead end with a request card. Signed-in users, signed-out visitors (by email) and
users on other Nextcloud servers (by Federated Cloud ID) can ask for access at View, Edit or Edit & share.
Deciders (the owner and anyone with Share permission) approve, approve lower, or decline from a
notification, the Files sidebar, or an email link that works without signing in. Approval creates an
ordinary share on behalf of the owner. Folder rules can auto-approve View requests.

Technical approach (from [research.md](research.md)): build inside `apps/files_sharing` on existing
OCP services (share manager, notifications, mail, activity, audit, preview, federation, rate limiting,
out-of-office). Two tables hold requests and folder rules. Decider links carry the single request token
plus an HMAC over the decider and action, so the decider identity cannot be edited (FR-018). Decisions
are committed by a conditional update in a transaction, so the first decision wins (FR-020). Private
network federated lookups use a per-host allowlist and the per-request `allow_local_address` option, with
redirects disabled (FR-026). Public and email pages are server-rendered. The card, sidebar and admin form
are Vue 3 components.

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`); TypeScript 5 and Vue 3.5 for frontend (`package.json`)

**Primary Dependencies**: Nextcloud server OCP APIs: `Share\IManager`, `Files\IRootFolder`, `Notification\INotificationManager`, `Mail\IMailer`, `Activity` manager, `IPreview`, `Federation\ICloudIdManager`, `Http\Client\IClientService`, `User\IAvailabilityCoordinator`, `Security\RateLimiting\ILimiter`, `Security\ICrypto`, `Log\Audit\CriticalActionPerformedEvent`. Frontend: `@nextcloud/vue` ^9.15, Vite. No new third-party packages.

**Storage**: Two new tables, `files_sharing_access_requests` and `files_sharing_request_rules` (see [data-model.md](data-model.md)). App config for settings. Existing `oc_share` rows for resulting shares.

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/files_sharing/tests/AccessRequest`; Vitest (`npm test`); Playwright (`npm run playwright`) for the end-to-end scenarios; `build/autoloaderchecker.sh` for new PHP files.

**Target Platform**: Nextcloud 36 server (`files_sharing` `info.xml` requires `min-version="36"`), desktop and phone-sized browsers, email clients on phones for decisions (SC-003).

**Project Type**: Web application feature inside an existing Nextcloud app (server PHP + Vue frontend).

**Performance Goals**: Card data and public page render without a remote call, except the federated detail lookup at submission (FR-025). Decision commit completes in one transaction. Median request-to-decision is measured in beta, not enforced (SC-005). No numeric latency target is in the spec.

**Constraints**: Permission check before every operation (AGENTS.md). Public submissions ≤ 20 per IP per hour (FR-013). Private-network lookups only for allowlisted hosts (FR-026). Decider identity in email links tamper-proof (FR-018). Works on SQLite, MySQL/MariaDB and PostgreSQL. Shares must respect instance sharing policy (FR-023).

**Scale/Scope**: One request per requester per item (FR-009). Expected volume is far below share volume, but public submissions are unauthenticated and rate-limited. Three levels; three requester types; three decision actions; two new tables; one background job; about 15 routes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principles
`[PRINCIPLE_1_NAME]` and so on), so it contributes no ratified principles. The gates below come from
`AGENTS.md` and the spec's own checklist notes.

| Gate | Source | Pre-design | Post-design |
|---|---|---|---|
| Feature stays within `files_sharing` with small, scoped changes to `apps/files` and the login flow | Spec A-1, AGENTS.md "focused, scoped pull requests" | PASS | PASS |
| Access checks run before each operation, not only in the UI | AGENTS.md | PASS: every route in `contracts/http.md` lists its check | PASS |
| Every logic change ships with tests that fail without it, including the decision race and HMAC | AGENTS.md "Tests" | PASS: test plan in research R25 and quickstart §3 | PASS |
| New PHP files checked with `build/autoloaderchecker.sh` | AGENTS.md | PASS: in quickstart §3 | PASS |
| Live-instance validation with contributor steps | AGENTS.md | PASS: [quickstart.md](quickstart.md) | PASS |
| AI disclosure in PR; `Assisted-by` trailer; no `Signed-off-by` added by the agent | AGENTS.md | PASS: noted in quickstart §5 | PASS |
| Recommend a ticket before implementation (multi-subsystem, architectural decisions) | AGENTS.md | FLAG: recommended, see "Delivery plan" | FLAG |
| Warn when the PR is too large | AGENTS.md | FLAG: estimated size exceeds a single PR; split proposed | FLAG |
| Security-sensitive decisions reviewed by the security team | Spec A-4, A-5, checklist notes, AGENTS.md "Security" | FLAG: R6, R11, R13 | FLAG |

**Result**: No unjustified violations. Three items are flagged, not failed: ticket recommendation, PR size,
and the required security-team review. None blocks the design; all three are actions for the contributor
(see Delivery plan).

## Decisions taken without clarification

No one could answer questions, so these choices were made here and are recorded for review.

1. **Home**: `apps/files_sharing`, not a new app (spec A-1). See research R1.
2. **Login link**: provided by an alternative-login provider, not a core template change. If the
   rendering does not fit the spec's text link, a small core template change follows as its own PR (R20).
3. **Master switch default and channels**: all on by default, expiry 30 days (R21, contracts/admin-config).
4. **Off switch scope**: turning the master switch off stops new requests and offers, but pending requests
   remain decidable so they are not stranded (contracts/admin-config).
5. **Decider link identity**: HMAC over token, decider UID, action, via `ICrypto::calculateHMAC`. Keeps
   the single-token rule of FR-034 (R6). Needs security review.
6. **Email decision flow**: GET shows a confirmation page, POST commits, so link scanners cannot decide (R14).
7. **Public lookup limits**: submit 20/h per IP (spec); page and thumbnail 120/h per IP (not specified;
   needs security review, A-5) (R13).
8. **Allowlist**: admin-maintained exact-host allowlist in app config, empty by default, redirects disabled
   for lookups (R11).
9. **Last-modified fallback for out-of-office** (FR-015): data source to be confirmed in implementation; if
   no reliable source exists, the gap is documented in the PR rather than guessed (R12).
10. **Group-folder detection** by mount type, with the exact string confirmed in implementation (R23).
11. **Upgrade semantics**: approval raises the existing share in place, never creates a second one (FR-010).
12. **Superseded requests**: a new request from the same requester marks the old one `superseded`, so
    the history stays visible in Activity (data-model state table).
13. **Auto-approve rules** match ancestors by folder ID, case-insensitively for domains (data-model rules).

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md                              # feature specification (input)
├── plan.md                              # this file (/speckit-plan output)
├── research.md                          # Phase 0 output
├── data-model.md                        # Phase 1 output
├── quickstart.md                        # Phase 1 output
├── contracts/
│   ├── http.md                          # routes and access classes
│   ├── notifications-activity-audit.md  # events, audit operations, emails
│   └── admin-config.md                  # app config keys and validation
├── checklists/requirements.md           # spec quality checklist (existing)
└── tasks.md                             # NOT created here (/speckit-tasks)
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/
│   ├── info.xml                         # background job, activity setting, admin section (R21)
│   └── routes.php                       # signed-in, public, decision and admin routes
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessRequestService.php     # create, decide, withdraw, expire; transactions (R7)
│   │   ├── DeciderResolver.php          # owner + Share holders + out-of-office modifier (R5, R12)
│   │   ├── ShareCreator.php             # approval → user/email/remote share on owner's behalf (R8, R9)
│   │   ├── DecisionSigner.php           # HMAC for decider links (R6)
│   │   ├── RequesterResolver.php        # cloud ID validation, detail lookup, allowlist (R10, R11)
│   │   ├── AutoApproveMatcher.php       # group and domain rules (see data-model rules section)
│   │   ├── ItemResolver.php             # ID lookup for public pages, trash and group folder checks (R3, R4, R23)
│   │   ├── Model/AccessRequest.php      # entity, state constants
│   │   ├── Model/AutoApproveRule.php    # entity
│   │   ├── AccessRequestMapper.php      # QBMapper, conditional state update
│   │   ├── AutoApproveRuleMapper.php    # QBMapper
│   │   ├── Notification/AccessRequestNotifier.php   # INotifier (R15)
│   │   ├── Mail/AccessRequestMailer.php             # IMailer (R16)
│   │   ├── Login/AlternativeLoginProvider.php       # IAlternativeLoginProvider (R20)
│   │   └── Thumbnail.php                # 256 px preview or type icon (R18)
│   ├── Activity/Providers/AccessRequests.php        # Activity provider (R17)
│   ├── Activity/Settings/AccessRequests.php         # Activity setting (R17)
│   ├── BackgroundJob/ExpireAccessRequestsJob.php    # TimedJob (R19)
│   ├── Controller/AccessRequestController.php       # signed-in routes
│   ├── Controller/AccessRequestPublicController.php # public request page, status, thumbnail
│   ├── Controller/AccessRequestDecisionController.php # email decision confirm and POST
│   ├── Controller/AccessRequestAdminController.php  # admin settings
│   ├── Config/ConfigLexicon.php         # new keys (edit, R21)
│   ├── Settings/AccessRequests.php      # admin section (R21)
│   ├── Migration/Version36000Date<timestamp>.php    # two tables (R22)
│   └── AppInfo/Application.php          # registration of listeners, notifiers, providers (edit)
├── src/
│   ├── components/AccessRequests/       # shared: request form, level picker, state badge
│   ├── views/AccessRequestCard.vue      # card shown in Files not-found view (FR-001)
│   ├── components/AccessRequests/SidebarRequests.vue   # sidebar Requests section (FR-019)
│   ├── components/AccessRequests/RulesList.vue         # rules under Requests (FR-031)
│   └── settings/AccessRequestsAdmin.vue               # admin form (R21)
├── templates/accessrequests/
│   ├── public-request.php               # request page on guest layout
│   ├── status.php                       # status page (FR-035)
│   ├── decide-confirm.php               # email decision confirmation (R14)
│   └── gone.php                         # "no longer open" page (FR-037)
└── tests/AccessRequest/
    ├── Unit/                            # matcher, signer, state transitions, decider set, level mapping
    ├── Integration/                     # share creation, decision race, upgrade, rules, expiry
    └── Controller/                      # access checks, rate limits, public and decision routes

apps/files/
├── src/views/FilesList.vue              # not-found view mounts AccessRequestCard (edit, R2)
└── lib/Controller/ViewController.php    # no behaviour change expected; verified only

core/templates/login.php                 # only if alt-login rendering is insufficient (R20; separate PR)
```

**Structure Decision**: Everything lives in `apps/files_sharing` under `lib/AccessRequest/` (domain
logic, storage, notifications, mail, login), with controllers, templates and the Vue components in the
app's existing directories. Only the Files not-found view changes in `apps/files`. The login link uses
the existing alternative-login mechanism. No new app, no new external dependency. This follows the
existing `files_sharing` layout (`lib/Controller`, `lib/Notification`, `lib/Activity/Providers`,
`lib/BackgroundJob`, `lib/Migration`, `src/`, `templates/`, `tests/`).

## Delivery plan

**Ticket first.** The feature crosses subsystems (sharing, Files UI, login, mail, federation, admin,
audit), needs architectural decisions (R6, R11) and has open points (R12, R20, R23). AGENTS.md recommends
a discussion ticket before code. Recommended ticket content: this plan, the open items list in
research.md, and the security questions in "Review items" below.

**Expected size.** This is well beyond a single reviewable PR: several thousand changed lines including
tests and frontend. Proposed split, each PR a self-contained concern:

1. **Schema and domain core**: migration, entities, mappers, state machine, `ItemResolver`, `DeciderResolver`,
   `ShareCreator`, `DecisionSigner`, config keys, audit and activity constants. Unit and integration tests. No UI.
2. **Signed-in request flow**: signed-in routes, card data, `/f/` not-found card in Files, decisions from the
   sidebar, withdrawal, notifications for deciders and requesters, Activity provider.
3. **Email and public flow**: public request page and thumbnail, status page, email decisions with the
   HMAC confirm page, mailer, alternative-login link, rate limits and brute-force protection.
4. **Federated requests**: `RequesterResolver` lookup, allowlist, remote share on approval.
5. **Rules, expiry and admin**: auto-approve rules and their UI, expiry job, admin settings section.

Each PR states the AI tool use in its description, carries the `Assisted-by` trailer, and leaves
`Signed-off-by` to the contributor (`git commit -s`).

## Review items (security team, before PR 3 and PR 4)

- **R6**: decider link integrity. Confirm the HMAC scheme and the decision-time permission re-check.
- **R11**: private-network lookups. Confirm the per-request `allow_local_address` use, the disabled
  redirects, and that the allowlist is an exact-host match.
- **R13 / A-5**: public page enumeration by sequential file ID. Confirm the per-IP limits or decide
  whether a token-based public page is needed. This plan keeps the ID-addressed page the spec requires.

## Risks

- **Alternative-login rendering** may not fit the text-link requirement (R20). Fallback: small core template change.
- **Last-modifier source** for out-of-office (R12) may not exist as a reliable API. Fallback: document the gap.
- **Group-folder detection** (R23) depends on a mount type string from an app outside this repository.
- **Decision race** behaves differently on SQLite (no row lock). The conditional update is portable, but the
  test must run on PostgreSQL too (quickstart S7).

## Complexity Tracking

> Constitution has no ratified principles, so only AGENTS.md and spec-driven complexity is recorded.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two new tables | Requests and folder rules need persistence and a state machine (FR-009, FR-020, FR-027) | Storing requests in share rows or app config would break the state machine and the one-pending rule |
| Per-decider signed links (HMAC) | FR-018 requires tamper-proof decider identity while FR-034 requires one token | A single unsigned link cannot identify the decider; per-link stored tokens would add a table and break FR-034 |
| Private-network lookup exception (per-host, `allow_local_address`) | FR-026 and SC-007 require it without the global setting | Enabling `allow_local_remote_servers` is explicitly ruled out by the spec |
| Public, ID-addressed page with rate limits | FR-003 requires the page addressed by item ID (A-5 accepts the exposure with mitigation) | A token-based public page would deviate from the PRD; kept as a security-review follow-up |
