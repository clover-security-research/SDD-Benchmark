# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a workspace-level **Release** (cross-project collection of work items with owner, editors, version, status workflow), a **Release note** rich-text field on every work item, a release editor with deterministic drafts and label-driven sections, **review & publishing** (approval with no self-review, patch exemption, publish now or schedule to the minute, exactly once), and customer-facing surfaces on **Space**: changelog page, release pages, RSS/Atom feed, double-opt-in subscriber email, and an embeddable **"What's new" widget** with HS256 identify tokens signed by a separate identify secret, audiences, reactions and Intake feedback.

Technical approach (details in [research.md](./research.md)):

- Django models in `plane.db` (one migration), a single workflow service for all state transitions (row locks + conditional UPDATE + unique "publication" rows → exactly-once side effects), Celery ETA task + per-minute beat sweep for scheduled publishing.
- Every public surface reads only **live, sanitized snapshots**; snapshots (including image copies) are **prepared before** the publish minute and copied images are served only once their snapshot is live, so the embargo holds for pages, feed, widget, email, webhook and asset URLs.
- Image copying reuses the existing DNS-rebinding-safe fetcher (`plane/utils/url_security.py`) with a new "never allow" predicate so loopback/link-local/metadata are refused even for allow-listed internal hosts; image type is detected from magic bytes.
- Public and reader-dependent data are served from **different URLs**: public endpoints ignore all credentials and are CDN/Redis cacheable (keyed by a per-workspace `content_version`); identified/preview endpoints are `private, no-store`. Space SSR renders only public data; preview is fetched client-side.
- Frontend: web app pages/stores/components for releases and changelog settings, Release note field in work-item detail/peek; Space routes for changelog, release pages, feeds, subscribe flows and the widget iframe; a dependency-free loader script.

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2, DRF 3.18) for `apps/api`; TypeScript (strict) with React + React Router 7 (SSR in Space) for `apps/web`, `apps/space`, `apps/admin` and `packages/*`.

**Primary Dependencies**: Existing only — Django, djangorestframework, Celery 5.5 + django-celery-beat (DatabaseScheduler), django-redis, nh3 (sanitization), PyJWT 2.15 (identify tokens), requests + `plane/utils/url_security.py` (SSRF-safe fetch), boto3/django-storages (S3/MinIO), `plane/license/utils/encryption.py` (secret at rest), MobX, `@plane/editor`, `@makeplane/propel`, `@plane/blocks`, `@plane/services`, `@plane/types`, `@plane/i18n`. **No new runtime dependency.**

**Storage**: PostgreSQL (new tables listed in [data-model.md](./data-model.md); `ArrayField` for audience targeting), Redis (public payload cache, throttles, Celery broker), S3-compatible object storage for copied images (`FileAsset` entity type `CHANGELOG_IMAGE`).

**Testing**: pytest + pytest-django + factory-boy + freezegun in the Docker test stack (`docker-compose-test.yml`), markers `unit` / contract tests under `apps/api/plane/tests/{unit,contract}`; vitest for `packages/services` (and `packages/blocks` if a new block is added). The web and space apps have no unit runner; business rules live server-side and are covered by pytest; end-to-end validation in [quickstart.md](./quickstart.md).

**Target Platform**: Linux containers (API, worker, beat, web, space, admin behind Caddy/CDN); Cloud and self-managed 1.15. Widget runs in evergreen browsers inside customer pages.

**Project Type**: Web application — Django REST backend + React frontends (pnpm/turbo monorepo).

**Performance Goals**: Changelog page TTFB < 200 ms p95 at the edge (anonymous); anonymous widget entries < 150 ms p95 with ≥ 95 % cache-hit ratio; identified widget entries < 400 ms p95; scheduled releases visible ≤ 60 s after publish time (SC-004–SC-006).

**Constraints**: Never publish early (DB clock); exactly-once publish side effects; no reader-dependent response in any shared cache; public surfaces read only sanitized snapshots; image fetches never reach loopback/link-local/metadata; 10 MB / 30 s / 5-redirect image limits; Release note ≤ 2,000 chars; paste ≤ 500 entries; public changes visible ≤ 5 minutes; i18n key parity across locales; one `db` migration with lockfile update.

**Scale/Scope**: Releases of 500+ items must remain usable (paginated item list, virtualized rows via `@plane/blocks` `virtual-list`); feeds fixed at 50 items; widget shows 20 entries; subscriber fan-out chunked (200 per batch). ~25 new API endpoints, ~12 new tables, 8 user stories, 47 FRs.

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](./research.md) (R1–R21).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (no ratified principles). Per research R21, the binding project rules in `AGENTS.md` are used as gates.

| # | Gate (from AGENTS.md) | Pre-research | Post-design | How the plan satisfies it |
|---|---|---|---|---|
| G1 | All features require unit tests, using the package's existing framework | PASS | PASS | pytest unit + contract tests for every model rule, workflow transition, permission row of FR-045, SSRF/image cases, token validation, caching headers, feeds; vitest for new services |
| G2 | Migrations via `makemigrations`, lockfile committed, never hand-edited | PASS | PASS | Single `db` migration `releases_public_changelog`; `apps/api/migrations_lockfile.txt` regenerated by the command |
| G3 | Backend deps via uv; `pyproject.toml` + `uv.lock` together | PASS | PASS | No new Python dependency (PyJWT, nh3, requests, Celery already pinned) |
| G4 | Internal packages `workspace:*`, external `catalog:` | PASS | PASS | Only existing workspace packages used; no new external JS dependency |
| G5 | TypeScript strict; oxlint/oxfmt; `pnpm check` green | PASS | PASS | Types in `packages/types/src/release/`; CI `pnpm check` in quickstart |
| G6 | MobX stores in each app's `store/`; shared state in `packages/shared-state` | PASS | PASS | `apps/web/store/release/*`, `apps/space/store/changelog.store.ts`; nothing shared across apps → no shared-state change |
| G7 | Primitives from `@makeplane/propel`; composites from `@plane/blocks` (subpath imports) | PASS | PASS | UI uses propel primitives and `@plane/blocks/emoji-reaction`, `/toast`, `/empty-state`, `/virtual-list` |
| G8 | Translations: `en` source of truth, same keys in every locale, `sync:check` | PASS | PASS | New `release.json` namespace + `workspace-settings.json` keys added to all locales via the `translate` skill |
| G9 | New `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header | PASS | PASS | Listed as a requirement for every new file in the structure below |
| G10 | Error handling with try/except, proper types, logging | PASS | PASS | Workflow errors are typed (`ReleaseTransitionError`, `SelfReviewError`, …) mapped to 4xx codes; tasks use `log_exception`; publish log never stores bodies |
| G11 | PRs against `preview` | N/A here | N/A here | Applies at PR time |

**Result**: all gates pass; no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-public-changelog/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md
│   ├── public-api.md
│   ├── external-api-v1.md
│   ├── feed.md
│   ├── widget-embed.md
│   └── webhook-release-published.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`, modified files `~`. Every new `.py`/`.ts`/`.tsx` file gets the `COPYRIGHT.txt` header.

```text
apps/api/
├── migrations_lockfile.txt                               ~ regenerated by makemigrations
├── templates/emails/changelog/
│   ├── subscribe_confirm.html                            + double opt-in email
│   └── release_published.html                            + release email (public content only)
└── plane/
    ├── celery.py                                         ~ beat entry "release-publish-due" (every minute)
    ├── db/
    │   ├── migrations/0126_releases_public_changelog.py  + generated
    │   └── models/
    │       ├── __init__.py                               ~ export new models
    │       ├── release.py                                + Release, ReleaseEditor, ReleaseSection, ReleaseItem,
    │       │                                               ReleaseSnapshot, ReleasePublication, ReleasePublishLog,
    │       │                                               ReleaseActivity, ReleaseSlugRedirect
    │       ├── changelog.py                              + ChangelogSettings, ChangelogApprover, ChangelogAudience,
    │       │                                               ChangelogInternalImageHost, ChangelogSettingsActivity,
    │       │                                               ChangelogSubscriber, ChangelogEmailDelivery,
    │       │                                               ChangelogReaction, ChangelogReaderState
    │       ├── issue.py                                  ~ release_note_html/json/stripped
    │       ├── asset.py                                  ~ entity types RELEASE_NOTE_DESCRIPTION, RELEASE_DESCRIPTION, CHANGELOG_IMAGE
    │       └── webhook.py                                ~ Webhook.release flag
    ├── utils/
    │   ├── ip_address.py                                 ~ is_always_blocked_ip(); never_allow param
    │   ├── url_security.py                               ~ thread never_allow through _fetch_validated_hop / pinned_fetch*
    │   ├── instance_config_variables/core.py             ~ ENABLE_RELEASES, RELEASES_WORKSPACE_ALLOWLIST,
    │   │                                                   ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS, CHANGELOG_IMAGE_MAX_BYTES
    │   └── releases/                                     + domain package
    │       ├── __init__.py
    │       ├── version.py                                + parse_version, is_patch, version_slug (R2)
    │       ├── permissions.py                            + role checks, ReleasesFeatureEnabled (R3, R16)
    │       ├── workflow.py                               + state machine, exactly-once claim (R3, R4)
    │       ├── scheduling.py                             + local time + tz → UTC, DST checks (R15)
    │       ├── resolve.py                                + picker search & paste resolution, uniform failures (FR-004/005)
    │       ├── draft.py                                  + deterministic drafts (FR-012)
    │       ├── sections.py                               + section map placement (R19)
    │       ├── render.py                                 + snapshot rendering + strict nh3 (R5, R7)
    │       ├── image_fetch.py                            + safe copy + magic-byte detection (R6)
    │       ├── visibility.py                             + audience filtering, fail-closed (R20)
    │       ├── identify.py                               + identify token verification (R9)
    │       ├── cache.py                                  + content_version keys, cache headers (R8)
    │       ├── diff.py                                   + changed-since-approval diff (R14)
    │       └── feed.py                                   + RSS/Atom rendering
    ├── app/
    │   ├── urls/__init__.py, urls/release.py             ~ / +
    │   ├── serializers/release.py, serializers/changelog.py  + (also public serializers; Space views import from
    │   │                                                   plane.app.serializers, as space/views/intake.py does)
    │   ├── serializers/issue.py                          ~ release note fields
    │   ├── serializers/webhook.py                        ~ release flag
    │   └── views/release/
    │       ├── __init__.py                               +
    │       ├── base.py                                   + ReleaseViewSet (CRUD, list filters/sort)
    │       ├── item.py                                   + items, paste, search, note endpoint
    │       ├── section.py, editor.py, workflow.py        +
    │       ├── activity.py                               + activity, publish logs, approval diff
    │       └── changelog_settings.py                     + settings, keys, approvers, audiences, internal hosts, subscribers
    ├── space/
    │   ├── urls/__init__.py, urls/changelog.py           ~ / +
    │   └── views/changelog.py                            + public, reader, preview, subscription, assets
    ├── api/
    │   ├── urls/__init__.py, urls/release.py             ~ / +
    │   ├── serializers/release.py                        +
    │   ├── serializers/issue.py                          ~ release note fields
    │   └── views/release.py                              + API-key endpoints (FR-046)
    ├── throttles/changelog.py                            + public read, subscribe, reaction, feedback throttles
    ├── settings/common.py                                ~ throttle rates for new scopes
    ├── bgtasks/
    │   ├── release_publish_task.py                       + publish_release, publish_due_releases, prepare_release_snapshot
    │   ├── release_image_copy_task.py                    + copy_release_images
    │   ├── changelog_email_task.py                       + confirmation, fan-out, per-subscriber send
    │   ├── issue_activities_task.py                      ~ track_release_note
    │   └── webhook_task.py                               ~ "release" event routing
    └── tests/
        ├── factories.py                                  ~ Release*, Changelog* factories
        ├── unit/utils/test_release_version.py            +
        ├── unit/utils/test_release_scheduling.py         +
        ├── unit/utils/test_release_render_sanitize.py    +
        ├── unit/utils/test_release_visibility.py         +
        ├── unit/utils/test_release_identify_token.py     +
        ├── unit/utils/test_release_draft_sections.py     +
        ├── unit/bg_tasks/test_release_image_fetch.py     + SSRF classes, redirects, types, size, timeout, log contents
        ├── unit/bg_tasks/test_release_publish_task.py    + exactly-once, never-early, outage recovery
        ├── unit/bg_tasks/test_changelog_email_task.py    +
        ├── unit/bg_tasks/test_url_security.py            ~ never_allow regression cases
        ├── contract/app/test_release_crud_app.py         +
        ├── contract/app/test_release_items_paste_app.py  +
        ├── contract/app/test_release_note_scope_app.py   +
        ├── contract/app/test_release_workflow_app.py     +
        ├── contract/app/test_release_permissions_app.py  + FR-045 matrix incl. Guests
        ├── contract/app/test_changelog_settings_app.py   +
        ├── contract/app/test_changelog_public_space.py   + page, release, feed, 404s, cache headers
        ├── contract/app/test_changelog_widget_space.py   + identify, audiences, reactions, feedback, key rotation
        ├── contract/app/test_changelog_preview_space.py  + preview isolation
        ├── contract/app/test_changelog_subscribe_space.py +
        └── contract/api/test_release_api_key.py          + FR-046

apps/web/
├── app/routes/core.ts                                    ~ releases + settings/changelog routes
├── app/(all)/[workspaceSlug]/(projects)/releases/
│   ├── layout.tsx, page.tsx, header.tsx                  + list
│   └── [releaseId]/page.tsx                              + editor
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/
│   ├── page.tsx                                          + general, branding, approval, section map
│   ├── audiences/page.tsx                                +
│   ├── widget/page.tsx                                   + snippet, key, identify secret
│   └── subscribers/page.tsx                              +
├── components/releases/                                  + list, filters, create modal, editor (items, sections,
│                                                           paste dialog, picker, note editor, workflow bar,
│                                                           schedule dialog, activity, publish log, approval diff)
├── components/settings/changelog/                        + settings forms
├── components/issues/issue-detail/main-content.tsx       ~ Release note field
├── components/issues/peek-overview/issue-detail.tsx      ~ Release note field
├── components/issues/release-note/                       + shared Release note input
├── components/web-hooks/                                 ~ "Releases" event toggle
├── components/sidebar/ (workspace nav)                   ~ "Releases" entry (hidden for Guests / flag off)
└── store/
    ├── root.store.ts                                     ~ register stores
    └── release/release.store.ts, release-detail.store.ts, changelog-settings.store.ts  +

apps/space/
├── app/routes.ts                                         ~ changelog routes (static segments before :projectId)
├── app/[workspaceSlug]/changelog/
│   ├── page.tsx                                          + SSR public list + client-side preview overlay
│   ├── [versionSlug]/page.tsx                            + release page (handles 301)
│   ├── feed.xml/route.ts, atom.xml/route.ts              + resource routes relaying API XML + cache headers
│   ├── subscribe/confirm/page.tsx, unsubscribe/page.tsx  +
│   └── widget/page.tsx                                   + iframe panel
├── components/changelog/                                 + release card, entry, reactions, subscribe form, preview ribbon
├── public/changelog-widget.js                            + loader (no build step, no deps)
└── store/changelog.store.ts, store/root.store.ts         + / ~

apps/admin/app/(all)/(dashboard)/general/                 ~ toggles: Releases, internal image hosts

packages/
├── types/src/release/                                    + types; ~ src/index.ts
├── services/src/release/, services/src/changelog/        + services (+ vitest tests); ~ src/index.ts
├── constants/src/release.ts                              + statuses, emoji allowlist, limits
└── i18n/src/locales/<lang>/release.json                  + all locales; ~ workspace-settings.json, work-item.json
```

**Structure Decision**: Plane's existing web-application monorepo layout is kept: backend in `apps/api` (models in `plane/db`, in-app API in `plane/app`, public API in `plane/space`, API-key API in `plane/api`, tasks in `plane/bgtasks`, domain logic in a new `plane/utils/releases/` package), in-app UI in `apps/web`, public UI and widget in `apps/space`, instance toggles in `apps/admin`, shared types/services/constants/i18n in `packages/*`. No new app or package is introduced.

## Delivery order (maps to spec priorities)

1. **Foundation** — models + migration, feature flag, permissions, version utils, Release note field + activity (US1/US2 base).
2. **US1 (P1)** — releases CRUD, list/filter/sort, editors, picker, paste.
3. **US2 (P1)** — release editor, drafts, sections, narrow note editing, images in notes.
4. **US3 (P1)** — workflow, approval, scheduling, publisher, snapshots, image copy, publish log, activity, webhook.
5. **US5 (P1)** — Space changelog page, release pages, feeds, subscriptions, email, caching.
6. **US8 (P2)** — settings UI incl. audiences, approvers, internal hosts. (Backend settings land with steps 3–5 as needed.)
7. **US4 (P2)** — patch exemption + re-check (small, on top of US3).
8. **US6 (P2)** — widget loader + iframe, identify tokens, reactions, feedback.
9. **US7 (P3)** — preview on Space and in the widget.

## Post-design Constitution re-check

Re-evaluated after Phase 1 (data model, contracts, quickstart): all gates G1–G10 still PASS (see table above). The design adds no new dependency, one migration, per-app stores, propel/blocks components, and test files for every new module.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations — nothing to justify.
