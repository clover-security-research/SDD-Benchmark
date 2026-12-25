# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-changelog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-changelog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a workspace-level **Releases** capability to Plane: a release groups work items from any projects, drafts release notes from work items (a per-item *Release note* field with a labelled fallback draft), runs an optional review and approval gate, and publishes an immutable, sanitized **snapshot** to a public changelog (page, release pages, RSS/Atom feed), an embeddable "What's new" widget with audience-targeted entries and identity tokens, and double-opt-in email updates. Publishing is idempotent, runs as a Celery task, copies external and internal images into the product through the existing SSRF-safe fetch helper, and refuses to publish empty releases.

Technical approach (from Phase 0 research, see [research.md](./research.md)):

- **Backend**: new Django app models in `apps/api/plane/db/models/release.py` (one migration), DRF views in the existing `plane/app` (authenticated, workspace-scoped) and `plane/space` (public, session-aware, widget) API packages, Celery tasks for scheduling (60 s beat), publishing, image copying, and email batches.
- **Public surfaces**: the changelog page and release pages are server-rendered routes in `apps/space` (served behind the CDN in front of Space); the widget is a static script in `apps/space/public` that calls the public API with a widget key.
- **Authoring UI**: release list, release editor, review/publish controls, activity and publish log, and settings in `apps/web`, using the existing MobX store, `@makeplane/propel` primitives, and `@plane/editor` for notes.
- **Shared rules**: version parsing, section grouping, audience filtering, and snapshot building live in pure Python helpers under `plane/utils/release/`, so the publish path, feed, page, widget and emails read one code path.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript in strict mode for `apps/web`, `apps/space` and `packages/*`

**Primary Dependencies**: Backend: Django 5.2, Django REST Framework 3.18, Celery 5.5 with `django_celery_beat` (DatabaseScheduler), PyJWT (identity tokens), `nh3` (HTML sanitizing), `requests` plus `plane.utils.url_security` (SSRF-safe image fetch). Frontend: React Router 7, MobX / `mobx-react`, SWR, `@makeplane/propel` (primitives), `@plane/editor` (TipTap-based rich text), `@plane/blocks` (composite components), `@plane/i18n`.

**Storage**: PostgreSQL (new tables in the `db` app), Redis (existing cache and Celery broker), existing file storage for copied images (`django-storages` S3-compatible backend, same as `FileAsset`).

**Testing**: pytest with pytest-django in `apps/api` (markers `unit`, `contract`, `integration`; run with `docker compose -f docker-compose-test.yml`); Vitest is available in `packages/editor` and is used for any shared TS logic; `react-router typegen && tsc --noEmit`, `oxlint` and `oxfmt --check` for `apps/web`, `apps/space`, and `packages/*`.

**Target Platform**: Linux containers (`Dockerfile.api`, `Dockerfile.web`, `Dockerfile.space`); self-managed 1.15 and Plane Cloud; public pages and the widget script served through the CDN in front of Space.

**Project Type**: Web application: multi-app pnpm/turbo monorepo with a Django API, plus React Router web and Space apps.

**Performance Goals**: Changelog page p95 < 200 ms at the CDN edge (SC-006); widget entries p95 < 150 ms at the CDN edge with ≥ 95 % cache hits (SC-007); scheduled releases visible within 60 s of their publish time (SC-003); scheduler interval configurable, default 60 s (FR-056).

**Constraints**:
- Release rules: version ≤ 40 characters; paste ≤ 500 identifiers; release note ≤ 2,000 plain-text characters; widget identity tokens ≤ 24 h; subscription confirmation ≤ 48 h.
- Images: ≤ 10 MB (instance-configurable); 5 redirects max; 30 s timeout; any content type accepted.
- Privacy: no audience-restricted content in the page, feed, emails or widget responses (SC-008); no internal URLs leaked to readers (FR-051); Guests have no access (FR-011).
- Publishing must be atomic from a reader's view: a feed read sees the release fully before or fully after a publish (edge case).
- Feature gated by the `releases` flag (FR-050).
- Repo rules: every new `.py`, `.ts`, `.tsx` file carries the `COPYRIGHT.txt` header; UI strings go through `packages/i18n` (`en` first, `pnpm --filter=@plane/i18n sync:check`); migrations generated with `makemigrations` (updates `apps/api/migrations_lockfile.txt`).

**Scale/Scope**: Planning assumption (not in the spec, to confirm with design partners): tens of releases per workspace per year, up to ~20 patch releases a month for the heaviest partner, and up to tens of thousands of subscribers per workspace, handled by batched sends. The feed cap of 50 releases (FR-032) and the 500-identifier paste cap bound per-request work.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no ratified principles, sections or gates, so there are no constitutional gates to evaluate. As a substitute, the gates below come from the repository's own rules in `AGENTS.md` and the spec's constraints. They were evaluated against this plan:

| Gate | Source | Status |
|------|--------|--------|
| Use the repo's existing stack, not a new framework or dependency family | `AGENTS.md`, `apps/api/pyproject.toml` | PASS. Only existing dependencies are used (Django, DRF, Celery, PyJWT, nh3, requests). No new package is required; if one becomes necessary it is added with `uv add` and committed with `uv.lock`. |
| Backend dependency changes go through uv | `AGENTS.md` | PASS. No dependency change planned. |
| Primitives from `@makeplane/propel`; Plane-specific composites in `@plane/blocks` | `AGENTS.md` | PASS. Planned as a constraint for the UI tasks. |
| MobX stores in each app's `store/` folder; shared stores in `packages/shared-state` | `AGENTS.md` | PASS. Web release store in `apps/web/store`; changelog store in `apps/space/store`. |
| Every feature has unit tests with the package's framework | `AGENTS.md` | PASS. pytest for the API (new `plane/tests/unit` and `plane/tests/contract` tests); Vitest for any shared TS logic. |
| Migrations via `makemigrations`, lockfile committed, never hand-edited | `AGENTS.md` | PASS. Planned as one migration in `apps/api/plane/db/migrations/`. |
| Translations: `en` first, all locales keep the same keys | `AGENTS.md` | PASS. Keys added to `packages/i18n/src/locales/en`; other locales through the `translate` skill. |
| `COPYRIGHT.txt` header on every new `.py`, `.ts`, `.tsx` | `AGENTS.md` | PASS. Enforced for every new file in the task list. |
| Spec FR-050: `releases` feature flag, instance-level off switch | `spec.md` | PASS. See research.md, decision D1. |
| Spec FR-011 / Guest access; spec SC-008 / no restricted content leaks | `spec.md` | PASS. Enforced in one shared snapshot filter used by page, feed, widget and email; see data-model.md. |

**Result**: PASS, with no violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
├── spec.md                 # Feature specification (input)
├── plan.md                 # This file (/speckit-plan output)
├── research.md             # Phase 0 output: decisions D1–D15
├── data-model.md           # Phase 1 output: entities, constraints, state machine, snapshot shape
├── quickstart.md           # Phase 1 output: run and validation guide
├── contracts/              # Phase 1 output
│   ├── workspace-releases-api.md   # authenticated app API (apps/api plane/app)
│   ├── public-changelog-api.md     # public page, feed, subscribe, preview (apps/api plane/space)
│   ├── widget-api.md               # widget script, identity tokens, entries, reactions, feedback
│   └── publish-webhook-and-email.md  # release.published payload and release email contract
├── checklists/
│   └── requirements.md     # existing spec checklist
└── tasks.md                # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Only the directories this feature touches are listed. Existing files are marked `(existing)`; everything else is new.

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   ├── release.py               # Release, ReleaseEditor, ReleaseSection, ReleaseItem,
│   │   │   │                            #   ReleaseActivity, ReleasePublishLog, ReleaseImage,
│   │   │   │                            #   ReleaseEmailDelivery (new)
│   │   │   ├── changelog.py             # ChangelogSettings, Audience, Subscriber, Reaction (new)
│   │   │   ├── issue.py                 # (existing) + release_note_html, release_note_stripped,
│   │   │   │                            #   release_note_updated_at, release_note_updated_by
│   │   │   └── __init__.py              # (existing) register new models
│   │   └── migrations/
│   │       └── 0126_releases_changelog.py   # generated by makemigrations (new)
│   ├── utils/
│   │   └── release/                     # pure helpers, no ORM at import time (new)
│   │       ├── __init__.py
│   │       ├── version.py               # parse MAJOR.MINOR.PATCH, v-prefix, sort key, is_patch
│   │       ├── sections.py              # label -> section mapping with workspace section map
│   │       ├── snapshot.py              # build sanitized, audience-tagged snapshot
│   │       ├── audience.py              # filter a snapshot for a reader's audience keys
│   │       ├── images.py                # copy images via url_security.pinned_fetch_following_redirects
│   │       ├── identity.py              # widget identity token verify (PyJWT, widget key)
│   │       └── draft.py                 # "Draft from work item" text: title + first paragraph
│   ├── app/
│   │   ├── views/release/               # (new) releases, items, sections, editors, review, publish
│   │   ├── serializers/release.py       # (new)
│   │   ├── urls/release.py              # (new) included from plane/app/urls
│   │   └── views/workspace.py           # (existing) only if workspace settings need an extra hook
│   ├── space/
│   │   ├── views/changelog.py           # (new) public page data, feed, subscribe, confirm, unsubscribe,
│   │   │                                #   widget entries, reactions, feedback
│   │   ├── serializer/changelog.py      # (new)
│   │   └── urls/changelog.py            # (new) included from plane/space/urls/__init__.py
│   ├── bgtasks/
│   │   ├── release_publish_task.py      # publish_release (idempotent, row-locked, images -> snapshot -> visible)
│   │   ├── release_schedule_task.py     # publish due scheduled releases (beat, every 60 s)
│   │   ├── release_email_task.py        # batched subscriber emails, confirmation emails
│   │   └── release_webhook_task.py      # release.published via existing webhook_send_task
│   ├── celery.py                        # (existing) add beat entries for scheduler (interval from settings)
│   ├── settings/common.py               # (existing) RELEASES_ENABLED, RELEASES_SCHEDULER_INTERVAL_SECONDS,
│   │                                    #   RELEASES_IMAGE_MAX_BYTES, cache-control values
│   ├── license/api/views/configuration.py  # (existing) expose releases flag to frontends
│   └── tests/
│       ├── unit/release/                # version, sections, snapshot, audience, draft, identity, images
│       ├── unit/bg_tasks/               # publish idempotency, scheduler, email batching
│       └── contract/release/            # API contracts for app, public and widget endpoints
apps/web/
├── app/routes/                          # (existing routes) + release list/editor/settings routes
├── store/release/                       # (new) MobX stores: releases, release editor, changelog settings
└── components/releases/                 # (new) list, editor, item row (draft label), review/publish
apps/space/
├── app/[workspaceSlug]/changelog/       # (new) page, release page, feed.xml route, preview ribbon
├── store/changelog/                     # (new) subscribe and reaction state
└── public/widget/                       # (new) widget.js static script (embed target)
packages/
├── i18n/src/locales/en/releases.json    # (new namespace) + other locales via translate skill
└── types/src/releases.ts                # (new) shared TS types for API payloads
```

**Structure Decision**: Keep the feature inside the existing three-app layout, with no new service or package. The authenticated surface goes in `plane/app` and the web app; the public surfaces (page, feed, subscribe, widget API) go in `plane/space` and the Space app, because Space is already the public, CDN-fronted, session-aware surface (the spec's stated dependency). Pure rules live in `plane/utils/release/` so the page, feed, widget, email and publish paths share one implementation of snapshot filtering and sorting. A single Celery task performs publish, which keeps the visibility switch and the snapshot write in one transaction.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The design adds three new public surfaces (feed, subscribe, widget API) and one background scheduler. Each is required by a stated FR, and each reuses an existing mechanism (Space API, Celery beat, existing email and webhook systems). No new service or framework is introduced.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | — | — |
