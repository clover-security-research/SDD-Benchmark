# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

## Summary

Add a workspace-level **Release** object (items from any project, sections, notes, review/approval, scheduled publishing), a frozen **published snapshot** that feeds every public surface (changelog page, RSS/Atom feed, "What's new" widget, subscriber email), plus admin settings. Technical approach, grounded in the existing Plane stack:

- **Backend** (`apps/api`, Django 4.x/DRF, Celery, Redis, Postgres): new `releases` model module under `plane/db/models/`, authenticated endpoints under `plane/app/` (session) and `plane/api/` (API-key, for CI), anonymous/identified read endpoints under `plane/space/` (`/api/public/...`). Publishing is one idempotent service function guarded by a row lock, called from the API view and from a Celery beat task (every `RELEASE_SCHEDULE_CHECK_INTERVAL`, default 60 s). Image copy reuses the existing SSRF-safe `pinned_fetch_following_redirects` (`plane/utils/url_security.py`). HTML is sanitised with the existing `nh3`. Identify tokens use the existing `PyJWT`.
- **Public pages** (`apps/space`, React Router app that already serves public pages): changelog list, release page, feed link, subscribe/confirm/unsubscribe screens. Feed and widget script are served by the API.
- **In-app UI** (`apps/web` + `packages/services`, `packages/types`, `packages/i18n`): Releases list/detail/editor, Release note field on work items, changelog settings (workspace admin). MobX stores under `apps/web/store`.
- **Widget**: a small standalone script (`apps/space` static build output or served by API), built from a new `packages/` entry only if the existing build can emit it; otherwise a static asset in `apps/space/public` (see research R12).
- Security-critical decisions D1–D11 of the spec are implemented as design rules (research R3–R9).

## Technical Context

**Language/Version**: Python 3.12 (Django, DRF, Celery); TypeScript (strict) for web/space/packages

**Primary Dependencies**: Django + DRF, Celery + django_celery_beat, django-redis, `nh3` (sanitise), `PyJWT` (identify/preview tokens), `requests` via `plane.utils.url_security` (SSRF-safe fetch), `lxml` (feed XML), existing email stack (`plane.utils.email`, `bgtasks/*_email_task`), existing webhook task (`bgtasks/webhook_task.py`). React Router + MobX + `@makeplane/propel`, `@plane/blocks`, `@plane/editor`, `@plane/i18n`. No new third-party dependency planned (image type is verified by magic-byte sniffing; see R6).

**Storage**: PostgreSQL (new tables, see data-model.md); S3/MinIO via existing `FileAsset` + storage layer for note images and copied images; Redis for response cache, rate limits, preview-code and widget-key lookups.

**Testing**: pytest (`apps/api/plane/tests/{unit,contract}`, Docker stack `docker-compose-test.yml`); frontend unit tests with each package's existing framework (vitest where present); i18n `sync:check`.

**Target Platform**: Linux server (Docker/K8s), Plane Cloud and self-managed; modern browsers; widget on arbitrary third-party hosts.

**Project Type**: Web application, monorepo (Django API + React apps + shared packages).

**Performance Goals**: Anonymous page first byte <200 ms p95 and widget entries <150 ms p95 at the edge with ≥95% cache hit for anonymous widget loads (SC-006); scheduled release visible ≤60 s (SC-004); 500-item paste resolved in one request.

**Constraints**: Nothing unpublished/targeted may ever enter a shared cache entry (D3); per-request widget-key validation (FR-039); size limit 10 MB / 30 s / 5 redirects per image; one publish = one email set, one webhook, one activity (FR-022); additive migrations only, no backfill.

**Scale/Scope**: Releases up to a few hundred items; 500-row paste; subscriber lists in the tens of thousands (batched email); 50-release feed; 20-entry widget.

All Technical Context items are resolved; no `NEEDS CLARIFICATION` remain (decisions in [research.md](./research.md)).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no project-specific gates to evaluate. The binding rules are therefore taken from `AGENTS.md`, and the plan is checked against them:

| Rule (AGENTS.md) | Status |
|---|---|
| Use existing languages/frameworks/structure; `workspace:*` and `catalog:` deps | PASS – no new deps; new frontend code goes in existing apps/packages |
| TypeScript strict, camelCase/PascalCase naming, oxfmt/OxLint | PASS |
| MobX stores in `apps/web/store` (shared across apps → `packages/shared-state`) | PASS – release stores in `apps/web/store`; space app uses plain service calls |
| Primitives from `@makeplane/propel`; composites in `@plane/blocks` | PASS |
| All features need unit tests; backend tests per `TESTING_GUIDE.md` | PASS – test plan in research R14 |
| Migrations via `makemigrations -n`, lockfile committed, never hand-edited | PASS – quickstart/tasks use the command |
| Translations in `packages/i18n` for all locales with `sync:check`; `translate` skill | PASS – FR-051 |
| New `.py/.ts/.tsx` files carry the COPYRIGHT header | PASS – noted for tasks |
| PRs against `preview` | n/a to planning |

**Gate result**: PASS (pre-research and post-design). Re-checked after Phase 1: the design adds no new dependency, project or service; the one structural addition (widget bundle) is justified in R12 and Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-public-changelog/
├── plan.md
├── spec.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md            # authenticated workspace endpoints (web app)
│   ├── public-api.md         # anonymous/identified read + subscriber/reaction endpoints
│   ├── developer-api.md      # /api/v1 subset for CI
│   ├── identity-token.md     # widget JWT + preview code
│   └── webhook-event.md      # release.published payload
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/release.py                  # Release, ReleaseEditor, ReleaseSection, ReleaseItem, ReleaseActivity,
│                                         # ReleasePublishedSnapshot, ReleasePublishLog, ChangelogSettings,
│                                         # ChangelogAudience, ChangelogSubscriber, ChangelogReaction,
│                                         # ChangelogReadState, ChangelogPreviewCode (+ Issue.release_note fields)
├── db/models/__init__.py                 # export new models
├── db/migrations/01xx_*.py               # generated via makemigrations -n releases_*; lockfile updated
├── app/serializers/release.py            # + views in app/views/release/ and app/urls/release.py
├── app/views/release/{base,items,notes,review,settings,audiences,preview}.py
├── api/views/release.py, api/urls/release.py, api/serializers/release.py   # CI subset
├── space/views/changelog.py, space/urls/changelog.py                      # public read, subscribe, react, feedback, feed
├── utils/releases/
│   ├── versioning.py                     # parse/sort versions, unique slug
│   ├── permissions.py                    # release roles (owner/editor/approver/admin)
│   ├── workflow.py                       # status transitions + guards (D4, patch rule)
│   ├── publish.py                        # idempotent publish, snapshot build, sanitise
│   ├── images.py                         # SSRF-safe copy, sniffing, publish log
│   ├── identity.py                       # JWT verify, preview codes
│   ├── cache.py                          # public cache keys + invalidation
│   └── paste.py                          # identifier/link resolution
├── bgtasks/release_task.py               # scheduled publish sweep, publish fan-out, image copy, overdue flagging
├── bgtasks/changelog_email_task.py       # confirm + release emails (batched)
├── templates/emails/changelog_*.html
├── throttles/changelog.py
├── celery.py                             # beat entry
├── utils/instance_config_variables/core.py   # RELEASES_ENABLED, RELEASE_IMAGE_MAX_BYTES, RELEASE_SCHEDULE_CHECK_INTERVAL
└── tests/{unit,contract}/…/release*      # per research R14

apps/space/app/[workspaceSlug]/changelog/ # list, [version], subscribe/confirm/unsubscribe routes
apps/space/public/widget/                 # widget script (R12)
apps/web/app/routes/…                     # releases routes (core.ts)
apps/web/core/components/releases/        # list, editor, review bar, activity, publish log, paste dialog
apps/web/core/components/issues/release-note/   # Release note field for detail/peek
apps/web/core/components/settings/changelog/    # admin settings (audiences, approvers, widget, hosts)
apps/web/store/release/                   # MobX stores
packages/services/src/release/            # API service classes
packages/types/src/release.ts             # shared types
packages/i18n/src/locales/*/              # new namespace/keys in every locale
packages/constants/                       # release status/role constants
```

**Structure Decision**: Follow Plane's existing split — web app + public "space" app + Django API with three URL surfaces (`app`, `api/v1`, `space`) — rather than a new service. Public endpoints live in the existing `plane.space` surface (`/api/public/`), which already has anonymous throttling and deploy-board precedent.

## Complexity Tracking

| Violation / addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Standalone widget script (non-React bundle) | Must embed on third-party sites with one snippet, small, theme-aware | Embedding the space React app in an iframe cannot show an in-host badge/unread count and would need third-party cookies |
| Separate published-snapshot table | Page/feed/widget/email must never read live data (FR-023, D6) | Rendering live from items would leak edits/targeted content and break "item edits never change published notes" |
| Widget build step (`vite.widget.config.ts`, `build:widget`) | Emits `apps/space/public/widget/plane-changelog.js` as one IIFE from the TS source (R12); runs before `dev`/`build` of space; the generated `.js` is gitignored | Committing compiled output drifts from the source and needs manual rebuilds |
