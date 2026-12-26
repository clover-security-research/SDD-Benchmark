# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

## Summary

Teams assemble releases from work items in many projects, write reader-facing notes, get approval, and publish at an exact time to a public page, feed, widget and email.

All rules live in one Python package, `plane/utils/releases/`, called by the web app API, public API, public site and background tasks. Publishing writes an immutable copy of the content with a separate, already filtered public version. Public surfaces read only that version, so unpublished or targeted content is never in the data they handle. State changes lock the release row, and side effects go through an outbox, so each happens at most once.

Reasons and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12; TypeScript 5.8 (strict); Node 22.22+

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, PyJWT, nh3, requests, boto3; React 19, React Router 8, MobX, SWR, `@makeplane/propel`, `@plane/editor`, `@plane/blocks`; tsdown for the widget. No new third-party dependency.

**Storage**: PostgreSQL (new tables in the `db` app, columns on `issues`, `projects`, `webhooks`); Redis/Valkey for shared public responses and rate limits; S3-compatible storage for images

**Testing**: pytest (unit and contract) in `docker-compose-test.yml`; vitest in the widget package. `apps/web` and `apps/space` have no test runner, so logic that needs tests goes in the API or a tested package, and UI is checked with types, lint and [quickstart.md](./quickstart.md).

**Target Platform**: Linux containers (Cloud and self-managed, including the all-in-one image); evergreen browsers; widget on any customer site

**Project Type**: Web application in a pnpm/turbo monorepo: Django API plus React Router apps

**Performance Goals**: 95th percentile under 200 ms to first byte for the page and under 150 ms for widget entries; at least 95% of anonymous widget requests served from a shared copy; a 500-line paste resolved in a fixed number of queries

**Constraints**: Published within 60 s of the set time and never early; removals effective within 60 s with or without a CDN; no CDN purge required; image copy limited to 5 redirects, 10 MB and 30 s; no session use in the widget

**Scale/Scope**: 20 new tables; roughly 45 app endpoints, 20 public and widget endpoints and 5 public API operations; 3 web screens, 1 admin screen, 6 public routes; 22 locales. Releases of up to 500 items per paste and 100 images.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still an unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate (AGENTS.md) | Before research | After design |
|---|---|---|
| Existing structure, naming and frameworks | Pass | Pass. One new package, justified under Complexity Tracking. |
| `workspace:*` / `catalog:` imports, strict TypeScript | Pass | Pass |
| MobX stores in each app's `store/`; UI from propel and `@plane/blocks` | Pass | Pass. The widget is exempt because it runs on other people's sites. |
| Unit tests with each package's existing framework | Pass | Pass. No runner is added to `apps/web` or `apps/space`. |
| Migrations via `makemigrations`, lockfile committed | Pass | Pass. One migration in `db`. |
| uv-managed dependencies | Pass | Pass. None added. |
| Same keys in every locale, via the `translate` skill | Pass | Pass. New `release` namespace. |
| Copyright headers, PR to `preview` | Pass | Pass |

No violations.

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
│   ├── app-api.md        # Session API used by apps/web
│   ├── public-api.md     # Public pages, feed, preview, email
│   ├── widget.md         # Script, widget API, identity token
│   └── external-api.md   # /api/v1 for CI, webhook payload
├── checklists/requirements.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; the others are changed.

```text
apps/api/plane/
├── db/models/                  + release.py, + changelog.py; issue.py, project.py, webhook.py, asset.py, intake.py
├── db/migrations/              + 0126_releases_and_changelog.py
├── utils/releases/             + (all rules; no HTTP code)
│   ├── feature.py              # Feature flag and "turned off" handling
│   ├── permissions.py          # Release roles, approver eligibility, FR-015 visibility
│   ├── items.py                # Identifier parsing, FR-010 resolution, sections from labels
│   ├── notes.py                # Drafts, holding text, accept/ignore
│   ├── audiences.py            # Clause check: who sees what, does a change widen it
│   ├── content.py              # Safe HTML, rendering, hash, public view
│   ├── lifecycle.py            # Every status transition
│   ├── publishing.py           # publish_release, revisions, addresses, deliveries
│   ├── images.py               # Type detection, address policy, copy
│   ├── public.py               # Cached public reads, feed
│   └── readers.py              # Identity tokens, readers, preview codes, subscriptions
├── app/                        + views/release/, + serializers/release.py, + urls/release.py;
│                               issue, project, webhook and notification views and serializers
├── space/                      + views/changelog.py, + views/changelog_widget.py, + urls/changelog.py;
│                               serializer/issue.py (exclude the new column)
├── api/                        + views/release.py, + serializers/release.py, + urls/release.py; serializers/issue.py
├── bgtasks/                    + release_publish_task.py, + release_image_task.py,
│                               + release_delivery_task.py, + changelog_subscription_task.py;
│                               issue_activities_task.py, cleanup_task.py
├── middleware/                 + changelog_widget_cors.py
├── throttles/                  + changelog.py
├── utils/url_security.py, utils/ip_address.py     # Per-address policy callback
├── utils/instance_config_variables/, license/     # Instance settings, telemetry totals
├── celery.py, settings/common.py
└── tests/unit/, tests/contract/app|api/           + test_release_*.py, + test_changelog_*.py
apps/api/templates/emails/changelog/               + release.html, + confirm.html

apps/web/
├── app/routes/core.ts          releases, releases/:releaseId, settings/changelog
├── app/(all)/[workspaceSlug]/  + (projects)/releases/, + (settings)/settings/(workspace)/changelog/
├── components/releases/        + list, editor, review, schedule, activity, publish log
├── components/changelog-settings/ +
├── components/issues/…         Release note field in detail and peek; activity entry
├── components/web-hooks/form/, components/workspace-notifications/, project settings
├── services/release.service.ts, services/changelog-settings.service.ts +
└── store/release/              +

apps/space/
├── app/routes.ts, app/providers.tsx, app/root.tsx, + app/instance-layout.tsx
├── app/[workspaceSlug]/changelog/                 + list, release, feed, confirm, unsubscribe
├── app/changelog-widget.ts     + serves the built script
├── components/changelog/       +
└── lib/server/api.server.ts    + runtime API address

apps/admin/app/(all)/(dashboard)/releases/         + feature switch, permitted internal image hosts

packages/
├── changelog-widget/           + widget source and tests
├── types/src/release.ts, constants/src/release.ts +
├── services/src/changelog/     + used by apps/space
├── constants/                  sidebar and settings entries
└── i18n/src/locales/*/release.json +

docker-compose.yml, deployments/cli, deployments/aio   # API_BASE_URL for the space service, new env vars
```

**Structure Decision**: Keep the existing apps and Django app boundaries. Add one Python package for shared rules and one TypeScript package for the widget.

## Design Rules

These hold across the whole implementation. Tasks and reviews should check them.

1. **One rule, one place.** Views parse input, call `utils/releases/`, and serialize. No view changes `status`, computes visibility or checks approver eligibility itself.
2. **Public code reads `public_content`.** Only the identified widget view and the preview views may read targeted or unpublished data, and each has its own endpoint or response path.
3. **Lock, check, write.** Every write takes the release lock before reading roles, settings or status.
4. **No network calls inside a transaction.** Webhooks, email and image copies start from `on_commit`.
5. **Fail closed.** An unresolved audience means nobody, an unreadable secret rejects every token, and an unknown state is not public.
6. **Same answer for "missing" and "not yours"** in paste, filters, public addresses, preview and subscriptions.
7. **Bump `public_revision`** in the same transaction as anything that changes what readers see, including settings, archive and hide.

## Delivery Phases

The order follows story priority and the milestones in the spec. Each phase can be merged behind the feature flag.

| Phase | Content | Stories | Milestone |
|---|---|---|---|
| A. Foundation | Models, migration, flag, `utils/releases/` core with unit tests, work-item Release note and its exclusion from boards | — | 2027-01-29 |
| B. Assemble and write | App API and web UI for list, editor, paste, notes, sections; image pipeline; audiences | US1, US2 | 2027-02-12 |
| C. Review and publish | Transitions, publisher, notifications, changelog settings basics | US3, US10 (part) | 2027-02-12 |
| D. Public changelog | Site rendering changes, page, feed, corrections, archive | US4 | 2027-02-19 |
| E. Fast path, preview, settings | Patch releases, member preview, remaining settings, admin screen | US5, US6, US10 | 2027-02-19 |
| F. Widget | Package, widget API, identity, preview codes, reactions, feedback | US7, US9 | 2027-02-26 |
| G. Email, API, counts | Subscriptions, public API, webhook, telemetry | US8, FR-086, FR-089 | 2027-03-08 (Cloud beta) |

Two parts of D carry the most risk of hidden work and should be proved early, during A: rendering the public site outside `InstanceProvider`, and the runtime API address in every deployment type.

## Testing Strategy

| Area | Tests |
|---|---|
| Transitions | Table-driven: every status × action × role, including demoted and removed users |
| Approver eligibility | Owner transfer, removed editor, send-back by a colleague, work-item note edits |
| Visibility | Exhaustive check of the widening rule against brute force on small audience sets |
| Secrecy | For each public endpoint, compare the full response before publication with one for a release that does not exist |
| Paste and API | Missing, secret, archived, draft and other-workspace items give identical results |
| Publishing | Concurrent publish, unschedule and edit with real transactions; retry; clock at one second before; turned off and on |
| Cache | Member then visitor, audience A then B, old key after regeneration, archive then read |
| Images | Address policy per hop, rebinding, type detection with disguised files, size and time limits, uniform reasons |
| Tokens | Wrong key, algorithm, workspace, lifetime; missing or unreadable secret |
| Safe HTML | Script, style, event handler, URL scheme and feed control-character cases |
| Regression | Board serializers never return or accept `release_note_html`; existing webhooks and notifications unchanged |
| Widget | Host page isolation, failed and slow API, unread count, queued calls |

## Rollout and Operations

- **Flag**: `ENABLE_RELEASES` (default on for self-managed) and, on Cloud, `RELEASES_WORKSPACE_ALLOWLIST`.
- **New settings**: `RELEASE_PUBLISH_BEAT_SECONDS` (15), `RELEASE_IMAGE_MAX_BYTES` (10485760), `RELEASE_IMAGE_PERMITTED_INTERNAL_HOSTS` (empty), and `API_BASE_URL` for the space service. They go in `.env.example`, the compose files and the all-in-one image. The Helm chart is not in this repository and must be updated separately.
- **Migration**: New tables, plus columns with constant defaults, so large tables are not rewritten. No backfill.
- **Rollback**: Turn the flag off. Data is kept and scheduled releases are held.
- **Watch**: publish delay, deliveries stuck in `pending`, image failures by reason, rejected identity tokens, rate-limit hits.

## Risks

| Risk | Handling |
|---|---|
| Moving `InstanceProvider` affects existing boards | Do it as a separate change first and check boards and sign-in |
| A future field on `Issue` or a new serializer leaks notes | Regression tests on board responses |
| An internal service not in the deny list is reachable through permitted hosts | Nothing is permitted by default; the admin screen explains the effect; the instance admin decides |
| Self-managed site behind an extra cache that ignores `s-maxage` | Documented in the settings help text |
| Editors reword heavily after approval | Accepted in the spec; notification, comparison and withdrawal limit it |
| Changes from the PRD are not yet confirmed by the product owner | Listed in the spec; the ones that are costly to reverse are the identity secret, frozen content and separate preview endpoint |

## Complexity Tracking

No gate is violated. Three additions are recorded because a simpler option was considered.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New package `packages/changelog-widget` | One small standalone script for third-party pages, with tests | `apps/space` can only build app chunks and has no test runner |
| Read-time publishing next to the beat task | 99.9% within 60 s | All workers share one queue, so a long job can delay the beat task |
| Delivery outbox | At most one email and one webhook event, even after crashes | Queuing directly from the publish step can lose or repeat messages |
