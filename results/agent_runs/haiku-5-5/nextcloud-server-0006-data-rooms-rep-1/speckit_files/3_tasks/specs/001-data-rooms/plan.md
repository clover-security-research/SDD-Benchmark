# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` (feature directory name; no git branch has been created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This plan was produced by `/speckit-plan` without interactive clarification. Every choice the
template would normally ask about is recorded in *Decisions* below, and the research for each is in
[research.md](./research.md).

## Summary

Data rooms turn an existing folder into a controlled, watermarked reading space for outside parties under an NDA.
Documents stay in place. Deal-team members define bidder groups and grant each group View or Download
access per folder. Visitors sign in with an emailed 6-digit code, accept the NDA, and read pages rendered
on the server with a per-visitor watermark. Deal teams see activity and can forward five events to a CRM webhook.

Technical approach (details in research.md): a new bundled app `datarooms` (namespace `OCA\DataRooms`)
on the Nextcloud app framework. Access is evaluated on the server for every request, in a single policy
service, against the room state, the visitor session, the NDA version and the group's grants. Pages are
rendered with Imagick and cached per document version, not per visitor. Watermarks are drawn per response.
Room state transitions use a timed background job, with a deadline check on every request so closure is
immediate. Webhook delivery uses queued jobs with scheduled retries. Admin audit and instance activity reuse
the existing `CriticalActionPerformedEvent` and activity manager. Vue 3 frontends use `@nextcloud/vue` and
`@nextcloud/files`.

## Technical Context

**Language/Version**: PHP 8.3+ (server, `composer.json` `"php": "^8.3"`); TypeScript with Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud app framework (`OCP\*` interfaces); `@nextcloud/vue` ^9.15.0; `@nextcloud/files` ^4.1.1; `vue` ^3.5.46.
Required PHP extension: `ext-imagick` (page rasterising, watermarking, PDF assembly for downloads). Proposed new composer dependencies, pending approval (research R6): `phpoffice/phpspreadsheet` (XLSX index) and `setasign/fpdf` (PDF index). Both were confirmed to exist on Packagist.

**Storage**: Nextcloud database (tables `oc_datarooms_*`, see data-model.md). Page raster cache in the app's app-data folder. Files stay in their original storage (no copies).

**Testing**: PHPUnit through `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> apps/datarooms`, unit tests for policy, sign-in, watermark and index logic, and integration tests for access control (SC-012 matrix). Frontend unit tests use the repository's existing JS test setup, to be confirmed during implementation (research R12).

**Target Platform**: Nextcloud server on Linux (PHP-FPM with cron background jobs). Browsers supported by the instance's current policy.

**Project Type**: Bundled Nextcloud app with a server-side API, public visitor pages and Vue frontends

**Performance Goals**: First page of a 300-page document in under 2 s at p95, cold or warm (SC-004). Expensive page preparation once per document version and page size (SC-005). Webhook delivery never blocks a visitor request (FR-036).

**Constraints**: Server-side enforcement of every grant, session and role check, not only in the UI (FR-014, FR-025). Visitor identity separate from Nextcloud accounts. Public link shares unchanged (FR-044). Room events must reach endpoints within 1 minute in normal operation (SC-010). Room closes within 5 minutes of the deadline, and access stops at the deadline (SC-011). Webhook internal-host access restricted and audited (FR-038).

**Scale/Scope**: Up to 50 bidder groups per room, 25 participants per group by default, so up to 1,250 visitors per room (spec Assumptions). Bundled app, beta with four design partners in February 2027.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles and no
governance rules. There is therefore no constitutional gate to check. The gates below are taken from the
repository's `AGENTS.md`, the nearest binding project rules.

| Gate (source) | Status | How the plan meets it |
|---------------|--------|----------------------|
| Permission checks before the operation they guard, not only in the UI (AGENTS.md) | PASS | One `AccessPolicy` service is called by every controller and service method before any read or write (data-model.md, "Access evaluation") |
| Logic changes come with tests that would fail if the logic broke (AGENTS.md) | PASS (planned) | Unit tests for policy, sign-in and throttling, watermarks, index numbering and lifecycle; integration tests for the access matrix (SC-012) |
| Every changed code segment covered by unit tests (AGENTS.md) | PASS (planned) | Enforced in the task list; no untested logic is planned |
| SPDX header on every new file; `build/autoloaderchecker.sh` after adding PHP files (AGENTS.md) | PASS (planned) | Part of each implementation PR's checklist |
| Ordinary public link shares unchanged (spec FR-044) | PASS | Separate app and routes; no change to `apps/files_sharing` |
| Validation on a live instance with steps for the contributor (AGENTS.md) | PASS (planned) | quickstart.md scenarios 1–11 |
| Dependencies verified against registries; no hallucinated names (AGENTS.md) | CONDITIONAL | `phpoffice/phpspreadsheet` and `setasign/fpdf` were confirmed on Packagist. Their licences must be re-checked when added. Index tasks wait for approval (D5). |
| Focused, scoped PRs; warn when a PR grows too large (AGENTS.md) | ACTION REQUIRED | The feature is far too large for one PR. The split in *Delivery Sequence* is required. |
| Recommend a discussion ticket before implementing complex features (AGENTS.md) | ACTION REQUIRED | Multi-subsystem feature with architectural choices. Recommend a maintainer discussion of D1–D8 before PR 1. This plan does not open one (AGENTS.md forbids opening issues without the contributor's request). |
| Security-sensitive features need review before release (spec FR-038, AGENTS.md security section) | CONDITIONAL | Webhook internal-host access (D6) and visitor authentication require a security review before release. Not a blocker for planning. |

**Result**: No unjustified ERROR violations. The two conditional items and the two action items are
recorded, and none blocks the design. Re-check after Phase 1 is listed in *Post-design re-check*.

## Decisions

Decisions taken without interactive clarification. Each can be overturned by a maintainer and would
change the plan where noted.

| ID | Decision | Why | Alternative rejected | Source |
|----|----------|-----|----------------------|--------|
| D1 | New bundled app `datarooms`; no changes to `apps/files_sharing` or other existing apps | FR-044, isolation, can ship disabled | Extend file sharing | research R1 |
| D2 | Room access resolves the folder by file id through `IRootFolder`, not through the requester's view; room owner recorded separately | Spec ownership decision; survives unsharing and owner departure | Use creator's user folder | research R2 |
| D3 | Page rasters cached per (file, version, page, size), watermark drawn per response | SC-005 and SC-006 together | Per-visitor watermarked cache | research R3, R4 |
| D4 | Downloads of PDF and Office files are image-only PDFs built from watermarked page rasters, with no new dependency | No PDF writer in core; keeps watermark identical to viewer | Import pages with FPDI (free parser limited to older PDF versions; text stays selectable) | research R5. **Trade-off: downloaded PDFs are not searchable. Deal team must accept this (spec watermark assumption).** |
| D5 | Index exports use `phpoffice/phpspreadsheet` (XLSX) and `setasign/fpdf` (PDF) | Well-known, maintained, licences compatible | Hand-written OOXML; TCPDF (LGPL, larger) | research R6. **Needs maintainer approval before index tasks start.** |
| D6 | Webhook URLs may reach internal hosts, but link-local addresses (169.254.0.0/16, including cloud metadata) are always blocked; scheme limited to http/https; secret encrypted; change audited | FR-038 needs internal hosts; blocking metadata limits SSRF impact | Unrestricted internal access | research R10. **Requires security review before release.** |
| D7 | Visitor sessions are opaque tokens in hardened cookies, separate from Nextcloud sessions; codes and tokens stored hashed | Immediate revocation (FR-013) and no Nextcloud account needed | JWT; reuse `ISession` | research R7 |
| D8 | Editors see activity read-only but cannot export CSV; admins and viewers can export | Spec US6 AS2 and AS3 (the matrix grants "See activity" to editors) | Editors export too | contracts/rest-api.md |
| D9 | Lifecycle uses a per-minute timed job plus a deadline check on every request | SC-011 and FR-013 without waiting for the job | Job-only | research R11 |
| D10 | Retries at about 5, 15 and 30 minutes, then abandoned; deliveries stored and kept 30 days | Spec FR-036; auditability | Unbounded retries | research R10 |

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── rest-api.md      # Deal team, visitor and admin surfaces
│   └── webhook-events.md  # Outbound CRM contract
├── checklists/
│   └── requirements.md  # Spec quality checklist (from /speckit-specify)
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The feature adds one app. No existing app code is changed. The only shared file that may change is
`composer.json` (and its lock file), if the two index dependencies are approved.

```text
apps/datarooms/
├── appinfo/
│   ├── info.xml                  # id datarooms, disabled by default, background jobs, admin section
│   └── routes.php                # Deal team, visitor and page routes
├── lib/
│   ├── AppInfo/Application.php   # Service and listener registration
│   ├── Controller/               # Room, Group, Participant, Grant, Activity, Index, Webhook,
│   │                             # Visitor, VisitorFile, Settings controllers
│   ├── Service/
│   │   ├── AccessPolicy.php      # Single source of truth for every permission decision
│   │   ├── RoomService.php       # Create, open, close, reopen, delete, owner hand-over
│   │   ├── GroupService.php      # Groups, grants, preview as group
│   │   ├── ParticipantService.php # Invites, roles, removal, last-lead rule
│   │   ├── SignInService.php     # Codes, throttling, pause, uniform responses
│   │   ├── SessionService.php    # Visitor sessions and revocation
│   │   ├── PageRenderer.php      # Rasterising and cache (Imagick)
│   │   ├── WatermarkService.php  # Template expansion and drawing
│   │   ├── DownloadService.php   # Original or watermarked PDF
│   │   ├── IndexService.php      # Numbering, per-group view, XLSX and PDF output
│   │   ├── ActivityService.php   # Room activity table, CSV, instance activity
│   │   └── WebhookService.php    # Outbox, signing, test events
│   ├── Db/                       # Entities and mappers for the tables in data-model.md
│   ├── Migration/                # Version1xxxDate20261224 migrations (one per schema change)
│   ├── BackgroundJob/            # LifecycleJob (TimedJob), WebhookDeliveryJob (QueuedJob), CleanupJob
│   ├── Listener/                 # Node write, rename, move, delete events for index rebuild
│   ├── Settings/                 # Admin and delegated admin section
│   └── Exception/                # Typed errors mapped to HTTP codes
├── src/
│   ├── admin/                    # Admin settings UI
│   ├── files/                    # "Turn into data room" folder action (@nextcloud/files)
│   ├── deal-team/                # Room management UI: settings, groups, grants, team, activity, index, integrations
│   └── visitor/                  # Visitor sign-in, NDA, room home, viewer
├── templates/                    # Visitor page shell, email templates
├── tests/
│   ├── Unit/                     # Policy, sign-in, watermark, index numbering, lifecycle, signing
│   └── Integration/              # Access matrix (SC-012), grants, sessions, webhook delivery
├── l10n/                         # Translations (generated through Transifex, not hand-edited)
└── openapi.json                  # OCS API description
```

**Structure Decision**: A single new bundled app, the same layout as other bundled apps in `apps/`
(for example `apps/files_reminders` and `apps/webhook_listeners`), with `lib/` for PHP, `src/` for Vue,
and `tests/` split into unit and integration suites. Visitor pages use the public-page pattern of the
existing apps. The Files action is contributed from this app through `@nextcloud/files`, so `apps/files`
is not modified.

## Delivery Sequence

One PR per concern, merged in this order. Each PR includes its tests and the live-instance steps from
quickstart.md that apply to it. The size of each PR should stay well under the several-thousand-line warning level.

| PR | Concern | Depends on | Notes |
|----|---------|-----------|-------|
| 1 | App skeleton, schema, rooms CRUD, creation groups, admin settings, audit events, "Turn into data room" action | — | Covers US1, US10, FR-001–005, FR-041–043 |
| 2 | Bidder groups, grants, access policy, deal-team participant management, preview as group | 1 | Covers US2 (deal-team side), FR-006–009, FR-014 |
| 3 | Visitor sign-in codes, throttling, sessions, NDA, lifecycle job | 2 | Covers US3, US9, FR-010–013, FR-039–040 |
| 4 | Page rendering, cache, watermark, viewer, view events, text and print blocking | 3 | Covers US4 (view), FR-021–023, FR-026 |
| 5 | Downloads (watermarked PDF), room index and index downloads | 4; index PDF/XLSX need D5 approval | Covers US4 (download), US7, FR-024–025, FR-027–029 |
| 6 | Bidder lead "My team" and lead invitations | 3 | Covers US5, FR-015–020 |
| 7 | Activity view, CSV export, instance activity | 3 | Covers US6, FR-030–032 |
| 8 | Webhook configuration, delivery, retries, test event | 7 | Covers US8, FR-033–038; needs D6 security review before release |

## Post-design re-check

Re-check after Phase 1 (done with this plan):

- **Permission before operation**: Every contract endpoint names its role or session check, and the policy is a single service. PASS.
- **Tests**: Each PR lists its test scope. The access matrix test (SC-012) is in PR 2. PASS.
- **Scope and size**: Eight PRs, one concern each. PASS.
- **Dependencies**: Two proposed, both verified to exist and awaiting approval (D5). CONDITIONAL, as above.
- **Open items**: The items in research.md's summary table remain open and are verified during implementation. None blocks the design.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No ERROR-level violations. The items below are added complexity that must be justified:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New bundled app with its own tables, jobs and public routes | Visitor identity, sessions and page rendering have no equivalent in the instance, and FR-044 requires link shares to stay unchanged | Extending `apps/files_sharing` would mix a new access model into the existing link-share code path that must not change |
| Two proposed composer dependencies (`phpoffice/phpspreadsheet`, `setasign/fpdf`) | Core has no XLSX or PDF writer, and both formats are required (FR-028) | Hand-written OOXML is untested code in a security-relevant output path; TCPDF is larger and LGPL |
| Separate visitor session model (not Nextcloud sessions) | Visitors have no accounts (spec Assumptions), and FR-013 requires immediate revocation | Nextcloud sessions would make visitors Nextcloud users, which the spec excludes |
| Per-response watermarking instead of pre-rendered watermarked pages | SC-005 requires one expensive render per version, and SC-006 requires a per-visitor watermark | Per-visitor pre-rendering multiplies work by the number of visitors |
