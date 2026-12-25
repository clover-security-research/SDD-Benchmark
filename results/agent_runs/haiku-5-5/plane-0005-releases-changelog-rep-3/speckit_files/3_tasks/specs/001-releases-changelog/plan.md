# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-changelog` (spec directory name; no git branch has been created, and the working tree is on a detached `HEAD`) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-changelog/spec.md`

**Note**: Filled in by `/speckit-plan`. Phase 0 output: [research.md](./research.md). Phase 1 output: [data-model.md](./data-model.md), [contracts/](./contracts/) (`workspace-api.md`, `public-api.md`, `widget-api.md`), [quickstart.md](./quickstart.md).

## Summary

Add release management and a public changelog to Plane. A workspace member creates a release, assembles it from work items across projects (search picker or paste of up to 500 identifiers or links), and writes notes on each item (a draft is shown until someone edits it). Editors group items into sections, the release goes through review (major and minor releases, when approval is on), and it is published now or scheduled. Publishing freezes the public notes, copies images into Plane's storage, and fans out to the public changelog page, RSS/Atom feed, in-app widget, subscriber emails and the `release.published` webhook, each at most once per publish.

Technical approach (details in research.md):
- Django 5.2 + DRF backend. New models in `plane/db/models/release.py`, one new field pair on `Issue`. A `release` service layer in `plane/utils/release/` holds the transition rules, paste resolution, draft generation, version parsing, identity-token verification and image-copy guards. Both the session app API and the `/api/v1` CI API call it.
- A Celery beat task runs every 60 seconds to publish due releases. Row locks and a per-publication unique key make retries safe (R-07).
- Public pages and feed are SSR routes in `apps/space` that call public endpoints in `plane/space`. Anonymous responses are edge-cacheable for 60 seconds; preview and identified responses are `no-store` (R-10).
- Widget is a small vanilla TypeScript bundle built with `tsdown`, identity is an HS256 JWT signed with a separate per-workspace secret (R-11, R-16).
- Editor UI in `apps/web` (MobX store in `apps/web/store`, API client in `packages/services`, types in `packages/types`).
- No new Python dependencies (PyJWT, nh3, requests, httpx are already present). No generative AI.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript with React Router 7 (`apps/space`) and React (`apps/web`)

**Primary Dependencies**: Backend: Django 5.2.17, Django REST Framework, Celery with `django-celery-beat`, `django-redis`, PyJWT 2.15.1, nh3 0.2.18, requests 2.33.0, httpx 0.28.1, lxml 6.1.0. Frontend: MobX, `@makeplane/propel`, `@plane/blocks`, `@plane/editor`, `@plane/services`, `@plane/types`, `@plane/i18n`. Widget: TypeScript built with `tsdown` (no UI framework)

**Storage**: PostgreSQL (Django models, migrations in `apps/api/plane/db/migrations`); Redis (django-redis cache for rendered public JSON; Celery broker); `FileAsset` and the configured object storage for copied images

**Testing**: Backend: pytest in the Docker test stack (`docker-compose-test.yml`), markers `unit`, `contract`, `smoke`; test trees `apps/api/plane/tests/unit`, `contract`. Frontend: the existing runner in each package (Vitest where present, for example `packages/editor`), plus `pnpm check`. Acceptance mapping in quickstart.md

**Target Platform**: Linux containers (Docker Compose for local and self-hosted); modern browsers for the web, space and widget; any host page for the widget bundle

**Project Type**: Web application in a pnpm and Turborepo monorepo: Django API, several React apps, shared packages, and an embeddable widget package

**Performance Goals**: Changelog page edge time-to-first-byte under 200 ms at p95; widget entries under 150 ms at p95 (SC-004); at least 95% of widget entry requests served from stored copies (SC-005); publish within 60 seconds of the scheduled time (FR-026, SC-003); paste of 46 items completes in under 5 minutes end to end (SC-001)

**Constraints**: Edge cache `s-maxage` at most 60 s (FR-070, FR-071); notes ≤2,000 characters (FR-013); paste and bulk ids ≤500 (FR-006, US10); image copy ≤10 MB, ≤30 s, ≤5 redirects, raster types detected by content only (FR-033); private-network fetches only to configured internal hosts (FR-034); emails ≤500 per job (FR-049); identity tokens ≤24 h (FR-053); confirmation links ≤48 h (FR-046); no generative or AI service for drafts (FR-015); no preview or targeted content in any shared cache (FR-045, FR-061)

**Scale/Scope**: Workspaces with many projects and releases; reference case is 46 items per release across five projects (SC-001), 1,200 subscribers per release (US6 AS6), feed of 50 releases (FR-041), widget of 20 entries (FR-051). Per-workspace data volumes are expected to be modest; the design avoids per-request fan-out

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance are `[PLACEHOLDER]` tokens, so no ratified principles exist to gate against. The gates below use the repository's own rules from `AGENTS.md` and `apps/api/tests/RUNNING_TESTS.md` as the standard. This is a gap to close, not a pass on a ratified constitution.

| Gate (source) | Status | How the plan meets it |
|---------------|--------|------------------------|
| Strict typing in TypeScript; typed Python (AGENTS.md Code Style) | PASS | All new TS is strict; Python uses type hints in service and serializer signatures |
| Use `workspace:*` and `catalog:` for internal and external deps (AGENTS.md) | PASS | New `packages/changelog-widget` uses `workspace:*` and `catalog:` |
| MobX stores in each app's `store/` folder (AGENTS.md) | PASS | `ReleaseStore` in `apps/web/store`; no store in `packages/` unless shared |
| Primitives from `@makeplane/propel`; composites in `@plane/blocks` subpaths (AGENTS.md) | PASS | Planned in R-18 |
| uv for backend deps; commit `pyproject.toml` and `uv.lock` (AGENTS.md) | PASS | No new Python dependencies, so no lockfile change is expected. If one is needed, it goes through `uv add` |
| Migrations: `makemigrations` and commit `migrations_lockfile.txt` (AGENTS.md) | PASS | One migration `db 0126` plus the lockfile update, checked by `migration-check.yml` |
| Tests for every feature (AGENTS.md Testing) | PASS | Unit, contract and integration tests listed in R-19; acceptance mapped in quickstart.md |
| Copyright header on new `.py`, `.ts`, `.tsx` (AGENTS.md, COPYRIGHT_CHECK.md) | PASS | Required on every new source file, including the widget bundle |
| i18n: `en` as source, every locale in sync (AGENTS.md Translations) | PASS | New strings in `packages/i18n/src/locales/*`; `sync:check` in CI; `translate` skill for locale edits |
| PRs open against `preview` (AGENTS.md) | PASS | Applies at PR time, not in this plan |
| Feature flags: a rollout switch is required by FR-067 | GAP (resolved in plan) | No flag system exists; R-09 adds an env var and a workspace boolean. Needs a reviewer decision |
| Security: user input, SSRF, untrusted HTML | PASS by design | nh3 sanitization, SSRF guard, magic-byte checks, JWT allow-list (R-08, R-11, R-02) |
| No new third-party service without approval | PASS | No new external service; no AI |

**Initial gate result**: PASS for all repository rules, with one flagged gap (feature flag mechanism, R-09) and the absent constitution noted above. No gate is violated in a way that needs a Complexity Tracking entry.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
├── spec.md                  # Input specification (unchanged by this step)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R-01 to R-20 and decision log
├── data-model.md            # Phase 1 output: entities, constraints, state machine
├── quickstart.md            # Phase 1 output: run and validation guide
├── contracts/
│   ├── workspace-api.md     # App session API and /api/v1 CI API (same operations)
│   ├── public-api.md        # Anonymous pages, feed, subscribe, unsubscribe
│   └── widget-api.md        # Widget endpoints and identity token contract
├── checklists/
│   └── requirements.md      # Existing spec checklist
└── tasks.md                 # NOT created by /speckit-plan (created by /speckit-tasks)
```

### Source Code (repository root)

Paths below are the concrete locations in this repository. "New" means the file or directory does not exist yet. Modified files are marked "change".

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   ├── __init__.py                 # change: export new models
│   │   │   ├── issue.py                    # change: release_note_html, release_note_stripped, release_note_updated_at
│   │   │   ├── workspace.py                # (no change; ChangelogSettings lives in release.py)
│   │   │   └── release.py                  # new: ChangelogSettings, Audience, Release, ReleaseSection, ReleaseItem,
│   │   │                                   #      ReleaseActivity, ReleasePublication, ReleasePublishLog, Subscriber,
│   │   │                                   #      ReleaseReaction, ReleaseFeedback, ReleaseImageAsset
│   │   └── migrations/
│   │       └── 0126_releases_changelog.py  # new: generated by makemigrations
│   ├── utils/
│   │   └── release/                        # new package: pure logic, no HTTP
│   │       ├── __init__.py
│   │       ├── version.py                  # parse MAJOR.MINOR.PATCH, sort keys, patch detection (FR-002, FR-023)
│   │       ├── transitions.py              # status machine with row locks (R-06)
│   │       ├── paste.py                    # identifier and link parsing, 500 limit, dedupe (FR-006, FR-007)
│   │       ├── drafts.py                   # draft note from title and first paragraph (FR-015)
│   │       ├── sections.py                 # section map grouping (FR-017)
│   │       ├── sanitize.py                 # nh3 allow-list for notes, feed and email (R-02)
│   │       ├── identity.py                 # JWT verification, 24 h rule, audience extraction (R-11)
│   │       ├── image_guard.py              # SSRF host check, redirects, size, magic bytes (R-08)
│   │       ├── snapshot.py                 # build frozen publication snapshot (FR-029)
│   │       ├── visibility.py               # what each reader class may see (FR-031, FR-040, FR-043, FR-061)
│   │       └── cache.py                    # changelog version counter in Redis (R-10)
│   ├── bgtasks/
│   │   ├── release_publish_task.py         # new: publish_due_releases (beat), publish_release (R-07)
│   │   ├── release_image_task.py           # new: copy images at publish, write publish log (R-08)
│   │   ├── release_email_task.py           # new: subscriber batches of 500 (R-14)
│   │   ├── release_webhook_task.py         # new: release.published via webhook_send_task (R-07)
│   │   └── webhook_task.py                 # change: add release.published to MODEL_MAPPER and SERIALIZER_MAPPER
│   ├── celery.py                           # change: beat entry publish_due_releases every 60 s
│   ├── settings/common.py                  # change: RELEASES_ENABLED, RELEASE_IMAGE_MAX_BYTES, RELEASE_PUBLISH_INTERVAL_SECONDS
│   ├── app/
│   │   ├── serializers/release/            # new: release, item, section, settings, audience, activity serializers
│   │   ├── views/release/                  # new: release, transition, item, section, asset, activity, settings views
│   │   │   ├── __init__.py
│   │   │   ├── release.py
│   │   │   ├── transition.py
│   │   │   ├── item.py
│   │   │   ├── section.py
│   │   │   ├── asset.py
│   │   │   ├── activity.py
│   │   │   └── settings.py
│   │   ├── urls/release.py                 # new: registers the /api/workspaces/{slug}/releases/ and changelog/ routes
│   │   ├── urls/__init__.py                # change: include release urls
│   │   └── views/issue/                    # change: release_note field in the issue serializer and detail view
│   ├── space/
│   │   ├── views/changelog.py              # new: public list, release page, feed, subscribe, confirm, unsubscribe (AllowAny)
│   │   ├── views/widget.py                 # new: widget entries, reactions, feedback (widget-key auth)
│   │   ├── urls/changelog.py               # new
│   │   └── urls/__init__.py                # change: include changelog and widget urls
│   ├── api/
│   │   ├── views/release.py                # new: /api/v1 CI routes (APIKeyAuthentication), reuse services
│   │   └── urls/release.py                 # new
│   └── tests/
│       ├── unit/release/                   # new: version, transitions, paste, drafts, sections, sanitize,
│       │                                   #      identity, image_guard, visibility, cache
│       ├── unit/bg_tasks/test_release_publish.py   # new: scheduling, idempotency, batches
│       └── contract/release/               # new: contract tests for contracts/*.md
└── migrations_lockfile.txt                 # change: updated by makemigrations (never hand-edited)

apps/space/
├── app/
│   ├── routes.ts                           # change: add changelog routes (static segment "changelog" ranks above ":projectId")
│   └── [workspaceSlug]/changelog/
│       ├── page.tsx                        # new: changelog list (SSR, calls public API)
│       ├── [versionSlug]/page.tsx          # new: release page
│       ├── feed.xml.ts                     # new: resource route proxying RSS or Atom from the API
│       └── components/                     # new: entry, section, subscribe form, preview ribbon, branding header
├── public/changelog-widget.js              # build output of packages/changelog-widget (copied at build)
└── store/                                  # change only if the space app needs a changelog store (read-only pages may not)

apps/web/
├── app/(all)/[workspaceSlug]/releases/     # new: releases list, release editor, activity and publish log
├── app/(all)/[workspaceSlug]/settings/changelog/  # new: changelog settings (admin view, member read-only)
├── core/components/releases/               # new: paste dialog, item rows with draft badge, section editor,
│                                           #      transition controls, activity panel, publish log
├── store/release/                          # new: ReleaseStore, ChangelogSettingsStore (MobX, AGENTS.md)
└── core/components/issues/                 # change: Release note field under description in detail and peek views

packages/
├── types/src/release/                      # new: Release, ReleaseItem, Section, Settings, Activity types
├── services/src/release/release.service.ts # new: API client for /api/workspaces/{slug}/releases/ and changelog
├── services/src/index.ts                   # change: export release service
├── changelog-widget/                       # new package @plane/changelog-widget (tsdown IIFE build, Shadow DOM)
│   ├── package.json
│   ├── tsdown.config.ts
│   ├── src/index.ts                        # global PlaneChangelog API, bootstrap from data attributes
│   ├── src/api.ts                          # widget endpoints, key header, identity bearer token
│   ├── src/render.ts                       # badge, panel, entries (Shadow DOM)
│   └── src/__tests__/                      # Vitest unit tests
└── i18n/src/locales/<lang>/releases.json   # new namespace in every locale, en is source; plus changelog.json
```

**Structure Decision**: Backend code is split by existing Plane layers. Models go in `plane/db/models` next to the other models. Session endpoints go in `plane/app`, anonymous and widget endpoints in `plane/space`, and CI endpoints in `plane/api` (`/api/v1`). Shared behaviour lives in `plane/utils/release/`, so the three HTTP surfaces cannot drift. Frontend code follows the existing split: the editor in `apps/web`, public pages and feed in `apps/space`, API clients in `packages/services`, types in `packages/types`, and the widget as its own package like `packages/editor`.

## Delivery sequencing (from spec priorities)

- **P1 (MVP, US1–US3)**: models and migration, release CRUD, paste and picker, notes on `Issue`, section map, transitions and approval, publish worker and fan-out (page cache, webhook, email for confirmed subscribers), image copy and publish log, release editor UI, changelog settings for the admin, rollout flag. Behind `RELEASES_ENABLED` and the workspace boolean.
- **P2 (US4–US7)**: public changelog pages and feed in `apps/space`, preview for members, subscriber confirm and unsubscribe, full settings UI including approvers and internal hosts.
- **P3 (US8–US10)**: widget package, identity token and secret, reactions and feedback, audiences in all surfaces, `/api/v1` CI API.

Tasks for each band are produced by `/speckit-tasks`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations to justify. Three items add weight and are recorded for review:

| Item | Why needed | Simpler alternative rejected because |
|------|-----------|--------------------------------------|
| Separate `identity_secret` (R-11) | The widget key is public in the snippet; tokens signed with it would let anyone claim an audience (spec Assumptions, Goal 5) | Signing with the public key breaks SC-006 |
| Edge TTL 60 s with Redis version counter (R-10) | Reconciles FR-070 (≤5 min) with FR-071 (≤1 min) and SC-005 | A 300-second edge TTL breaks FR-071 after edits |
| Separate widget package with Shadow DOM (R-16) | Widget must load within SC-004 on any host page without a framework runtime | Embedding React in the widget adds payload and style conflicts |

## Post-design Constitution re-check

Re-checked after Phase 1 artifacts were written.

- Typing, dependencies, migrations, tests, copyright, i18n and PR rules: still PASS. The data model and contracts introduce no new Python or Node dependency beyond the new internal `@plane/changelog-widget` package.
- Feature flag gap (R-09): still open. It is a decision the reviewer should confirm, not a plan defect.
- Constitution file: still the unfilled template. Recommend running `/speckit-constitution` before the implementation phase so future plans have real gates.
- New risks from design, all recorded in research.md: paste resolves across projects (R-03, needs security owner sign-off); identity secret in plain text (R-11); image copy trusts the internal-host allow-list (R-08).

**Re-check result**: PASS with the three open items above. No new violation.

## Open decisions for reviewers

These were decided without a reviewer during this run. Each is recorded in research.md and can be changed without rewriting the rest of the plan.

1. Rollout flag mechanism: env var plus workspace boolean (R-09).
2. Paste scope: workspace-wide resolution, identifier and title only (R-03).
3. Edge cache: 60 seconds, not 300 (R-10).
4. Identity secret storage: plain text (R-11).
5. Widget technology: vanilla TypeScript with Shadow DOM (R-16).
6. Feed served from the space app as a resource route that proxies the API (public-api.md).
