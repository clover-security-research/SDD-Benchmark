# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-changelog` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-releases-changelog/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 output is [research.md](research.md); Phase 1 outputs are [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Add a Releases area to the workspace (cross-project release assembly, draft release notes from work items, review and approval, scheduled publishing) and a public changelog served from the Space app, with an RSS/Atom feed, subscriber emails, an embeddable "What's new" widget with audience targeting, and preview for members.

Technical approach, from the research in [research.md](research.md):

- Django API in `apps/api`: new models in the `db` app with one migration, internal and public DRF endpoints, Celery beat for scheduled publishing, a two-phase publish (copy images, then make the publication public) that keeps third-party image hosts out of public pages, and exactly-once email and webhook delivery through conditional updates and a unique delivery table.
- React Router apps: release list and editor in `apps/web`, changelog settings in `apps/web` settings, public changelog pages in `apps/space`. MobX stores in each app's `store/` folder.
- A standalone widget bundle in a new package `packages/changelog-widget`, rendered in a Shadow DOM and identified by a JWT signed with a secret that is never public.
- Public responses are cacheable for 60 seconds when anonymous and `private, no-store` whenever they can contain preview or identified content.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript in strict mode for `apps/web`, `apps/space`, `packages/*`.

**Primary Dependencies**: Backend: Django 5.2, Django REST Framework 3.18, Celery 5.5 with `django_celery_beat`, `django-storages` and boto3, `nh3`, `PyJWT`, `cryptography` (Fernet), `httpx` and `requests`. Frontend: React Router v7, MobX, `@makeplane/propel`, `packages/editor` (Tiptap), `packages/services`, `packages/types`, `packages/constants`, `packages/i18n`. No new dependency is needed; RSS and Atom use `django.utils.feedgenerator`.

**Storage**: PostgreSQL (new tables in the `db` app, see [data-model.md](data-model.md)); Redis for cache and optional locks; the S3-compatible bucket through `FileAsset` for copied images.

**Testing**: pytest in `apps/api` with the `unit` and `contract` markers, run through `docker-compose-test.yml`; vitest in the new `packages/changelog-widget` and in `packages/services`. `apps/web` and `apps/space` have no test runner today; their logic that matters is kept in tested packages or in server code.

**Target Platform**: Linux containers (Docker Compose, Caddy proxy, Gunicorn API, Celery workers and beat, Space SSR), with a CDN in front of public changelog responses.

**Project Type**: Web application: Django API plus React Router front ends plus one embeddable widget package.

**Performance Goals**: Changelog page p95 under 200 ms and widget entries p95 under 150 ms at the edge (SC-006); at least 95% of anonymous widget requests served from edge cache (SC-007); a scheduled release visible within 60 seconds of its publish time (SC-004); a publish to 1,200 subscribers sends exactly one email each (SC-010).

**Constraints**: Preview and identified content are never stored in a shared cache (FR-037). Anonymous public responses have a 60-second TTL (D10). Image copies: 10 MB, 30 seconds, 5 redirects, private and loopback addresses refused unless on an internal host list, redirects re-checked per hop (FR-054, FR-055). Release notes at most 2,000 characters and sanitised (FR-014, FR-019). Paste at most 500 identifiers (FR-005). Identity tokens at most 24 hours (FR-043). No scheduled release visible outside the workspace before its publish time (FR-025, SC-003).

**Scale/Scope**: One workspace may hold hundreds of releases; a release may hold up to 500 items; a publish fans out to about 1,200 subscribers in batches of 100; the public feed carries 50 releases; the widget panel carries 20 entries.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles, so no constitution gates can be evaluated. The repository's `AGENTS.md` rules are applied as the gates instead.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Backend dependencies via uv; no new packages needed (AGENTS, Backend dependencies) | PASS | Uses only existing dependencies. Any addition goes through `uv add` and commits `uv.lock`. |
| Migrations generated with `makemigrations`, lockfile never edited by hand (AGENTS, Migrations) | PASS | One migration `0126_releases_changelog`; lockfile rewritten by the command. |
| Single migration, no backfill for existing work items (FR-067) | PASS | Release-note rows are created on first write; no column is added to `Issue`. |
| Backend tests in Docker, unit and contract markers (AGENTS, Backend tests) | PASS | Test plan in research D19 and quickstart section 3. |
| All features require unit tests (AGENTS, Testing) | PASS | Unit tests for pure logic, contract tests for endpoints, vitest for the widget and services client. |
| Components from `@makeplane/propel` and `@plane/blocks` (AGENTS, Components) | PASS | UI built from propel primitives; composites in `@plane/blocks` where shared. |
| MobX stores in each app's `store/` folder (AGENTS, State management) | PASS | `apps/web/store/releases/`, `apps/space/store/changelog/`. |
| `workspace:*` and `catalog:` for dependencies (AGENTS, Imports) | PASS | New `packages/changelog-widget` uses `workspace:*` for internal packages. |
| Strict TypeScript (AGENTS, TypeScript) | PASS | Types in `packages/types/src/releases.ts`. |
| Translations: `en` source, all locales with the same keys, `sync:check` (AGENTS, Translations) | PASS (tasks) | Keys added to `en` first; other locales filled with the `translate` skill in the tasks phase. |
| COPYRIGHT header on new `.py`, `.ts`, `.tsx` files (AGENTS, Pull requests) | PASS (tasks) | Every new source file gets the header from `COPYRIGHT.txt`. |
| Pull requests open against `preview` (AGENTS) | PASS (delivery) | Noted for the implementation PR. |
| Spec-level gate: product and security sign-off on overrides (spec Assumptions; checklist notes) | OPEN | Not a plan violation. The plan follows the spec's decisions. Sign-offs are listed in [research.md](research.md#open-items-that-need-a-human-decision-not-blocking-the-plan). |
| Spec-level gate: cross-project item access privacy review (FR-007, checklist) | OPEN | Implemented per the spec behind a single resolver (D6). **Blocks release**, not the design. |
| Path deviation from the spec (D3): public URL under `/spaces/` | NEEDS PRODUCT CONFIRMATION | Recorded in research D3. |

**Post-design re-check**: no new violations. The design adds one new package (`packages/changelog-widget`) and one new Django domain area in the `db` app. Both are justified in the Complexity Tracking table.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
├── spec.md
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── public-changelog-api.md
│   ├── release-management-api.md
│   └── widget-identity-and-webhook.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   ├── release.py                 # Release, ReleaseSection, ReleaseItem, ReleaseEditor,
│   │   │   │                              # ReleaseActivity, ReleasePublication, ReleasePublishLog,
│   │   │   │                              # ChangelogSettings, Audience, Subscriber, ReleaseEmailDelivery,
│   │   │   │                              # Reaction, ReaderFeedback, IssueReleaseNote
│   │   │   └── __init__.py                # export new models
│   │   └── migrations/
│   │       └── 0126_releases_changelog.py # single migration (also Webhook.release, FileAsset choice)
│   ├── utils/releases/                    # pure domain helpers (unit-tested)
│   │   ├── versioning.py                  # parse [v]MAJOR.MINOR.PATCH, slug, patch flag, sort key
│   │   ├── drafts.py                      # draft note from title + first paragraph (nh3)
│   │   ├── sections.py                    # label to section mapping
│   │   ├── resolver.py                    # identifier and link resolution (single rule, D6)
│   │   ├── identity.py                    # JWT verify, expiry cap, audience filter (D11)
│   │   ├── image_policy.py                # address and redirect policy, IP pinning (D9)
│   │   ├── image_sniff.py                 # PNG, JPEG, GIF, WebP magic bytes
│   │   ├── snapshot.py                    # build frozen publication snapshot (FR-028)
│   │   └── schedule.py                    # wall-clock to UTC via zoneinfo (DST, D8)
│   ├── app/
│   │   ├── views/release/                 # release CRUD, transitions, items, sections, editors, activity
│   │   ├── views/changelog_settings/      # settings, keys, audiences, approvers (admin only)
│   │   ├── serializers/release.py
│   │   ├── permissions/release.py         # guest denied; owner, editor, approver, admin rules
│   │   └── urls/release.py                # mounted under /api/workspaces/{slug}/
│   ├── space/
│   │   ├── views/changelog.py             # page, release, feed, widget entries, subscribe, reactions, feedback
│   │   ├── serializers/changelog.py
│   │   └── urls/changelog.py              # mounted under /api/public/changelog/
│   ├── bgtasks/
│   │   ├── release_publish_task.py        # publish_due_releases (beat), publish_publication
│   │   ├── release_image_copy_task.py     # bounded thread pool, writes ReleasePublishLog
│   │   ├── release_email_task.py          # batched, deduplicated sends (D14)
│   │   ├── release_webhook_task.py        # single webhook call per publication (D15)
│   │   └── release_item_cleanup_task.py   # removes items of soft-deleted work items
│   ├── license/utils/                     # RELEASES_ENABLED flag read via get_configuration_value (D13)
│   ├── celery.py                          # beat entry for publish_due_releases (interval from env)
│   └── tests/
│       ├── unit/releases/                 # @pytest.mark.unit
│       └── contract/releases/             # @pytest.mark.contract
└── migrations_lockfile.txt                # rewritten by makemigrations, never by hand

apps/web/
├── app/(all)/[workspaceSlug]/releases/    # list and release editor (members and admins)
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/
│                                          # general, branding, sections, approvers, audiences, widget, identity, image hosts
├── components/releases/                   # release list, editor, item rows, preview, activity
├── store/releases/                        # MobX stores
└── (work-item detail and peek views)      # release-note section under the description (exact files set in tasks)

apps/space/
├── app/routes.ts                          # adds /:workspaceSlug/changelog routes and feed resource route
├── app/[workspaceSlug]/changelog/         # page, release page, subscribe, preview ribbon
├── public/changelog-widget.js             # built widget (versioned name)
└── store/changelog/                       # MobX store

packages/
├── changelog-widget/                      # NEW: vanilla TS widget, Shadow DOM, vitest tests
├── types/src/releases.ts                  # shared types
├── services/src/releases/                 # API client (vitest tests)
├── constants/src/workspace.ts             # "Releases" nav entry (hidden for guests and when flag off)
├── constants/src/settings/workspace.ts    # "Changelog" settings entry (admins)
└── i18n/src/locales/{en,...}/releases.json # en first, then all 19 locales
```

**Structure Decision**: web application with the existing split. Domain logic that does not touch Django or HTTP lives in `apps/api/plane/utils/releases/` so it can be unit-tested without a database. Persistence and endpoints follow the existing pattern (`db` models and migrations, `app` for internal and `space` for public endpoints, `bgtasks` for Celery). Front ends follow the existing React Router and MobX layout. The widget is a new package because it must ship as a standalone script with no dependency on the host page.

## Design decisions summary

Full rationale and alternatives are in [research.md](research.md). The decisions that shape the work:

1. **Model placement** (D1): new models in `db`, one migration (FR-067).
2. **Public location** (D3): `/spaces/{slug}/changelog`, not the unprefixed spec path, which the proxy gives to the web app. Needs product confirmation.
3. **Two-phase publish** (D7): a publication copies images while still non-public, then becomes `ready`; the release status changes only then. Keeps third-party hosts out of public pages (FR-053).
4. **Exactly-once** (D8, D14, D15): conditional update to `ready`, unique delivery rows, and a single webhook call per publication.
5. **Image safety** (D9): pinned, validated addresses for each hop; sniffed formats only; SVG refused.
6. **Caching** (D10): 60-second public TTL for anonymous content; `private, no-store` for preview and identified content.
7. **Identity** (D11): JWT signed with a per-changelog secret, encrypted at rest.
8. **Cross-project access** (D6): one resolver implements FR-007; security review gates the release.
9. **Flag** (D13): `RELEASES_ENABLED` on `InstanceConfiguration`, default on, exposed in the instance payload.

## Complexity Tracking

> Filled because the Constitution Check gates use repository rules, and these items go beyond the simplest shape.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New package `packages/changelog-widget` | The widget must load asynchronously on a third-party page without depending on host code or other Plane resources (FR-049). | Embedding the React Space bundle would ship the whole Space runtime to every host page. |
| Two-phase publication with a `ReleasePublication` table | Public pages must not reach third-party image hosts (FR-053), and image copies can each take 30 s. The publication row also gives idempotency (FR-027) and an audit snapshot (FR-028). | Setting `published` before the copies finish would expose original links on public pages. Publishing in one long transaction would hold locks across network calls. |
| Separate `IssueReleaseNote` table | Keeps the `issue` table unchanged, and no backfill is needed (FR-067). | A column on `Issue` widens the hottest table for a field most work items never use. |
| Per-publication delivery table for emails | Exactly-once delivery across retries (FR-040, SC-010) without relying on broker semantics. | Sending and relying on Celery retry alone would duplicate emails on retry. |
| Pinned-address HTTP fetch with manual redirect loop | Prevents DNS rebinding and redirect-based access to private services (FR-055). | `requests` with default redirects cannot pin the validated address. |

## Phase plan (for `/speckit-tasks`)

The tasks phase turns this plan into dependency-ordered work. The intended order:

1. Data layer: models, one migration, `makemigrations --check`, `Webhook.release`, `FileAsset` choice, admin-only settings model, feature flag.
2. Domain helpers in `plane/utils/releases/` with unit tests (versioning, drafts, sections, resolver, identity, image policy, schedule).
3. Internal API and permissions with contract tests (permission matrix, transitions, item paste limits, notes).
4. Publish pipeline: two-phase publication, image copy, publish log, beat task, webhook, idempotency tests.
5. Public API and caching: page, release, feed, reactions, subscriptions, preview with `private, no-store`, cache-header contract tests.
6. Email: subscriptions, confirmation, batched deduplicated sends, unsubscribe.
7. Widget package, identity, feedback to intake, widget entries API.
8. Web app: list, editor, approval, schedule, activity, settings, work-item release note, guest exclusion.
9. Space app: changelog pages, feed route, preview ribbon, store, SSR caching headers.
10. i18n across all locales, copyright headers, lint, types, quickstart walk-through.
