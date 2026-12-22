# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a new bundled, disabled-by-default app `datarooms` that turns a Nextcloud folder into a virtual data room: deal-team roles, bidder groups with per-folder View/Download grants, email-code + NDA sign-in for external visitors, a server-rendered watermarked page viewer and watermarked PDF downloads, a numbered room index (PDF/XLSX), bidder self-service teams, deal-team activity with CSV export, a signed activity webhook and automatic closing at the bid deadline.

Technical approach (details in [research.md](./research.md)):

- The room reaches its folder through **one link share created by the opener via the normal share manager** (permission checks preserved, A-1) whose password is random and never disclosed; visitors never receive that share's token or session (A-3). All visitor access goes through room controllers guarded by a fail-closed `VisitorContextMiddleware` and a single `GrantResolver`.
- Pages are rasterised with Imagick; only un-watermarked intermediates are cached in app data, keyed by file id + etag; the personal watermark is composited per request (A-4).
- Every visitor-visible identifier is a random per-room public id (A-6); invisible and foreign resources produce byte-identical not-found responses (FR-016).
- Webhooks use the core HTTP client with local-address blocking + DNS pinning, no redirects, and an instance-admin allowlist of private origins (A-8).

## Technical Context

**Language/Version**: PHP 8.3 (server, `composer.json` platform), TypeScript + Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud AppFramework/OCP (Share `IManager`, `IRootFolder`, `IAppData`, `IConversionManager`, `IMailer`, `IThrottler`/`#[BruteForceProtection]`, `ILimiter`/`#[AnonRateLimit]`, `IHasher`, `ICrypto`, `ISecureRandom`, `IClientService`, `IRemoteHostValidator`, `IJobList`, `ICacheFactory`, `ILockingProvider`, Activity `IManager`, Notification `IManager`, `CriticalActionPerformedEvent`, `IDelegatedSettings`, config lexicon); PHP `ext-imagick` (+ Ghostscript) for rendering; `ext-zip`/`ext-xmlwriter` for XLSX; `@nextcloud/vue` 9, `@nextcloud/files`, `@nextcloud/axios`, `@nextcloud/router`, `@nextcloud/initial-state`, `@nextcloud/l10n` built by the root `vite.config.ts`. **No new third-party packages.**

**Storage**: Nextcloud database via app migrations (9 tables, see [data-model.md](./data-model.md)); `IAppData` for un-watermarked render cache; distributed memcache for the computed index; core `oc_share` for the room link share.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/datarooms/tests`), Vitest (`*.spec.ts`), Behat API suite `build/integration/datarooms_features`, psalm (`psalm.xml`), OpenAPI checker (`build/openapi-checker.sh`), `build/autoloaderchecker.sh`.

**Target Platform**: Nextcloud server 36 on Linux (Apache/nginx + PHP-FPM), cron background jobs every 1–5 minutes; modern evergreen browsers for deal team and visitors.

**Project Type**: Web application — bundled Nextcloud app (PHP backend + Vue frontend) inside the server monorepo.

**Performance Goals**: First page of a 300-page document in < 2 s p95 with 40 concurrent visitors from different groups (SC-002); activity visible within 1 min (SC-005); closing effective within 5 min of the deadline, removal/manual close on the next request (SC-006).

**Constraints**: Zero leakage across bidder groups on any path (SC-003); every served page/PDF carries the requester's own identity, no watermarked artefact is ever cached or shared (SC-004); sign-in responses indistinguishable for invited/uninvited addresses (SC-008); 12 h visitor sessions; webhook SSRF protection; app ships disabled.

**Scale/Scope**: Per room ≤ 50 bidder groups × ≤ 25 participants (defaults, configurable); rooms of a few thousand documents; documents up to 1,000+ pages; 8 user stories, ~60 functional requirements.

No `NEEDS CLARIFICATION` items remain; every open point was decided in [research.md](./research.md) (R-01 … R-21).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding project rules are those in `AGENTS.md` (Nextcloud AI contribution policy and repository requirements); they are used as the gates.

| Gate (from AGENTS.md) | Pre-research | Post-design | How the design satisfies it |
|---|---|---|---|
| Use existing languages, frameworks, structure, helpers | PASS | PASS | App layout mirrors `files_reminders`/`webhook_listeners`; only OCP APIs and already-required PHP extensions; no new packages (R-01, R-11, R-12) |
| Verify dependencies against real registries; no hallucinated packages | PASS | PASS | No new dependency introduced; Imagick already used by core previews; all OCP interfaces verified in `lib/public` |
| Permission/access checks run server-side **before** the guarded operation | PASS | PASS | `RoomPermissionService::require()` first in every deal-team action; `VisitorContextMiddleware` + `GrantResolver` before any read/render (R-06, R-09, R-18) |
| Wire user-facing functionality in every relevant context | PASS | PASS | Files action (authenticated view), deal-team app page, visitor public page; intentionally not offered on public share pages / Smart Picker, recorded in R-19 |
| Tests for every logic change (behaviour, error paths, regressions) | PASS | PASS | Unit + DB + Behat + Vitest planned per story; table-driven role×action and access-path matrices (R-20) |
| License headers (SPDX AGPL-3.0-or-later) on all new files; run `build/autoloaderchecker.sh` for new PHP files | PASS | PASS | Included in structure and quickstart |
| Conventional commits with `Assisted-by` trailer, no agent `Signed-off-by` | PASS | PASS | Applies at implementation time; noted for tasks |
| Focused PRs; warn when approaching several thousand lines; open a ticket first for multi-subsystem features | **WARN** | **WARN** | The full feature is far larger than one reviewable PR. Mitigation: open a discussion ticket before implementation and deliver as 7 stacked PRs by user story (R-21). Not a blocking violation, recorded in Complexity Tracking |
| Security reports never via GitHub issues | N/A | N/A | Design-level security decisions (A-1, A-3, A-4, A-8) are in the spec; any vulnerability found during implementation goes to the contributor for HackerOne |
| Live-instance validation with concrete steps for the contributor | PASS | PASS | [quickstart.md](./quickstart.md) |

Result: **PASS with one recorded warning** (PR size). No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── deal-team-api.md # Deal-team, admin settings, binary deal-team routes
│   ├── visitor-api.md   # Visitor page, sign-in, NDA, documents, My team
│   └── webhook-event.md # Webhook delivery, headers, payload schema
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
apps/datarooms/
├── appinfo/
│   ├── info.xml                       # id datarooms, NC 36, <lib>imagick</lib>, background jobs, activity, settings, navigation
│   └── routes.php                     # only if needed beyond #[ApiRoute]/#[FrontpageRoute] attributes
├── composer/                          # generated autoloader (as in other bundled apps)
├── img/app.svg, app-dark.svg
├── lib/
│   ├── AppInfo/Application.php        # registrations: listeners, middleware, config lexicon, notifier, setup check
│   ├── Attribute/VisitorRoute.php
│   ├── Middleware/VisitorContextMiddleware.php
│   ├── Controller/
│   │   ├── RoomApiController.php            # rooms, state, transfer, reconnect, delete
│   │   ├── MemberApiController.php          # deal team
│   │   ├── BidderGroupApiController.php     # groups + grants
│   │   ├── ParticipantApiController.php     # deal-team side participants
│   │   ├── IndexApiController.php           # index, reorder, tree, preview-as-group
│   │   ├── ActivityApiController.php        # activity list
│   │   ├── WebhookApiController.php         # webhook config + test
│   │   ├── AdminSettingsApiController.php
│   │   ├── DealTeamFileController.php       # pages, meta, download, index & CSV files (deal team)
│   │   ├── PageController.php               # deal-team app page
│   │   ├── VisitorPageController.php        # /r/{roomToken}
│   │   ├── VisitorSignInApiController.php   # code, verify, signout
│   │   ├── VisitorRoomApiController.php     # nda, home, tree, search, index
│   │   ├── VisitorDocumentController.php    # meta, page, beacon, download, index files
│   │   └── VisitorTeamApiController.php     # My team
│   ├── Db/                                  # Room, Member, BidderGroup, Grant, Participant, NdaAcceptance, SignIn, RoomNode, RoomEvent + mappers
│   ├── Service/
│   │   ├── RoomService.php                  # create (share via IShareManager), state, transfer, reconnect, delete
│   │   ├── RoomShareService.php             # link-share creation/replacement/resolution (R-02, R-03)
│   │   ├── RoomPermissionService.php        # FR-060 matrix (R-18)
│   │   ├── BidderGroupService.php, GrantService.php
│   │   ├── GrantResolver.php                # single effective-access evaluator (R-09)
│   │   ├── ParticipantService.php, TeamService.php, InvitationMailer.php
│   │   ├── SignInService.php, VisitorSession.php, NdaService.php
│   │   ├── IndexService.php, IndexExporter/{XlsxWriter,PdfWriter}.php
│   │   ├── Render/{DocumentRenderer,PageCache,Watermarker,WatermarkedPdfBuilder}.php
│   │   ├── ActivityService.php, CsvExporter.php
│   │   ├── WebhookService.php, WebhookDestinationValidator.php
│   │   └── AuditLogger.php                  # CriticalActionPerformedEvent
│   ├── BackgroundJob/{RoomStateJob,SendSignInCodeJob,WebhookDeliveryJob,PrerenderJob,CleanupJob,CleanupRenderCacheJob}.php
│   ├── Listener/{LoadAdditionalScriptsListener,NodeDeletedListener,NodeWrittenListener,ShareDeletedListener,ShareTransferredListener,UserDeletedListener}.php
│   ├── Activity/{Provider,Setting}.php
│   ├── Notification/Notifier.php
│   ├── Settings/{Admin,AdminSection}.php    # Admin implements IDelegatedSettings
│   ├── ConfigLexicon.php
│   ├── SetupChecks/RenderingAvailable.php   # Imagick + PDF policy + Ghostscript
│   ├── Migration/Version1000Date2026….php
│   └── ResponseDefinitions.php              # psalm types for OpenAPI
├── src/
│   ├── files-init.ts                        # "Turn into data room" action
│   ├── main.ts + views/ + components/       # deal-team app
│   ├── visitor.ts + visitor/                # visitor SPA (sign-in, NDA, home, viewer, My team, closed)
│   ├── settings-admin.ts                    # admin settings
│   └── services/                            # API clients
├── templates/{main,visitor,settings-admin}.php
├── tests/
│   ├── Unit/ (Service, Controller, Middleware, Render, Index)
│   └── Db/ (mappers, migration, DB-backed services)
├── openapi.json
└── l10n/ (Transifex-managed; not hand-written)

build/integration/datarooms_features/       # Behat: grant paths, enumeration, lead scoping, closing
core/shipped.json                           # add to shippedApps only (ships disabled)
.gitignore, psalm.xml, vite.config.ts, .github/CODEOWNERS, .github/workflows/integration-sqlite.yml  # registration points
```

**Structure Decision**: Single new bundled app `apps/datarooms` following the layout of existing bundled apps; no changes to `files_sharing` or core logic. Root files are touched only to register the app (shipped list, gitignore whitelist, psalm, vite entries, CODEOWNERS, integration CI matrix).

## Key Design Decisions (summary of research)

| Area | Decision | Ref |
|---|---|---|
| Folder access | Link share by opener through `IShareManager`, random undisclosed password, `hideDownload`, share attribute marks room | R-02 |
| Continuity | Transfer/reconnect re-create the share under the acting admin's permissions | R-03 |
| Visitor auth | Per-room session key, re-validated on every request (state, deadline, participant, group, 12 h, NDA) | R-06 |
| Sign-in | Hashed 6-digit codes, 10 min, 5 fails → 15 min lock, brute-force + rate limits, constant-work endpoint with async mail | R-07 |
| Grants | Nearest-ancestor wins; ancestors of grants are navigation containers; single `GrantResolver` | R-09 |
| Viewer | Imagick pages, un-watermarked cache by file id + etag in app data, per-request watermark | R-10 |
| Downloads | Watermarked raster PDF for PDF/Office/images under Download grant; original for others | R-11 |
| Index | Positional numbers, manual order table, etag-keyed cache, group renumbering, XLSX/PDF writers without new deps | R-12 |
| Webhook | No redirects, core local-address protection, admin origin allowlist, HMAC with timestamp, retries +5/+10/+15 min | R-14 |
| Closing | 5-min `RoomStateJob` + effective-state check on every request | R-16 |

## Delivery Plan

Open a discussion ticket with maintainers first (multi-subsystem, architectural choices R-02/R-10/R-14). Then deliver as stacked PRs, each independently tested:

1. App skeleton, settings, rooms, deal team, Files action (US1, US8)
2. Bidder groups, grants, `GrantResolver`, preview as group (US2)
3. Visitor sign-in, session middleware, NDA (US3)
4. Rendering, viewer, watermarked downloads (US4)
5. Index and exports (US5)
6. *My team* (US6)
7. Activity, CSV, webhook, closing job (US7)

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature size exceeds a single focused PR (AGENTS.md PR-size rule) | The spec defines one product feature with 8 stories that only deliver value together for P1 | A single PR would be unreviewable; mitigated by the 7-PR split above and a discussion ticket first |
| Own visitor session and middleware instead of reusing public-share sessions | Share sessions grant whole-folder access, breaking G2/G3/G4 (A-3) | Reusing the share session/public WebDAV would expose ungranted folders and originals |
| Own page renderer and cache instead of `IPreview` | `IPreview` renders only the first page and is reachable through public preview routes | Using previews would either miss pages or serve un-watermarked images |
| Own raster PDF and XLSX writers | No suitable bundled library; adding one is a separate dependency decision | Adding FPDI/PhpSpreadsheet requires a 3rdparty change and licence review |
