# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The feature adds a workspace-level **Release** object built from work items across projects. It also adds a per-work-item **Release note** field, a release editor with label-mapped sections and audience targeting, and a review/approve/schedule workflow with patch skip-review. Published content goes out through:

- a public **changelog page and release pages** on the Space host
- **RSS/Atom feeds**
- double-opt-in **subscriber email**
- the workspace `release.published` **webhook**
- an embeddable **"What's new" widget** with HS256-identified readers, audiences, reactions and Intake feedback

**Backend.** The work fits Plane's existing Django/DRF/Celery backend:

- New models in `plane/db/models/{release,changelog}.py`.
- A single state-machine module enforces approval integrity.
- An **immutable published snapshot** is the only source for every public surface.
- **Exactly-once publish** uses a row lock, a schedule token and unique publication/delivery rows. It is triggered by a Celery ETA task plus a per-minute beat sweep, so releases go live on the minute and never early.

**Embargo and caching.** Embargo and audience safety come from:

- one public visibility queryset
- private-prefix image storage served via a visibility-checking redirect
- strict separation of shared-cacheable anonymous responses (`s-maxage=60` plus a generation-keyed server cache) from `no-store` personal responses

**Images.** Image copying reuses the DNS-rebinding-safe `pinned_fetch_following_redirects`, adding magic-byte type checks. A new "always blocked before allowlist" SSRF rule lets internal image hosts never reach loopback, metadata or Plane services.

**Frontend.**

- `apps/web`: Releases list/editor, a Release-note field in work-item detail/peek, and Changelog settings.
- `apps/space`: SSR changelog pages.
- `apps/admin`: an instance toggle page.
- A new framework-free IIFE package, `packages/changelog-widget`.

All decisions and the spec deviations they implement are in [research.md](./research.md).

## Technical Context

**Language/Version**:
- Python 3.12 (Django 5.2.17, DRF 3.18.3) for `apps/api`.
- TypeScript (strict) with React 18 / React Router v7 for `apps/web` (CSR), `apps/space` (SSR) and `apps/admin`.
- TypeScript (ES2019 target, no framework) for the new widget.

**Primary Dependencies**:
- **Already pinned, no new backend dependencies**: Celery 5.5 + django-celery-beat, PyJWT 2.15.1 (identify tokens), nh3 (sanitizing), beautifulsoup4 (draft extraction), requests + `plane.utils.url_security` (SSRF-safe fetch), boto3/`S3Storage`, `django.contrib.syndication` (RSS/Atom), `zoneinfo` (stdlib), drf-spectacular.
- **Frontend**: MobX, SWR, `@plane/editor` (RichTextEditor), `@plane/i18n`, `@makeplane/propel`, `@plane/blocks`. tsdown builds the widget IIFE.

**Storage**:
- PostgreSQL: about 17 new tables, plus a `Webhook.release` column and enum additions. All of it ships in one `db` migration, with the lockfile updated.
- Redis: cache generation counter, audience-set entry cache, throttles.
- S3/MinIO: changelog image copies under a private prefix, `changelog/{workspace_id}/{release_id}/`.

**Testing**:
- pytest + pytest-django in the Docker test stack, using `unit` and `contract` markers, factory-boy and freezegun.
- Vitest for `packages/changelog-widget`, `packages/utils` and `packages/services`.
- apps/web, space and admin have no test harness today, so logic that needs tests is placed in packages.

**Target Platform**: Linux containers (API, worker, beat, Space SSR node server) behind Caddy. The widget runs in evergreen browsers on third-party origins.

**Project Type**: Web application. It is a monorepo: Django API, three React Router apps, and shared packages.

**Performance Goals** (SC-006):
- Changelog page TTFB p95 < 200 ms at the edge.
- Widget entries p95 < 150 ms.
- At least 95% CDN hit ratio for anonymous widget entries. The origin target without a CDN is p95 < 300 ms, served from the generation-keyed Redis cache.

**Constraints**:
- Embargo: zero pre-publish leakage on any surface.
- Publishing within the scheduled minute, never before.
- Change propagation ≤ 1 minute.
- Personal responses never shared-cached.
- Exactly-once email and webhook.
- Paste ≤ 500 entries.
- Notes ≤ 2,000 characters.
- Images ≤ 10 MB, 30 s, 5 redirects.
- Identify token TTL ≤ 24 hours.

**Scale/Scope**:
- Releases of up to several hundred items.
- Feeds capped at 50 entries and the widget at 20.
- Subscriber lists up to around 100k per workspace, so email fan-out runs as chunked Celery tasks of 500 subscribers each.
- About 25 new API endpoints, 6 web pages, 4 Space routes and 1 admin page.

No `NEEDS CLARIFICATION` items remain. Each open item was resolved in [research.md](./research.md) (R1–R20).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so no ratified principles exist. Following the instruction to decide autonomously, the binding project rules in `AGENTS.md` are used as the gates:

| # | Gate (from AGENTS.md) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Use the existing languages, frameworks and structure: MobX stores in the app's `store/`, primitives from `@makeplane/propel`, composites from `@plane/blocks`, `workspace:*`/`catalog:` deps | PASS: Django models in `plane/db/models`; stores in `apps/web/store/release/`; services in `packages/services` | PASS: one new package (`packages/changelog-widget`), justified below |
| G2 | **Tests required for all features**, using each package's framework | PASS: pytest unit/contract per module; Vitest in packages | PASS: test files enumerated in Project Structure; embargo matrix test is the SC-004 gate |
| G3 | TypeScript strict; oxfmt/OxLint (`pnpm check`); ruff for Python | PASS | PASS |
| G4 | Backend deps via uv (`pyproject.toml` + `uv.lock`) | PASS: no new Python dependencies | PASS |
| G5 | Migrations via `makemigrations`, lockfile committed, never hand-edited | PASS: a single `db` migration `releases_changelog` | PASS |
| G6 | Translations: `en` is the source of truth, all locales share keys, `translate` skill, `sync:check` | PASS: new `releases` namespace across all 22 locales | PASS |
| G7 | COPYRIGHT header on new `.py`/`.ts`/`.tsx` | PASS (listed as a task requirement) | PASS |
| G8 | Error handling: try/except with proper types and logging (`log_exception`) | PASS: tasks follow the existing email/webhook task patterns | PASS |
| G9 | Security posture of existing code: SSRF-pinned fetch, nh3 sanitizing, session/API-key auth | PASS: reused; one new hard-block rule added to `ip_address.py` with tests | PASS |

**Result**: PASS, with no unjustified violations. A justified addition is recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-public-changelog/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # session API used by apps/web (releases, items, workflow, settings)
│   ├── public-api.md    # anonymous JSON endpoints, feeds, Space routes, cache headers
│   ├── widget.md        # embed snippet, JS API, identify token, widget endpoints
│   ├── webhook-event.md # release.published payload
│   └── ci-api.md        # /api/v1 releases endpoints for CI
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── migrations_lockfile.txt                       # updated by makemigrations
├── templates/emails/changelog/
│   ├── confirm_subscription.html
│   └── release_published.html
└── plane/
    ├── db/
    │   ├── models/release.py                     # Release, ReleaseEditor, ReleaseSection, ReleaseItem, *AudienceTarget,
    │   │                                         #   ReleaseSnapshot, ReleasePublication, ReleaseImage, ReleaseSlugRedirect,
    │   │                                         #   ReleaseActivity, IssueReleaseNote, ReleaseEmailDelivery
    │   ├── models/changelog.py                   # ChangelogSettings, ChangelogApprover, ChangelogSettingsActivity,
    │   │                                         #   ChangelogAudience, ChangelogSubscriber, ChangelogReaction, ChangelogReadState
    │   ├── models/{__init__,webhook,asset,intake}.py   # exports; Webhook.release; new EntityTypeContext/SourceType values
    │   └── migrations/0126_releases_changelog.py
    ├── utils/releases/
    │   ├── version.py  slug.py  scheduling.py     # parse/sort/slug; IANA + DST resolution
    │   ├── transitions.py                         # the single state machine + on_content_change
    │   ├── access.py                              # roles, accessible issues, paste parsing, member downgrade
    │   ├── notes.py  render.py  snapshot.py       # note save/validate, draft text, sanitized snapshot build
    │   ├── audience.py                            # visibility filtering
    │   ├── identify.py                            # HS256 token verify, widget key / preview token helpers
    │   ├── images.py                              # magic-byte sniffing, internal-host policy
    │   └── cache.py                               # generation counter, cache headers, keyed caches
    ├── utils/ip_address.py  utils/url_security.py # + is_always_blocked_ip / always_blocked parameter
    ├── utils/instance_config_variables/core.py    # IS_RELEASES_ENABLED + image-host keys
    ├── utils/openapi/decorators.py                # release_docs
    ├── throttles/changelog.py                     # subscribe / reaction / feedback throttles
    ├── app/
    │   ├── serializers/release.py  serializers/changelog.py
    │   ├── views/release/{base,item,section,workflow,audience,asset}.py
    │   ├── views/changelog/{settings,audience,approver,subscriber}.py
    │   ├── views/issue/release_note.py
    │   └── urls/release.py                        # registered in app/urls/__init__.py
    ├── space/
    │   ├── views/changelog.py                     # page list, release, preview, assets, feeds, subscribe, reactions
    │   ├── views/changelog_widget.py              # config, entries, me, seen, reactions, feedback (CORS *)
    │   └── urls/changelog.py
    ├── api/
    │   ├── views/release.py  serializers/release.py
    │   └── urls/release.py
    ├── bgtasks/
    │   ├── release_publish_task.py                # publish_release, publish_due_releases (beat, every minute), fan_out_publication
    │   ├── release_image_task.py                  # copy_release_images
    │   ├── changelog_email_task.py                # confirmation + release emails (chunked, exactly-once)
    │   ├── issue_activities_task.py               # + track_release_note
    │   └── webhook_task.py                        # + "release" event branch, X-Plane-Delivery
    ├── app/views/workspace/member.py              # call access.handle_member_downgrade on remove/demote/leave
    ├── license/api/views/instance.py              # expose is_releases_enabled
    ├── settings/common.py                         # CELERY_IMPORTS, throttle rates, CORS_URLS_REGEX
    ├── celery.py                                  # beat: publish-due-releases every minute
    └── tests/
        ├── unit/releases/test_{version,slug,scheduling,transitions,access,audience,render,snapshot,identify,images,cache}.py
        ├── unit/bg_tasks/test_release_{publish,image}_task.py  test_changelog_email_task.py
        ├── unit/utils/test_ip_address_always_blocked.py
        ├── contract/app/test_releases_app.py  test_changelog_settings_app.py  test_issue_release_note_app.py
        ├── contract/app/test_changelog_public.py  test_changelog_widget.py  test_changelog_embargo_matrix.py
        └── contract/api/test_releases_api.py

apps/web/
├── app/routes/extended.ts                                          # releases routes + settings routes
├── app/(all)/[workspaceSlug]/(projects)/releases/{layout,header,page}.tsx
├── app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/{layout,header,page}.tsx
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/{page,widget/page,audiences/page}.tsx
├── components/releases/        # list + filters, editor (rows, sections DnD, paste dialog, picker), workflow bar,
│                               # schedule dialog (dry-run UTC), activity feed, publish log, editors/ownership modal
├── components/issues/release-note/   # field used in issue-detail/main-content.tsx and peek-overview/issue-detail.tsx
├── components/settings/changelog/    # branding, approval, section map, approvers, feedback project, widget, audiences, image hosts
├── store/release/{release.store,release-detail.store,changelog-settings.store}.ts   # registered in store/root.store.ts
└── hooks/store/use-releases.ts, use-changelog-settings.ts

apps/space/
├── app/routes.ts                                  # + changelog routes
├── app/[workspaceSlug]/changelog/{page,layout}.tsx               # loader/meta/headers (public cache, indexable)
├── app/[workspaceSlug]/changelog/[versionSlug]/page.tsx
├── app/[workspaceSlug]/changelog/{subscribe/confirm,unsubscribe}/page.tsx
├── components/changelog/        # release card, sections, reactions, subscribe form, preview ribbon
└── public/changelog-widget/v1.js   # copied from packages/changelog-widget/dist at build

apps/admin/
├── app/routes.ts  app/(all)/(dashboard)/releases/{page,form}.tsx  # IS_RELEASES_ENABLED, internal image host flags
└── hooks/use-sidebar-menu/core.ts

packages/
├── changelog-widget/            # NEW (@plane/changelog-widget, private): src/{index,api,ui,state,reader-id}.ts,
│                                # tsdown IIFE build, vitest (+ happy-dom) tests
├── types/src/releases.ts        # TRelease, TReleaseItemRow, TReleaseStatus, TChangelogSettings, TPublicRelease, …
│                                # + instance keys in instance/*.ts, TWorkspaceSettingsTabs += "changelog", EFileAssetType += ISSUE_RELEASE_NOTE/RELEASE_NOTE
├── constants/src/releases.ts    # statuses, default section map, limits (500, 2000, 5000), emoji allowlist
│                                # + sidebar item in workspace.ts, settings entry in settings/workspace.ts
├── services/src/release/        # ReleaseService, ChangelogSettingsService, SitesChangelogService (+ tests)
├── utils/src/releases/          # parseVersion, versionBadge, snippet builder (+ vitest tests)
└── i18n/src/locales/*/releases.json   # new namespace, added to constants/namespaces.ts
```

**Structure Decision**: This is the existing Plane monorepo layout:

- The backend lives in `apps/api/plane` and follows the domain split already used for cycles, intake and stickies: models, app views, space (public) views, api (v1) views, bgtasks and utils.
- The web UI lives in `apps/web` (workspace route group `(projects)` and the settings group).
- Public pages live in `apps/space`.
- The instance toggle lives in `apps/admin`.
- Shared types, constants, services and utils go in their existing packages.

The only new top-level unit is `packages/changelog-widget`, needed for a standalone embeddable bundle (see Complexity Tracking).

## Implementation phasing (input for /speckit-tasks)

1. **Foundation**: models + migration; `version`/`slug`/`access`/`transitions` modules; instance flag and feature mixin; types and constants. *(Blocks everything.)*
2. **US1 (P1)**: release CRUD, editors/ownership, picker, paste resolver, list filters/sort, activity; web list and editor shell; CI API.
3. **US2 (P1)**: `IssueReleaseNote` plus activity tracking; release rows with draft notes; note edit from the release editor; sections and label map; note image uploads; work-item detail/peek field.
4. **US3 (P1)**: workflow endpoints and dialogs; scheduling with DST dry-run; snapshot; exactly-once publish (ETA + beat); webhook `release` event; publication fan-out scaffold.
5. **US4 (P2)**: changelog settings; public JSON + feeds + Space pages with cache headers; subscribers and email; archive/rename propagation; embargo matrix tests.
6. **US5 (P2)**: preview endpoint and client merge in Space; preview tokens.
7. **US6 (P2)**: widget endpoints (CORS, split public/personal); identify verification; reactions/read state/feedback → Intake; key/secret rotation; `packages/changelog-widget`.
8. **US7 (P3)**: audiences CRUD/usage; targeting endpoints and re-approval trigger; filtering in every reader.
9. **US8 (P3)**: image copy task, the hard-block SSRF rule, internal host policy and the publish log UI.
10. **Polish**: i18n across locales, OpenAPI docs, throttles tuning, `pnpm check`, full backend suite.

## Post-design Constitution Check

The gates were re-evaluated after Phase 1 against the actual design. All gates still pass:

- No new Python dependencies.
- One migration.
- Tests are listed for every module and contract.
- i18n is covered.
- Security behaviour is reused and strengthened, never bypassed.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New workspace package `packages/changelog-widget` (new build output type: IIFE) | The widget runs on customers' third-party pages. It must be a small, framework-free, style-isolated script that doesn't clash with the host's React. | Bundling the widget into `apps/space` with React would create a heavy bundle and version clashes on host pages. An iframe-only widget can't attach badges to host UI. No existing package produces a standalone script. |
| About 17 new tables (rather than reusing Module/Cycle) | The spec requires a workspace-level, cross-project object with its own roles, audit, snapshots and exactly-once delivery bookkeeping | Bending `Module` (project-scoped) is exactly the workaround the feature replaces. Exactly-once and the embargo need dedicated publication and delivery rows. |
| `CORS_URLS_REGEX` narrowed so widget endpoints handle their own CORS | Widget endpoints must allow any origin without credentials. `django-cors-headers` would otherwise answer preflights without those headers. | Adding `*` globally would weaken CORS for the session API. |
