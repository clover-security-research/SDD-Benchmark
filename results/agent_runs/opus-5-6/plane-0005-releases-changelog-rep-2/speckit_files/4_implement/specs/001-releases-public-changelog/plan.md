# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

## Summary

Add a workspace-level **release** that collects work items across projects, carries reader-facing notes, goes through independent review and is published now or on a schedule. Publishing writes a fixed snapshot, which is the only source for a hosted changelog page, RSS feed, embeddable widget, subscriber email and webhook.

Approach:

- **One rule package** (`plane/utils/releases/`) serves the web app API, the automation API and the background tasks, so permissions and transitions cannot differ between them.
- **One visibility function** over snapshot tables serves every public surface. Targeting fails closed.
- **Anonymous and per-reader content use different endpoints**, so shared caches never hold preview, targeted or personal content.
- **Publishing is one locked database transaction** started by a 10-second tick on its own queue. Images are copied earlier; email and webhooks are sent afterwards from a delivery table.

Decisions and alternatives are in [research.md](./research.md), tables and the state machine in [data-model.md](./data-model.md), interfaces in [contracts/](./contracts/).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`), TypeScript in strict mode with React (`apps/web`, `apps/space`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Existing: Django 5.2, DRF 3.18, Celery 5.5 with `django_celery_beat`, PyJWT, nh3, requests, boto3, cryptography; React Router (server rendering in Space), MobX, SWR, `@plane/editor`, `@plane/blocks`, `@makeplane/propel`. **New**: `Pillow` (image type and dimension checks), added with `uv add` and pinned

**Storage**: PostgreSQL (one new migration in `db`), Redis (response bodies, counters, throttles), S3 or MinIO (release images), RabbitMQ (new `releases` queue)

**Testing**: pytest unit and contract suites in `apps/api/plane/tests`; Vitest in `packages/services` and the new `packages/changelog-widget`; [quickstart.md](./quickstart.md) for end-to-end checks, because `apps/web` and `apps/space` have no test runner

**Target Platform**: Plane Cloud and self-managed installs (compose, swarm, AIO, Kubernetes); current browsers

**Project Type**: Web application in a monorepo (Django API, three React apps, shared packages)

**Performance Goals**: At the network edge, 95th percentile: page first byte 200 ms, anonymous widget 150 ms, identified widget 300 ms. 500 pasted entries resolved in 10 s. 95% of public widget requests served without recomputing

**Constraints**: Publish no earlier than, and within 60 s after, the scheduled time. Archive and edits visible everywhere within 60 s. No sign of unpublished or targeted content on any public surface. At most one email per subscriber per release

**Scale/Scope**: 84 functional requirements, 8 user stories. 27 new tables, one new package, new pages in web and Space, 22 locales. Design size: 500 items per release, hundreds of releases and tens of thousands of subscribers per workspace

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no principles. The gates below come from the repository's binding rules in `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Existing languages, frameworks and folders | Pass | Pass. No new app; one small package (see Complexity Tracking) |
| Python dependencies through `uv`, lockfile committed | Pass | Pass. Pillow only |
| Migrations generated with `makemigrations`; `migrations_lockfile.txt` committed, never hand-edited | Pass | Pass. `0126_releases` follows `0125_…`; regenerate if another migration lands first |
| Unit tests for all features, using each package's framework | Pass | Pass. Client logic sits in packages that have Vitest |
| Primitives from `@makeplane/propel`, composites from `@plane/blocks` | Pass | Pass |
| MobX stores in each app's `store/` folder | Pass | Pass. `apps/web/store/release/` |
| Every locale has the same keys; `translate` skill and `sync:check` | Pass | Pass. New `release.json` namespace in all 22 locales |
| Copyright header on new `.py`, `.ts`, `.tsx` files | Pass | Pass |
| `pnpm check` and `ruff` pass; PR against `preview` | Pass | Pass |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-public-changelog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md
│   ├── automation-api.md
│   ├── public-api.md
│   ├── widget-embed.md
│   └── events.md
├── checklists/requirements.md
└── tasks.md               # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                     # Pillow
├── bin/docker-entrypoint-worker.sh             # consume celery,releases
├── bin/docker-entrypoint-release-worker.sh     # new: releases queue only
├── templates/emails/changelog/                 # new
└── plane/
    ├── celery.py, settings/common.py           # 10 s tick, daily tasks, queue route, CELERY_IMPORTS
    ├── db/models/release.py, changelog.py      # new
    ├── db/models/webhook.py, intake.py         # opt-in flag, new source
    ├── db/migrations/0126_releases.py          # generated
    ├── utils/releases/                         # new: all rules
    │   ├── features.py        # releases_enabled
    │   ├── access.py          # roles, available_issues, per-viewer redaction
    │   ├── versions.py        # parsing, sorting, patch rule, slugs
    │   ├── items.py           # paste resolution, adding, section map
    │   ├── notes.py           # drafts, copies, suggestions
    │   ├── audiences.py       # visibility, widening check
    │   ├── workflow.py        # state machine, approval, scheduling
    │   ├── publishing.py      # publish_release, snapshot, corrections, archive
    │   ├── projection.py      # visible_content, response bodies, cache
    │   ├── public_html.py     # strict sanitizer
    │   ├── image_fetch.py     # guarded download and checks
    │   └── identity.py        # reader identity, preview sessions, image grants
    ├── utils/ip_address.py, url_security.py    # address_policy hook, refuse URL credentials
    ├── utils/instance_config_variables/core.py # ENABLE_RELEASES, RELEASE_IMAGE_ALLOWED_HOSTS
    ├── utils/constants.py                      # restricted slug
    ├── app/{serializers,urls,views}/release…   # web app endpoints
    ├── api/{serializers,urls,views}/release.py # automation endpoints
    ├── space/{serializer,urls,views}/          # changelog.py, changelog_widget.py
    ├── throttles/changelog.py                  # new
    ├── bgtasks/                                # new: release_publish_task, release_image_task,
    │                                           #   release_delivery_task, release_notification_task,
    │                                           #   changelog_cleanup_task
    ├── bgtasks/webhook_task.py                 # delivery_id, still-published check
    ├── bgtasks/issue_activities_task.py        # release_note tracker, no text
    ├── app/views/notification/base.py          # include release notifications
    ├── license/management/commands/            # per-workspace switch
    └── tests/{unit,contract}/…                 # incl. leak matrix and parity suite

apps/web/
├── app/routes/core.ts                          # releases, release detail, settings/changelog
├── app/(all)/[workspaceSlug]/(projects)/releases/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/
├── components/releases/                        # list, editor, paste dialog, review, schedule, preview
├── components/issues/{issue-detail,peek-overview}/   # Release note field
├── components/web-hooks/form/, components/workspace-notifications/
├── store/release/                              # MobX stores
└── services/release.service.ts, changelog-settings.service.ts

apps/space/
├── app/routes.ts, app/root.tsx                 # routes, light provider shell by handle
├── app/[workspaceSlug]/changelog/              # page, release, feed.xml, subscription pages
├── app/changelog-widget/                       # loader.js resource route, frame
├── components/changelog/
└── lib/server-api.server.ts                    # API_INTERNAL_BASE_URL

apps/admin/                                     # Releases switch and image hosts

packages/
├── changelog-widget/                           # new: loader and message protocol, Vitest
├── services/src/changelog/                     # public changelog client, tests
├── types/src/release/, constants/src/release.ts, constants/src/workspace.ts
└── i18n/src/locales/*/release.json             # registered in constants/namespaces.ts

docker-compose*.yml, deployments/{aio,cli}/community/   # release worker, API_INTERNAL_BASE_URL
```

**Structure Decision**: Keep the monorepo's structure. The three HTTP surfaces stay thin and share `plane/utils/releases/`. The only new workspace package is the widget loader, because it is shipped to customers' pages and needs its own build and tests.

## Design by requirement

| Requirements | Where it is solved |
|---|---|
| FR-001, 004–007, 081 | `access.py`, `features.py`; parity suite over both APIs |
| FR-002, 003, 008, 009, 017 | Release model, `versions.py`, state machine |
| FR-010–016 | `available_issues` and row redaction (research R3); [app contract](./contracts/app-api.md) |
| FR-018–024 | `IssueReleaseNote`, `notes.py`, section map (R2, R4) |
| FR-025, 026 | `public_html.py`, snapshot without internal references (R8, R16) |
| FR-027–036 | `image_fetch.py`, `ReleaseImage`, `PublicationImage` (R14, R15) |
| FR-037–044 | `workflow.py`, contributor table, revision check, widening check (R5, R6) |
| FR-045–049 | `publishing.py`, tick, delivery table (R7, R18) |
| FR-050 | Corrections and `ReleaseChangeRequest` |
| FR-051 | Opt-in flag and dedicated dispatch (R17) |
| FR-052–061 | Space routes, `projection.py`, caching, preview (R9–R11, R20) |
| FR-062–066 | Subscriber model, delivery task (R18) |
| FR-067–077 | Widget package, `identity.py`, throttles, feedback (R12, R13, R19, R22) |
| FR-078–080 | Audience models, `audiences.py` (R6) |
| FR-082 | `ReleaseActivity`, no text for restricted items |
| FR-083, 084 | `features.py`, `ReleaseMetricDaily` (R21, R25) |

## Rules implementers must keep

These are the places where following the nearest existing pattern would break the spec.

1. Do not send `release.published` through `webhook_activity`. It delivers unknown events to every webhook.
2. Do not pass `allowed_hosts` or a bare `allowed_ips` when copying images. They bypass the loopback and metadata checks.
3. Do not use `validate_html_content` output on public surfaces. Use the strict profile.
4. Do not add release fields to `Issue`, `Project` or `FileAsset`. Their serializers and generic endpoints would expose them.
5. Do not read the viewer's session in any public view except `preview/`, and do not forward cookies from Space's server.
6. Do not treat an empty audience list as public. Check `is_targeted`.
7. Do not use the default 1-hour presigned URL or the default anonymous throttle for public changelog endpoints.
8. Do not accept identities when the stored secret is empty or cannot be decrypted.
9. Do not use soft delete for subscriber data.
10. Lock the release row and re-read its status before every transition.

## Delivery order

Each step can be tested on its own. Everything stays behind `ENABLE_RELEASES`.

| Step | Content | Depends on |
|---|---|---|
| 0 | Switch, models and migration, settings, access rules, HTML profile, audience and version functions | – |
| 1 | **US1**: releases, items, notes, activity, web pages, work-item field, automation API | 0 |
| 2 | **US2** and the API part of **US3**: workflow, scheduling, snapshot, tick and queue, notifications | 1 |
| 3 | **US3**: Space shell and server API address, page, release address, feed, caching. *First usable public version* | 2 |
| 4 | **US4**: patch rule | 2 |
| 5 | **US6**: image copying, instance hosts, publish log | 2; page output from 3 |
| 6 | **US5**: widget package, identity, reactions, feedback, targeted images | 3, 5 |
| 7 | **US7**: page and widget preview | 3, 6 |
| 8 | **US8**: subscriptions and email; webhook event | 3 |
| 9 | Corrections with approval, metrics, full leak and load tests, translations, deployment files and docs | all |

- Audience rules are in the data model and projection from step 0, so no public surface ever exists without them. The targeting editor arrives with step 6.
- Until step 5, notes accept text only. Until step 9, corrections that add content or widen an audience are refused when approval is required.

## Risks

| Risk | Mitigation |
|---|---|
| A new public route or field leaks hidden content | One projection function, one 404, leak matrix that fails on uncovered routes |
| Beat or its worker is down at launch time | Catch-up on recovery, delay metric, dedicated worker. One beat process remains a single point of failure, as for all existing schedules; operators should alert on the delay metric |
| Operators add a CDN rule that ignores cache headers | Personal content uses `POST` and `no-store`; documentation |
| Customers sign identities in the browser | Separate secret, warning beside each example, widget key rejected as a signing key |
| `SECRET_KEY` changes on a self-managed install | The identity secret can no longer be decrypted, readers become anonymous, and settings ask for a new secret |
| Forged client addresses weaken per-source limits | Per-reader and per-workspace limits; document `NUM_PROXIES` |
| Extra container on small installs | The default worker also consumes the queue, so the second worker is optional |

## Complexity Tracking

No constitution violations. Additions beyond existing patterns, for reviewers:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Package `packages/changelog-widget` | Runs on customers' pages: must be tiny, dependency-free and tested | Code inside `apps/space` has no test runner and would ship app bundles |
| `releases` queue and optional worker | 60-second publish limit | The shared queue can be blocked by exports or bulk email |
| `Pillow` dependency | Real type and size checks for four image formats | Hand-written parsers for untrusted files are error-prone |
| Relational snapshot (4 tables) | Stable entry ids and audience filtering in SQL | One JSON document needs scanning per reader and has no key for reactions |
| Separate anonymous and reader endpoints | Shared caches must never mix readers | `Vary` headers are not reliable across CDNs |
