# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-changelog` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-changelog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a workspace-level **release** that collects work items from any project, a **Release note** on every work item, a review-and-publish flow with scheduling, and reader-facing surfaces: a public changelog page and feed in Space, subscriber email, an embeddable "What's new" widget with audience targeting, and a `release.published` webhook.

Technical approach, in the repository's existing stack:

- **API (Django/DRF, `apps/api`)**: new models in the `db` app; app endpoints under `/api/workspaces/{slug}/releases/` and `/changelog-settings/`; public endpoints under `/api/public/workspaces/{slug}/changelog/`; a small API v1 surface. Domain logic sits in `plane/utils/releases/` (access, workflow, rendering, image retrieval, tokens, caching) so every entry point applies the same rules.
- **Background work (Celery)**: a beat sweep publishes scheduled releases exactly once under a row lock; tasks copy images, send subscriber email in batches and deliver the webhook.
- **Published snapshot**: rendered and sanitized on the server at publish; the page, feed, widget and email read only the snapshot, filtered per reader on the server.
- **Web (`apps/web`)**: Releases list and editor, Release note on work-item detail and peek view, Settings → Changelog.
- **Space (`apps/space`)**: server-rendered changelog pages and feed (always the anonymous response), client-side preview overlay for signed-in members, and the widget frame.
- **Widget**: a dependency-free loader script (new package) that shows a badge and an iframe hosted by Space.

Decisions and their reasons are in [research.md](./research.md); four of them should be confirmed by the spec author (R1, R4, R7, R13) and are listed under "Decisions to confirm" below.

## Technical Context

**Language/Version**: Python 3.12 (API, workers); TypeScript 5 / React (web, space, admin, packages)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, django-redis, `requests` through the existing pinned client in `plane/utils/url_security.py`, `nh3` and BeautifulSoup for HTML, PyJWT for identity tokens, `cryptography` (Fernet) for the stored identity secret, Django's `feedgenerator` for RSS/Atom, boto3/django-storages for object storage. Frontend: React Router 7 (web client-only, Space server-rendered), MobX, SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/editor`, `@plane/i18n`. **New**: `Pillow` (image verification, added with `uv add`, both `pyproject.toml` and `uv.lock` committed); new workspace package `@plane/changelog-widget` (no runtime dependencies).

**Storage**: PostgreSQL (new tables, one migration in the `db` app plus regenerated `migrations_lockfile.txt`); Redis (anonymous response cache, throttles, counters); S3-compatible object storage (copies of release images under random names)

**Testing**: pytest + pytest-django in `apps/api/plane/tests/{unit,contract}` run through `docker-compose-test.yml`; Vitest for `packages/changelog-widget` and `packages/services`; `pnpm check` (oxfmt, OxLint, tsc) for all apps

**Target Platform**: Linux containers (API, worker, beat-worker, web, space, admin, proxy); modern browsers; self-managed and Cloud

**Project Type**: Web application in a pnpm/turbo monorepo: Django API with background workers, three React apps, shared packages

**Performance Goals**: anonymous changelog page starts responding < 200 ms p95 and anonymous widget entries < 150 ms p95; ≥ 95% of anonymous widget entry requests answered from cache; scheduled releases live within 60 s after their time, never before; subscriber email within 15 minutes

**Constraints**: embargo (nothing about an unpublished release outside the workspace); targeted content never sent to readers who are not entitled; shared caching only for responses identical for all anonymous readers, at most 5 minutes; image retrieval limited to public addresses (plus enabled internal image hosts), 5 redirects, 30 s, 10 MB default; publish exactly once; paste limited to 500 entries; Release note ≤ 2,000 characters

**Scale/Scope**: workspaces with hundreds of releases; releases with up to a few hundred items and at most 200 distinct images; thousands of subscribers per workspace; widget embedded on every page of customers' apps (read-heavy, anonymous-dominated traffic). 11 user stories, 87 functional requirements, about 20 new tables, about 60 endpoints, about 15 new screens/panels

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles or gates. The gates below are taken from the repository's own rules in `AGENTS.md`, which the constitution would normally encode. Recommendation: run `/speckit-constitution` before `/speckit-tasks` if project principles should be enforced formally.

| Gate (source: `AGENTS.md`) | Before research | After design |
|---|---|---|
| Use the existing languages, frameworks and structure; `workspace:*` for internal packages, `catalog:` for external ones | Pass | Pass — one new Python dependency (Pillow) and one new workspace package, both justified below |
| Backend dependencies through uv, `pyproject.toml` and `uv.lock` committed together | Pass | Pass |
| Migrations generated with `makemigrations`, lockfile committed, never hand-edited | Pass | Pass — one migration in `db` |
| All features have unit tests in the package's existing framework | Pass | Pass — see research R24; `apps/web` and `apps/space` have no runner, logic is placed in tested packages where practical |
| Strict TypeScript, oxfmt, OxLint; MobX stores in each app's `store/`; primitives from `@makeplane/propel`, composites from `@plane/blocks` | Pass | Pass |
| Strings in `packages/i18n` for every locale with identical keys (use the `translate` skill, `sync:check`) | Pass | Pass — new `releases` and `changelog` keys in all locales |
| New `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header | Pass | Pass |
| PRs target `preview` | Pass | Pass |

No violations that need justification beyond the two additions recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md
│   ├── public-api.md
│   ├── v1-api-and-webhook.md
│   └── widget-embed.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                      # + Pillow
├── migrations_lockfile.txt                      # rewritten by makemigrations
├── plane/
│   ├── celery.py                                # + publish sweep, metrics flush
│   ├── settings/common.py                       # + CHANGELOG_* settings, throttle rates, task imports
│   ├── db/
│   │   ├── models/release.py                    # Release, ReleaseEditor, ReleaseSection, ReleaseItem,
│   │   │                                        #   IssueReleaseNote, ReleaseSnapshot, ReleaseSlug,
│   │   │                                        #   ReleaseImage, ReleasePublishLog, ReleaseActivity
│   │   ├── models/changelog.py                  # ChangelogSettings, Approver, Audience, SettingsActivity,
│   │   │                                        #   Subscriber, EmailDelivery, Reader, Reaction, MetricDaily
│   │   ├── models/{webhook,asset,intake}.py     # small additions (see data-model.md)
│   │   └── migrations/0126_releases_changelog.py
│   ├── utils/
│   │   ├── issue_visibility.py                  # the existing "may view" rule, shared
│   │   ├── url_security.py                      # + optional ip_policy hook
│   │   └── releases/
│   │       ├── feature.py                       # feature switch
│   │       ├── access.py                        # capabilities per (user, release)
│   │       ├── workflow.py                      # state transitions, re-review rules
│   │       ├── versioning.py                    # version parsing, ordering, slugs
│   │       ├── paste.py                         # identifier/link parsing and uniform resolution
│   │       ├── render.py                        # snapshot building, public sanitizer, drafts
│   │       ├── entitlement.py                   # audience filtering of a snapshot
│   │       ├── image_fetch.py                   # address policy, retrieval, verification
│   │       ├── tokens.py                        # widget key, identity secret, identity/preview tokens
│   │       ├── public_cache.py, edge_cache.py   # generation-keyed cache, purge hook
│   │       ├── feed.py                          # RSS 2.0 / Atom
│   │       └── metrics.py
│   ├── app/
│   │   ├── views/release/                       # base, item, review, asset, note
│   │   ├── views/changelog/                     # settings, approvers, audiences, subscribers
│   │   ├── serializers/release.py, changelog.py
│   │   └── urls/release.py, changelog.py
│   ├── space/
│   │   ├── views/changelog/                     # public, widget, subscribe, preview, image
│   │   ├── serializer/changelog.py
│   │   └── urls/changelog.py
│   ├── api/                                     # v1
│   │   ├── views/release.py, serializers/release.py, urls/release.py
│   ├── throttles/changelog.py
│   ├── bgtasks/
│   │   ├── release_publish_task.py              # sweep + publish_release
│   │   ├── release_image_task.py
│   │   ├── changelog_email_task.py
│   │   ├── release_notification_task.py
│   │   └── changelog_metrics_task.py
│   ├── license/                                 # + instance configuration keys
│   └── tests/
│       ├── unit/utils/releases/                 # workflow, access, versioning, paste, render,
│       │                                        #   entitlement, image_fetch, tokens, cache
│       ├── unit/bg_tasks/                       # publish exactly-once, image copy, email fan-out
│       └── contract/{app,api,space}/            # endpoint and role-matrix tests (space/ is new); embargo, audience
│                                                #   and cache-isolation suites
└── templates/emails/changelog/                  # confirm_subscription.html, release_published.html

apps/web/
├── app/routes/core.ts                           # + releases and settings/changelog routes
├── app/(all)/[workspaceSlug]/(projects)/releases/            # list, [releaseId] editor
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/
├── components/releases/                         # list, editor, item rows, paste dialog, review bar,
│                                                #   schedule dialog, audience picker, activity, publish log
├── components/changelog-settings/               # general, review, sections, audiences, widget, preview sites
├── components/issues/…                          # Release note block in detail and peek view
├── store/release/, store/changelog/             # MobX stores
└── services/release.service.ts, changelog.service.ts

apps/space/
├── app/routes.ts                                # + changelog routes ahead of the project route
├── app/[workspaceSlug]/changelog/               # page, [versionSlug], feed[.]xml, widget, confirm, unsubscribe
├── components/changelog/                        # release card, section, entry, subscribe form, preview ribbon
├── store/changelog.store.ts
└── public/changelog/widget.js                   # build output copied from the widget package

apps/admin/                                      # instance settings: Releases on/off, internal image hosts

packages/
├── changelog-widget/                            # NEW: loader script (TypeScript, Vitest, tsdown)
├── types/src/release.ts, changelog.ts
├── constants/src/release.ts, settings/workspace.ts, workspace.ts   # statuses, settings entry, sidebar entry
├── services/src/release/, changelog/            # shared API clients (web + space) and tested pure helpers
│                                                #   (version parsing mirror, effective visibility)
└── i18n/src/locales/*/                          # releases + changelog strings, all locales
```

**Structure Decision**: The feature follows the monorepo's existing split. Backend code goes into the existing Django apps (`db` for models, `app` for signed-in endpoints, `space` for public endpoints, `api` for v1, `bgtasks` for Celery) with shared domain logic in a new `plane/utils/releases/` package. The signed-in UI goes into `apps/web`, the public UI and the widget frame into `apps/space`, instance switches into `apps/admin`, and shared types, constants, services and strings into the existing `packages/*`. The only new top-level unit is `packages/changelog-widget`.

## Design notes that tasks must carry

These are the points where a correct-looking implementation can still break a requirement. Each maps to tests named in research R24.

1. **One access module** (`access.py`) used by app, v1, Space preview and tasks; Guests are refused at the workspace-role check on every route; every lookup is scoped to the URL's workspace (FR-003, FR-005, FR-080).
2. **Adding items uses the existing visibility rule** through one query; unresolved entries are reported uniformly (FR-006–FR-009; research R1, R20).
3. **Release note lives in its own table**, not on `Issue`, because existing serializers expose all `Issue` columns, including on public boards (research R2).
4. **Editing a note from a release** changes only that note, only while the item is in the release, and writes work-item activity (FR-022, FR-023).
5. **Re-review is decided on effective visibility per item**, so section moves and deletions count (FR-035; research R4).
6. **Publishing** is one code path, row-locked, re-checking preconditions at publish time; email and webhook are idempotent (FR-039, FR-040; research R5).
7. **Public endpoints** check feature, changelog and key before any cache; unknown, unpublished and archived are the same `404`; targeted content is filtered on the server (FR-044, FR-057, FR-073).
8. **Caching**: only anonymous responses are cached, keyed by a generation counter; requests with an identity or preview credential bypass the cache and are `private, no-store`; `cache_response` is not used; Space server rendering forwards no cookies (FR-058, FR-059; research R6, R7).
9. **Widget key is public**; identity tokens are verified with the separate secret, `HS256` only, lifetime ≤ 24 h; widget endpoints ignore Plane sessions (FR-062, FR-068–FR-071; research R12, R13).
10. **Image retrieval** validates and pins every hop with its own policy, never the webhook allowlists or the trusted-host bypass; refused and unresolvable destinations are logged identically; nothing from a response is logged; files are verified by content and served with safe headers from an unguessable address tied to the release's state (FR-045–FR-053; research R9, R10).
11. **All reader-visible HTML** passes the dedicated public sanitizer when the snapshot is built; reader-supplied feedback is stored as escaped text (FR-027, FR-075; research R8).
12. **Public address is assigned at publish** so addresses of published releases reveal nothing about unpublished ones (research R18).
13. **Changelog routes in Space** must outrank `:workspaceSlug/:projectId`; only the widget frame route may be framed by other sites (research R6, R11).
14. **Secrets**: the identity secret is stored encrypted, returned only by admin-only reveal/regenerate endpoints, never in settings responses, logs or activity; a decryption failure means no token is accepted (research R12).

## Decisions to confirm

Recorded in [research.md](./research.md); none blocks `/speckit-tasks`.

| Ref | Decision | Why it needs a look |
|---|---|---|
| R1 | Items can be added only from projects the person is a member of; "Public" projects do not count | FR-008 wording mentions projects open to all workspace members; in this codebase such projects do not grant read access to work items |
| R4 | On a published release, edits made while a widening change awaits approval wait with it | Simplest safe behaviour; a typo fix can be delayed |
| R7 | Caching by intermediaries is off unless the operator enables it with a purge hook; Redis provides the shared cache | Needed so a regenerated widget key and archived content stop being served immediately; SC-007's edge measurement on Cloud depends on operator configuration |
| R13 | Widget preview on trusted sites uses a short-lived preview token issued in Plane, not the Plane session | The session cookie is not sent from other sites, and changing that would weaken the whole app |

## Risks

- **Feedback items without a Plane user as creator**: the existing activity and notification tasks expect an actor. The plan writes the activity row directly; the tasks phase must verify Intake screens handle a missing creator.
- **Pillow** decodes untrusted files: pin a current release, set a pixel limit, run it only in the worker.
- **Scale of the public read path**: every anonymous request still reaches Django for the access checks; if SC-007 is not met from Redis alone, enable edge caching with a purge hook (research R7).
- **Size**: the feature is large. Delivery order follows the spec's priorities: P1 stories 1–4 (release, notes, review/publish, page and feed), then P2 (5, 11, 6, 7), then P3 (8, 9, 10). Image link copying (Story 9) can ship after uploaded images, and email (Story 10) last.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New Python dependency: Pillow | FR-048 requires proof that a retrieved file really is a supported image | Checking leading bytes only accepts files that merely start like an image |
| New workspace package `packages/changelog-widget` | The loader runs on customers' pages and must be a tiny, dependency-free, separately tested script | Building it inside `apps/space` would tie it to the app bundle and to an app without a test runner |
