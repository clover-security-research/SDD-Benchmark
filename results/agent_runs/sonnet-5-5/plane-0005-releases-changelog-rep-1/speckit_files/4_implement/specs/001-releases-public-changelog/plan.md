# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

## Summary

Add a workspace-level **Release** object (collects work items from many projects), a per-work-item **Release note**, a review/approve/schedule/publish state machine, a frozen published **snapshot** that is the only source for every public surface, a public changelog page + feed + in-app widget + subscriber email, audience targeting, and SSRF-safe image copying at publish.

Approach (details in [research.md](./research.md)):

- **Backend** (`apps/api`, Django/DRF/Celery/Postgres/Redis): new `db` models + one migration; authenticated endpoints under `plane/app` (`/api/workspaces/<slug>/releases/...`), the CI-facing subset under `plane/api` (API-key, `/api/v1/...`), anonymous/widget endpoints under `plane/space` (`/api/public/changelog/...`). Publishing is a Celery task driven by a beat entry, guarded by a row lock + status compare-and-set so it runs once. Image copy reuses `plane.utils.url_security.pinned_fetch_following_redirects` / `plane.utils.ip_address`.
- **Web** (`apps/web`): Releases list, release editor, changelog settings (admin) screens; Release note field on work item detail/peek. Types in `packages/types`, endpoints/constants in `packages/constants`, API client in `packages/services`, strings in `packages/i18n` (every locale, `sync:check`), MobX store in `apps/web/store`.
- **Public** (`apps/space`): `/{workspace}/changelog`, release page, and the embeddable widget script; feed served directly by the API as `feed.xml` through the proxy.
- **Safety decisions from the spec's assumptions A1–A5** are design constraints: feed = published only; preview/audience responses `Cache-Control: private, no-store` and never share a cache key with anonymous responses; assertions verified with a separate identity secret; image fetch default-deny for private networks.

## Technical Context

**Language/Version**: Python 3.12 (Django + DRF, Celery), TypeScript (strict) with React Router (apps/web, apps/space), pnpm/turbo monorepo

**Primary Dependencies**: Django REST Framework, Celery + django_celery_beat, django_redis, boto3/S3Storage (existing asset pipeline), `requests` via `plane.utils.url_security`, `PyJWT` (already used for auth flows — confirm in `pyproject.toml`; otherwise stdlib HMAC), `nh3`/existing `plane.utils.html_processor` + `content_validator` for sanitization, Pillow for image verification (add via `uv add` if absent), MobX, SWR, `@plane/editor`, `@makeplane/propel`, `@plane/blocks`

**Storage**: PostgreSQL (new tables, see [data-model.md](./data-model.md)); S3/MinIO via existing `FileAsset`; Redis for caching, rate limits and widget/unread counters

**Testing**: pytest (unit/contract/smoke under `apps/api/plane/tests`, run via `docker-compose-test.yml`); frontend unit tests with each package's existing framework (vitest where present)

**Target Platform**: Self-hosted Docker/Kubernetes and Plane Cloud, behind the Caddy proxy (`apps/proxy`)

**Project Type**: Web application (Django API + React web/space apps + shared packages)

**Performance Goals**: Changelog TTFB < 200 ms p95, widget entries < 150 ms p95 at edge, ≥95% widget cache hits (SC-005); due releases live ≤ 60 s (SC-003); hundreds of items per release stay usable

**Constraints**: Nothing visible pre-publish; zero audience leakage including via shared caches; one publish and one email per subscriber per release under races/retries; image copy 30 s timeout, ≤5 redirects, 10 MB default (instance-configurable); beat interval default 60 s

**Scale/Scope**: ~10 new models, ~35 endpoints, 3 web screens + widget + 2 public pages, 1 migration, 1 beat task

No NEEDS CLARIFICATION remain; decisions are in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no constitutional gates to violate. The repository's `AGENTS.md` is treated as the binding standard and checked instead:

| Rule (AGENTS.md) | Status |
|---|---|
| Strict TS, `workspace:*`/`catalog:` deps, oxfmt/OxLint | Pass — planned, `pnpm check` in quickstart |
| Propel primitives + `@plane/blocks` for composites; MobX in app `store/` | Pass |
| Features require unit tests | Pass — test plan per layer below |
| Migrations via `makemigrations -n`, lockfile regenerated, not hand-edited | Pass — single migration `releases_initial` |
| uv-managed deps (`pyproject.toml` + `uv.lock`) | Pass — only if Pillow/JWT missing |
| i18n: all locales same keys, `sync:check` | Pass — `translate` skill during implementation |
| New `.py/.ts/.tsx` carry COPYRIGHT header | Pass — noted in tasks |
| PRs target `preview` | Pass |

**Post-design re-check**: Pass. No complexity violations (see tracking table).

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-public-changelog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── internal-api.md      # authenticated web API (+ CI subset)
│   ├── public-api.md        # anonymous, widget, feed, subscriber endpoints
│   └── events.md            # webhook event, identity assertion, snapshot shape
├── checklists/
└── tasks.md                 # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/release.py            # Release, ReleaseEditor, ReleaseSection, ReleaseItem, ReleaseActivity,
│                                   # ReleasePublishLog, ChangelogSettings, ChangelogAudience, ChangelogSubscriber,
│                                   # ChangelogReaction, ChangelogReadState, ChangelogEmailDelivery
├── db/models/issue.py              # + Issue.release_note (+ release_note_stripped for search)
├── db/migrations/01xx_releases_initial.py   # generated; migrations_lockfile.txt regenerated
├── app/{urls,views,serializers,permissions}/release.py, changelog_settings.py
├── api/{urls,views,serializers}/release.py          # API-key CI subset
├── space/{urls,views}/changelog.py                  # anonymous + widget + feed
├── bgtasks/release_publish_task.py                  # beat scan + publish_release + snapshot refresh
├── bgtasks/release_email_task.py                    # per-subscriber delivery, idempotent
├── bgtasks/release_image_copy.py                    # safe image copy
├── utils/release_versions.py, release_snapshot.py, release_identity.py
├── celery.py                       # + publish-due-releases beat entry
├── utils/instance_config_variables/core.py          # ENABLE_RELEASES, RELEASE_PUBLISH_BEAT_SECONDS, RELEASE_IMAGE_MAX_BYTES
└── tests/{unit,contract}/release/...
apps/web/app/(all)/[workspaceSlug]/(projects)/releases/…       # list + editor routes (registered in app/routes/core.ts)
apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/…   # admin settings
apps/web/store/release.store.ts
apps/space/app/[workspaceSlug]/changelog/…                     # page, release page; route added before :workspaceSlug/:projectId
apps/space/public/widget.js (or app/widget route)              # embeddable widget
apps/proxy/Caddyfile.*                                          # route feed.xml / widget to api/space
packages/{types,constants,services,i18n,blocks}/…
```

**Structure Decision**: Web application layout already in the repo. Authenticated logic goes in `plane/app`, API-key logic in `plane/api`, anonymous/token-less public logic in `plane/space` (existing home of public endpoints), keeping the permission boundary at the URL-module level.

## Complexity Tracking

No constitution violations. Intentional, justified size: one new bgtask module split into three files to keep publish, email and image copy independently retryable.
