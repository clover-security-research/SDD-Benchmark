# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-public-changelog` (detached HEAD; no branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

## Summary

Add a workspace-level **Release** object (cross-project work items, per-item release notes, review/approval, scheduled publishing), and publish it to a public changelog page, Atom/RSS feed, embeddable "What's new" widget (audience-targeted), and subscriber email.

Technical approach, all inside the existing monorepo:

- **Backend (`apps/api`, Django/DRF/Celery)**: new `releases` model group in `plane.db.models`, new views under `plane/app` (authenticated workspace UI), `plane/api` (API-key automation), and `plane/space` (anonymous public + widget). Publishing is a Celery task guarded by a row lock that freezes a sanitised, audience-tagged **snapshot** (JSON) and copies external images via the existing SSRF-safe `plane.utils.url_security.pinned_fetch_following_redirects`. A minutely Celery beat task publishes due scheduled releases. Email, webhook and cache purge hang off the same single publish transition.
- **Public caching**: only audience-neutral responses are cacheable (`Cache-Control: public`, short `s-maxage`, keyed by widget key *version*); reader-dependent responses (identified, preview) are `private, no-store` with `Vary`. Publish/edit/archive bump a per-workspace changelog version in Redis, which is part of the cache key, so invalidation is immediate and key regeneration takes effect at once.
- **Web (`apps/web`)**: Releases list/editor/settings routes, a Release note field on work-item detail/peek, a release picker. **Space (`apps/space`)**: `:workspaceSlug/changelog` and `:workspaceSlug/changelog/:versionSlug` public pages. **Widget**: a small standalone script built and served as a static asset.
- **Widget identity**: HS256 token verified against a separate per-workspace *signing secret*; public *widget key* only selects the workspace.

## Technical Context

**Language/Version**: Python 3.12 (Django 4.2-line + DRF, Celery) for `apps/api`; TypeScript (strict), React 18/19 with React Router v7 for `apps/web` and `apps/space`

**Primary Dependencies**: Django REST Framework, Celery + django_celery_beat, django-redis, boto3/django-storages (existing storage), `requests` via `plane.utils.url_security`, `nh3`/existing HTML sanitiser in `plane.utils.html_processor`/`content_validator` (confirmed present, see research R7), PyJWT (already in `pyproject.toml`), MobX stores, `@makeplane/propel` + `@plane/blocks` UI, `@plane/editor` rich text, `@plane/i18n`

**Storage**: PostgreSQL (new tables, one migration set, no backfill), Redis (cache version counters, rate limits, publish locks as defence-in-depth), S3/MinIO via `FileAsset` for copied images

**Testing**: pytest (`apps/api/plane/tests/unit`, `contract`) in `docker-compose-test.yml`; frontend unit tests with each package's existing runner (vitest where present); `pnpm check` for lint/types/format

**Target Platform**: Linux containers (Docker/K8s), Caddy proxy in front (`apps/proxy`), optional CDN/edge on Cloud

**Project Type**: Web application (Django API + React web/space apps + Celery workers) in a pnpm/turbo monorepo

**Performance Goals**: changelog page TTFB p95 < 200 ms and widget entries p95 < 150 ms at the edge; ≥ 95% widget requests edge-served; paste of 500 identifiers resolved < 10 s (single batched query); scheduled publish within 60 s

**Constraints**: zero leakage of unpublished/audience-targeted content (incl. caches and forged tokens); SSRF-safe image fetching (no private/metadata addresses unless admin-listed; metadata always blocked); publish idempotent under races; widget script small and non-blocking; every new `.py/.ts/.tsx` file has the `COPYRIGHT.txt` header; locales kept in sync across all languages

**Scale/Scope**: up to 500 items per paste; very large subscriber lists (500-per-batch send); 50-release feed; 20-entry widget; ~10 user-facing surfaces (see Project Structure)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template (no ratified principles), so there are no formal gates. In their place the plan is checked against the binding rules in `AGENTS.md`:

| Rule (AGENTS.md) | Status |
|---|---|
| Use existing stack (Django/DRF/Celery, React Router, MobX, propel/blocks) | Pass |
| Migrations via `makemigrations`, commit `migrations_lockfile.txt`, never hand-edit | Pass (task requirement) |
| Python deps via `uv` (`pyproject.toml` + `uv.lock`) | Pass (only if a dep is missing) |
| Tests required per feature, per package's framework | Pass (see Testing) |
| Translations in `packages/i18n` for every locale; `sync:check` | Pass (task requirement) |
| COPYRIGHT header on new `.py/.ts/.tsx` | Pass (task requirement) |
| MobX stores in app `store/` folders | Pass |

**Result**: no violations; Complexity Tracking is empty. **Post-design re-check**: still pass; the design adds no new app/service, reuses existing infrastructure (see research R1–R12).

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-public-changelog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md        # authenticated workspace endpoints
│   ├── public-api.md     # anonymous page/feed/subscribe endpoints
│   ├── widget-api.md     # widget endpoints + identity token + caching rules
│   ├── automation-api.md # API-key endpoints
│   └── webhook-event.md  # release.published payload
└── tasks.md              # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/release.py            # Release, ReleaseEditor, ReleaseSection, ReleaseItem, ReleaseActivity,
│                                   # ReleaseImage, ReleasePublishLog, ChangelogSettings, ChangelogAudience,
│                                   # ChangelogSubscriber, ReleaseReaction
├── db/models/issue.py              # + Issue.release_note_html / release_note_json fields
├── db/migrations/                  # generated via makemigrations (+ migrations_lockfile.txt)
├── app/
│   ├── permissions/release.py      # owner/editor/admin/approver checks
│   ├── serializers/release.py
│   ├── views/release/              # releases, items (+paste), sections, notes, review, schedule, activity, publish log
│   ├── views/changelog_settings.py # admin settings, audiences, approvers, section map, keys, image hosts
│   └── urls/release.py
├── api/views/release.py            # API-key create release / add items
├── space/
│   ├── views/changelog.py          # page list, release page, feed, subscribe/confirm/unsubscribe
│   ├── views/widget.py             # entries, react, feedback, identity
│   └── urls/changelog.py
├── bgtasks/
│   ├── release_publish_task.py     # publish_release (idempotent), render snapshot, purge, webhook
│   ├── release_schedule_task.py    # beat: publish due scheduled releases (every minute)
│   ├── release_image_task.py       # SSRF-safe image copy using utils/url_security
│   └── changelog_email_task.py     # batched subscriber email (500/batch)
├── utils/changelog/                # snapshot renderer, sanitiser, version parser, token verify, cache version, paste parser
├── throttles/changelog.py          # subscribe/confirm/react/feedback throttles
├── license/                        # instance flag for Releases (self-managed switch)
└── tests/{unit,contract}/…         # per area, see Testing

apps/web/
├── app/routes/core.ts (+extended.ts)   # releases, release detail/editor, changelog settings routes
├── app/(all)/[workspaceSlug]/(projects)/releases/…
├── app/(all)/[workspaceSlug]/(settings)/settings/changelog/…
├── core/… release-note field in work-item detail/peek (follow existing issue-detail component layout)
├── store/release/                      # MobX stores
└── services/release.service.ts

apps/space/
├── app/routes.ts                       # + :workspaceSlug/changelog, :workspaceSlug/changelog/:versionSlug
├── app/[workspaceSlug]/changelog/…
└── components/changelog/

packages/
├── types/src/release.ts                # shared types
├── i18n/src/locales/<lang>/            # new strings, all locales
├── constants/…                         # status/section-map defaults, feature flag key
└── blocks/…                            # only if a composite component is reused by web and space
apps/proxy/Caddyfile*.ce                # route the feed/changelog + widget script, cache headers pass-through
apps/widget/ (or packages/widget)       # standalone widget bundle, size budget enforced in build
```

**Structure Decision**: Extend the existing monorepo in place. Backend follows the repo's three-surface convention (`app` = session, `api` = API key, `space` = public). Frontend adds routes to `web` and `space`. The widget is a separate, dependency-free bundle (new workspace package) so it stays small and cannot pull in the React apps. Location (`apps/widget` vs `packages/widget`) is fixed in tasks; either needs the `workspace:*`/`catalog:` conventions.

## Complexity Tracking

No constitution violations to justify.
