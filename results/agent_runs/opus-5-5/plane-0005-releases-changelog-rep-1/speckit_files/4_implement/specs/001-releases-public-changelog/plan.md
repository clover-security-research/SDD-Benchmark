# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a workspace-level **Release** that collects work items from any project, a per-work-item **Release note** field, a release editor with sections and audience targeting, a review/approval and scheduled-publish workflow, and four public surfaces fed from an unchangeable **published snapshot**: a Space changelog page and release pages, an RSS/Atom feed, an embeddable "What's new" widget with HS256-identified readers, and double-opt-in subscriber email.

Technical approach (details in [research.md](./research.md)):

- **Backend**: New models in `plane.db` (one migration). A shared domain layer in `apps/api/plane/utils/releases/` holds the state machine, permissions, version, paste, sanitize, audience, image-import, identify-token and cache logic. App, Space and `/api/v1` views call this same layer.
- **Scheduling**: A Celery ETA task plus a per-minute beat sweep, both safe to repeat (row lock plus conditional status update), so a release publishes exactly once and within 60 s (R-07).
- **Image import**: Images are copied at publish through the existing SSRF-safe `pinned_fetch_following_redirects` and `read_capped_body`. The type is checked from the bytes (raster only), and images are served by a streaming endpoint with `nosniff` (R-11).
- **Caching**: Reader-independent endpoints never read cookies or tokens and are shared-cached for 50 s, with Redis generation-key invalidation. Preview and identified-reader data come from separate `no-store` endpoints, so shared caches can never mix readers (R-13).
- **Widget**: An iframe on Space plus a small loader script. Identify tokens go over `postMessage` and are signed with a separate admin-only secret (R-15, R-16).
- **Frontend**: MobX stores, routes and components in `apps/web` (releases list and editor, Settings → Changelog, Release note field). Space routes for the changelog, feed, widget, confirm and unsubscribe. Shared types, constants, services and pure helpers in `packages/*`.

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2.17, DRF 3.18.3) for `apps/api`. TypeScript (strict) with React and React Router v7 (framework mode, Vite) for `apps/web`, `apps/space` and `apps/admin`.

**Primary Dependencies**: Existing only. Django/DRF, Celery 5.5 plus django-celery-beat, `nh3` (sanitizing), `PyJWT` 2.15 (HS256 identify tokens), `requests` with `plane.utils.url_security` (SSRF-pinned fetch), `beautifulsoup4`, `boto3`/`django-storages` (`S3Storage`), `cryptography` via `plane.license.utils.encryption`, `drf-spectacular`. Frontend: MobX, `@makeplane/propel`, `@plane/blocks`, `@plane/editor` (RichTextEditor), `@plane/services`, `@plane/i18n`, `@atlaskit/pragmatic-drag-and-drop`. No new third-party runtime packages. `vitest` (catalog) is added as a dev dependency of `@plane/utils`.

**Storage**: PostgreSQL (new tables listed in [data-model.md](./data-model.md), plus columns on `issues` and `webhooks`). S3/MinIO for draft and public changelog images. Redis for the response cache, throttles and the Celery broker/results.

**Testing**: pytest + pytest-django + factory-boy + freezegun in the Docker test stack (`docker-compose-test.yml`), with unit and contract suites under `apps/api/plane/tests/`. vitest for `@plane/utils` and `@plane/services`.

**Target Platform**: Linux containers (API, Celery worker and beat), Node SSR for Space, browsers (web app, embedded widget in third-party pages). Self-managed and multi-tenant Cloud.

**Project Type**: Web application in a monorepo. Django API plus three React Router frontends plus shared packages.

**Performance Goals**: Changelog page TTFB < 200 ms p95 and widget entries < 150 ms p95 for anonymous readers at the edge. ≥ 95 % of anonymous widget requests served from cache (SC-006). Scheduled publish ≤ 60 s late at p99 (SC-004). Paste resolution of 500 identifiers in a single query.

**Constraints**: Embargo (nothing public before `publish_at`). No targeted content on shared or anonymous responses. Public cache ≤ 5 min, and changes visible ≤ 60 s. Image fetch ≤ 30 s, ≤ 5 redirects, ≤ 10 MB, raster only, public IPs only unless an instance admin allows otherwise (never loopback or metadata, never on Cloud). The Release note is ≤ 2,000 characters, the version ≤ 40, and a paste ≤ 500 entries. Identify token lifetime ≤ 24 h.

**Scale/Scope**: Releases with tens to hundreds of items. The feed holds 50 releases and the widget 20 entries. Subscribers per workspace may reach tens of thousands (fan-out in chunked Celery tasks). About 16 new tables, 2 altered tables, about 45 endpoints across app, Space and v1, and 6 Space routes plus 3 web routes.

No NEEDS CLARIFICATION items remain. All open points were decided in research.md (R-01 to R-28).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` has not been ratified yet (it is still the template, with no principles). The binding project rules in `AGENTS.md` are used as the gates instead.

| Gate (source: AGENTS.md) | Pre-research | Post-design | How the design complies |
|---|---|---|---|
| Use the existing stack and layout; internal deps via `workspace:*`, external via `catalog:` | ✅ | ✅ | No new runtime deps. `vitest` is added to `@plane/utils` from `catalog:`. The code goes in the existing `plane.db`, `app`, `space`, `api`, `bgtasks` and `utils` folders and the existing app and package folders |
| TypeScript strict, all files typed | ✅ | ✅ | Types in `packages/types/src/release/`. The widget loader is TS and built by Vite |
| MobX stores in each app's `store/` | ✅ | ✅ | `apps/web/store/release/*`, `apps/space/store/changelog.store.ts`. Nothing is shared across apps, so nothing goes in `shared-state` |
| Primitives from `@makeplane/propel`, composites from `@plane/blocks` (subpath imports) | ✅ | ✅ | UI is built only from these. No new primitives |
| Every feature has unit tests with the existing framework for its package | ✅ | ✅ | pytest unit and contract suites (R-28). vitest in `@plane/utils` and `@plane/services` |
| Migrations through `makemigrations` and a committed `migrations_lockfile.txt` | ✅ | ✅ | One migration `db/0126_releases_changelog`. No hand edits. No backfill |
| Backend deps through uv (`pyproject.toml` + `uv.lock`) | ✅ | ✅ | No Python dependency changes |
| Translations: `en` is the source of truth, all locales have the same keys, `sync:check` | ✅ | ✅ | New `release.json` namespace plus settings keys in every locale, using the `translate` skill |
| COPYRIGHT header on new `.py`, `.ts` and `.tsx` files | ✅ | ✅ | Applies to every new source file. Migrations are exempt per `COPYRIGHT_CHECK.md` |
| Error handling with try/except and proper logging | ✅ | ✅ | Domain errors are typed (`ReleaseTransitionError`, `ReleasePermissionError`, `ImageImportError(category)`) and mapped to the HTTP codes in the contracts. Failures go to `log_exception` |
| PRs target `preview` | n/a | n/a | Handled at PR time |

**Result**: PASS. There are no violations, so Complexity Tracking is limited to two noted design choices.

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
│   ├── public-changelog-api.md
│   ├── external-api-v1.md
│   └── ui-routes-and-widget.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── plane/db/models/
│   ├── release.py            # Release, ReleaseEditor, ReleaseSection, ReleaseItem, ReleaseAudienceTarget,
│   │                         # ReleaseSnapshot, ReleasePublishLogEntry, ReleaseActivity, ReleaseSlugAlias,
│   │                         # ReleaseEmailDelivery
│   ├── changelog.py          # ChangelogSetting, ChangelogApprover, Audience, ChangelogSubscriber,
│   │                         # ChangelogReaction, ChangelogReaderState
│   ├── issue.py              # + release_note_html, release_note_stripped
│   ├── webhook.py            # + release
│   └── asset.py              # + RELEASE_DESCRIPTION, CHANGELOG_IMAGE
├── plane/db/migrations/0126_releases_changelog.py
├── migrations_lockfile.txt   # rewritten by makemigrations
├── plane/utils/releases/
│   ├── __init__.py
│   ├── feature.py            # is_releases_enabled (instance + workspace)
│   ├── permissions.py        # can_view/edit/submit/approve/publish/archive/admin
│   ├── state.py              # transition table, atomic transitions, activity writes
│   ├── approval.py           # FR-031 approval-affecting change detection and withdrawal
│   ├── version.py            # parse_version, is_patch, slug building
│   ├── paste.py              # identifier and link parsing, visible-item resolution
│   ├── notes.py              # update_release_note (validation, issue activity, release activity)
│   ├── draft.py              # build_draft from title and first paragraph
│   ├── sections.py           # section map placement
│   ├── audience.py           # effective audiences, visibility filter
│   ├── sanitize.py           # sanitize_public_html (nh3 public allowlist)
│   ├── snapshot.py           # build and freeze snapshots, public/identified/preview projections
│   ├── image_import.py       # SSRF-safe fetch, magic-byte check, storage copy, publish log
│   ├── identify.py           # HS256 identify-token verification
│   ├── secrets.py            # widget key and identify secret generation/encryption
│   ├── cache.py              # generation keys, cache headers, optional CDN purge
│   ├── feed.py               # RSS 2.0 / Atom rendering
│   └── membership.py         # owner transfer and editor cleanup on member removal
├── plane/app/views/release/  # base.py, item.py, section.py, workflow.py, activity.py, settings.py, audience.py
├── plane/app/urls/release.py # + include in plane/app/urls/__init__.py
├── plane/app/serializers/release.py
├── plane/space/views/changelog.py, plane/space/urls/changelog.py, plane/space/serializer/changelog.py
├── plane/api/views/release.py, plane/api/urls/release.py, plane/api/serializers/release.py
├── plane/license/api/views/…     # workspace releases toggle for instance admins
├── plane/throttles/changelog.py  # subscribe, reaction, feedback throttles
├── plane/bgtasks/
│   ├── release_publish_task.py   # publish_scheduled_release (ETA), publish_due_releases (beat), publish pipeline
│   ├── release_email_task.py     # confirmation, fan-out, per-subscriber send
│   ├── issue_activities_task.py  # + track_release_note
│   └── webhook_task.py           # + release event
├── plane/celery.py               # + every-minute beat entry
├── plane/utils/instance_config_variables/core.py  # + IS_RELEASES_ENABLED and CHANGELOG_* keys
├── templates/emails/changelog/   # confirm.html, release_published.html
└── plane/tests/
    ├── unit/utils/releases/      # version, paste, sanitize, audience, identify, image type, ssrf allowlist, state
    ├── unit/bg_tasks/            # publish idempotency, email idempotency, image import
    ├── contract/app/             # test_release_*_app.py
    ├── contract/space/           # (new) test_changelog_*.py
    └── contract/api/             # test_release_v1*.py, parity

packages/
├── types/src/release/            # IRelease, IReleaseItemRow, IChangelogSettings, IPublicRelease, IWidgetEntry …
├── constants/src/release.ts      # statuses, limits, default section map, emoji allowlist
├── services/src/release/         # ReleaseService, ChangelogSettingsService, ChangelogPublicService (+ vitest)
├── utils/src/release/            # version.ts, paste.ts, audience.ts (+ vitest, newly added to @plane/utils)
└── i18n/src/locales/<lang>/release.json  # new namespace in every locale (+ workspace-settings keys)

apps/web/
├── app/routes/core.ts            # + releases list/editor routes, + settings/changelog route
├── app/(all)/[workspaceSlug]/(projects)/releases/{page.tsx,layout.tsx,[releaseId]/page.tsx}
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx
├── store/release/                # release.store.ts, release-editor.store.ts, changelog-settings.store.ts
├── store/root.store.ts           # wire the stores in
├── components/releases/          # list, filters, editor, item-row, paste-modal, section, audience-picker,
│                                 # workflow-bar, schedule-modal, activity, publish-log
├── components/settings/changelog/ # branding, approvals, section-map, audiences, widget-snippet, secrets, image-hosts
├── components/issues/issue-detail/release-note/  # Release note block (detail + peek)
└── components/web-hooks/         # + "Releases" event option

apps/space/
├── app/routes.ts                 # + changelog routes (see contracts/ui-routes-and-widget.md)
├── app/[workspaceSlug]/changelog/{page.tsx,[releaseSlug]/page.tsx,feed.xml.ts,widget/page.tsx,
│                                  confirm/[token]/page.tsx,unsubscribe/[token]/page.tsx}
├── components/changelog/         # release-card, section, entry, preview-ribbon, subscribe-form, reactions, widget-*
├── store/changelog.store.ts
├── widget/loader.ts              # embed loader (Shadow DOM badge + iframe + postMessage)
├── vite.widget.config.ts         # builds public/widget/changelog.js
└── package.json                  # build script also runs the widget build

apps/admin/
└── app/(all)/(dashboard)/general/…  # "Releases" instance toggle and changelog image-host instance settings
```

**Structure Decision**: The existing monorepo layout is used as it is. Backend domain logic lives in `apps/api/plane/utils/releases/`, so the three API surfaces (app `/api/`, Space `/api/public/`, external `/api/v1/`) share the same permission and state rules (FR-057). Frontend follows each app's existing `app/`, `store/`, `components/` and `services/` split, with cross-app types, constants, services and pure helpers in `packages/*`. No new package or Django app is created.

## Phase 0: Research (complete)

See [research.md](./research.md). Key decisions: R-03 feature toggles · R-06 state machine and revisions of published releases · R-07 exactly-once scheduling · R-11 SSRF-safe image import · R-13 cache split · R-15/R-16 widget and identify token · R-17 paste visibility · R-21 email idempotency.

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, fields, constraints, state invariants, visibility rules.
- [contracts/app-api.md](./contracts/app-api.md): authenticated app endpoints, settings, instance toggles, webhook payload.
- [contracts/public-changelog-api.md](./contracts/public-changelog-api.md): public page and feed, widget, identify token, subscribers, public images, cache headers.
- [contracts/external-api-v1.md](./contracts/external-api-v1.md): CI endpoints and the parity rule.
- [contracts/ui-routes-and-widget.md](./contracts/ui-routes-and-widget.md): web and Space routes, embed snippet, postMessage protocol, email.
- [quickstart.md](./quickstart.md): automated and manual validation scenarios mapped to US1–US8.

**Constitution re-check (post-design)**: PASS. See the table above. No new dependencies, packages or Django apps. Tests are planned for every layer.

## Delivery order (input for /speckit-tasks)

1. Foundations: models and migration, feature toggles, permissions and state domain layer, types and constants (blocks every story).
2. US1 + US2 (P1): release CRUD, items, paste, sections, Release note field, editor UI.
3. US3 (P1): workflow, approval rules, FR-031, snapshot, scheduler, image import.
4. US8 + US4 (P2): settings, public page and release page, feed, cache layer.
5. US5 (P2): widget loader and iframe, identify tokens, reactions, feedback.
6. US6 (P3): preview. US7 (P3): subscribers and email.
7. Cross-cutting: webhooks, v1 API and parity tests, i18n for all locales, admin toggle, ownership-transfer and deleted-item hooks.

## Complexity Tracking

No constitution or AGENTS.md violations. Two design choices are recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate endpoints for anonymous vs reader-dependent changelog data | Guarantees that shared caches never mix preview or targeted content into anonymous responses (FR-045, SC-005) | `Vary: Cookie` on one URL: CDNs handle it inconsistently, and the spec forbids cache keys that depend only on the URL when the response varies |
| Streaming proxy for public changelog images instead of presigned redirects | S3 presigned responses can't carry `X-Content-Type-Options: nosniff` (FR-037) | Presigned redirect: it can't meet the nosniff requirement. The long immutable cache headers keep proxy load low |
