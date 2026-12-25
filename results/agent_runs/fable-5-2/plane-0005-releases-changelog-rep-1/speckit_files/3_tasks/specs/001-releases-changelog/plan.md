# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-changelog` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-changelog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a workspace-level **Release** object that collects work items from any project, a **Release note** field on every work item, a review → approve → publish/schedule workflow, and four customer-facing surfaces produced from an immutable **published snapshot**: the public changelog page and release pages (Space app), an Atom feed, an embeddable "What's new" widget with audience targeting, reactions and feedback, and subscriber email.

Technical approach, in one paragraph: new Django models in the existing `db` app; all rules (roles, state machine, visibility, sanitising, audience filtering, token verification, image copying) live in one shared backend package, `plane/utils/release/`, that every route calls — the session app API (`/api/`), the token API (`/api/v1/`), the public API (`/api/public/`) and Celery tasks — so no rule is enforced in only one place (FR-064). Public endpoints are **identity-blind** (they never read a session or token) and are the only responses that are cached or marked cacheable; preview and audience-targeted responses are served from different URLs with `no-store` (FR-042). Publishing is a single guarded database transition performed by a Celery beat task every minute (FR-031), and everything public is rendered only from the snapshot (FR-032). The widget is a small loader script plus a sandboxed iframe served by the Space app, so release-note HTML never enters the host page (FR-019).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript 5 / React with React Router 8 (`apps/web`, `apps/space`, `apps/admin`); one dependency-free browser script for the widget loader

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 + django-celery-beat, django-redis, `nh3` (HTML sanitising), `PyJWT` (identity tokens), `requests` through the existing `plane.utils.url_security` pinned fetcher, `django.utils.feedgenerator` (Atom); MobX, SWR, `@plane/editor`, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n` on the front end. **No new third-party dependencies** on either side.

**Storage**: PostgreSQL (new tables in the `db` app, three new columns on `issues`, one on `webhooks`); S3-compatible object storage through the existing `S3Storage`/`FileAsset`; Redis for the anonymous-response cache, throttles and metric counters

**Testing**: `pytest` + `pytest-django` in `apps/api/plane/tests` (`unit` and `contract` markers, run with `docker-compose-test.yml`); `vitest` in `packages/services` and `packages/blocks` (the only front-end packages touched that have a test runner)

**Target Platform**: Linux containers (api, worker, beat-worker, web, space, admin, proxy); evergreen browsers for the apps; any browser with `iframe sandbox` support for the embedded widget

**Project Type**: Web application — Django API + Celery workers, three React Router apps, shared TypeScript packages in a pnpm/turbo monorepo

**Performance Goals**: changelog page starts loading < 200 ms p95 and widget entries arrive < 150 ms p95 for anonymous readers; ≥ 95% of anonymous widget requests served from cache (SC-007); pasting 500 identifiers resolves in one request with a constant number of queries (SC-001); scheduled releases public ≤ 60 s after their time, never before (SC-004); edits/archives reflected ≤ 60 s (SC-009)

**Constraints**: zero disclosure before the publish moment on every surface (SC-003); zero cross-audience delivery (SC-005); outbound image fetches never reach non-allowed private addresses and only verified images are stored or served (SC-008); every permission enforced server-side on every route (FR-064); migrations go through `makemigrations` + `migrations_lockfile.txt`; every locale keeps the same i18n keys; new `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header

**Scale/Scope**: ≤ 500 identifiers per paste; releases of 50–500 items; feed of 50 releases; widget of 20 entries; 17 new tables; roughly 45 endpoints across four URL roots; 2 new web routes + 1 settings page + 1 instance-admin page; 6 new Space routes; 1 new i18n namespace across 22 locales

No item above is left as NEEDS CLARIFICATION; the open points found while filling this section are resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principle names only), so it defines **no gates**. Nobody was available to ratify principles, and this step does not write the constitution. In its place the plan is checked against the repository's binding rules in `AGENTS.md`, treated as gates:

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|
| Use existing languages, frameworks and layout; `workspace:*` / `catalog:` imports | PASS | PASS — no new packages, apps or third-party dependencies |
| Strict TypeScript; oxfmt/oxlint clean | PASS | PASS — nothing in the design needs an exemption |
| MobX stores in each app's `store/` folder | PASS | PASS — `apps/web/store/release/`, `apps/space/store/changelog.store.ts` |
| Primitives from `@makeplane/propel`; composite components in `@plane/blocks` with subpath imports | PASS | PASS — shared changelog renderer is `@plane/blocks/changelog` |
| All features require unit tests, in the package's existing framework | PASS | PASS — pytest unit + contract suites listed below; vitest in `packages/services` and `packages/blocks`. `apps/web`, `apps/space`, `apps/admin` have no test runner, so testable logic is kept in the API or in those two packages rather than adding a runner |
| Migrations generated by `makemigrations`, lockfile committed, never hand-edited | PASS | PASS |
| `en` is the source of truth; every locale has the same keys; `translate` skill; `sync:check` | PASS | PASS — one new namespace, `release.json` |
| `COPYRIGHT.txt` header on new `.py`/`.ts`/`.tsx` | PASS | PASS |
| PRs target `preview` | PASS | PASS |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Session API used by the web app (/api/)
│   ├── external-api.md  # Token API for pipelines (/api/v1/)
│   ├── public-api.md    # Anonymous + reader API used by Space, feed, email links (/api/public/)
│   ├── widget.md        # Embed snippet, identity token, loader ↔ iframe protocol
│   └── events.md        # release.published webhook, email, activity verbs
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   ├── release.py            # NEW Release, ReleaseOwnerHistory, ReleaseEditor, ReleaseSection,
│   │   │   │                         #     ReleaseItem, ReleaseSnapshot, ReleaseImage, ReleaseActivity
│   │   │   ├── changelog.py          # NEW ChangelogSettings, ChangelogApprover, ChangelogAudience,
│   │   │   │                         #     ChangelogSettingsActivity, ChangelogSubscriber,
│   │   │   │                         #     ChangelogEmailDelivery, ChangelogReaction, ChangelogReaderState,
│   │   │   │                         #     ChangelogMetricDaily
│   │   │   ├── issue.py              # + release_note_html / _stripped / _updated_at
│   │   │   ├── webhook.py            # + release boolean
│   │   │   ├── asset.py              # + EntityTypeContext values for release images and changelog logo
│   │   │   └── __init__.py
│   │   └── migrations/               # generated: 0126_… (and follow-ups per story)
│   ├── utils/
│   │   ├── release/                  # NEW — the single home of every rule
│   │   │   ├── feature.py            # releases switch (instance / workspace)
│   │   │   ├── roles.py              # live role resolution: viewer, owner, editor, admin, approver
│   │   │   ├── version.py            # MAJOR.MINOR.PATCH parsing, patch detection, sort keys
│   │   │   ├── workflow.py           # state machine, eligibility, approval reset, version-change rules
│   │   │   ├── items.py              # viewable-work-item predicate, paste parsing/resolution, row payload
│   │   │   ├── notes.py              # effective note, deterministic draft, pinning, pending updates
│   │   │   ├── sections.py           # section map, placement, ordering
│   │   │   ├── audience.py           # targeting evaluation, widening detection
│   │   │   ├── sanitizer.py          # customer-safe HTML allowlist
│   │   │   ├── snapshot.py           # build / refresh / public + audience projections
│   │   │   ├── images.py             # reference resolution, guarded fetch, content sniffing, storage
│   │   │   ├── identity.py           # widget key check, identity-token verification, reader keys
│   │   │   ├── schedule.py           # local time + zone → instant
│   │   │   ├── cache.py              # anonymous-payload cache + generation counter
│   │   │   ├── feed.py               # Atom document
│   │   │   ├── subscribers.py        # subscribe / confirm / unsubscribe tokens
│   │   │   ├── feedback.py           # Intake item creation
│   │   │   ├── activity.py           # release + settings audit writers
│   │   │   └── metrics.py            # counters
│   │   ├── ip_address.py             # + optional hard-block predicate for operator-trusted hosts
│   │   ├── url_security.py           # + pass-through of that predicate
│   │   └── instance_config_variables/core.py   # + ENABLE_RELEASES, RELEASE_IMAGE_INTERNAL_HOSTS
│   ├── app/
│   │   ├── permissions/release.py    # NEW thin DRF permission classes over utils/release/roles.py
│   │   ├── serializers/release.py    # NEW (+ issue.py: release_note_html)
│   │   ├── views/release/            # NEW base.py, item.py, section.py, workflow.py, activity.py,
│   │   │                             #     asset.py, preview.py
│   │   ├── views/workspace/changelog.py   # NEW settings, approvers, audiences, credentials, subscribers
│   │   └── urls/release.py           # NEW (+ registered in urls/__init__.py)
│   ├── api/                          # /api/v1/
│   │   ├── serializers/release.py    # NEW
│   │   ├── views/release.py          # NEW
│   │   └── urls/release.py           # NEW
│   ├── space/                        # /api/public/
│   │   ├── serializer/changelog.py   # NEW
│   │   ├── views/changelog.py        # NEW page, release, feed, image, subscribe
│   │   ├── views/changelog_widget.py # NEW entries, identified entries, seen, reaction, feedback
│   │   └── urls/changelog.py         # NEW
│   ├── license/api/views/            # + instance-admin endpoints for the switch and internal image hosts
│   ├── throttles/changelog.py        # NEW scoped throttles
│   ├── bgtasks/
│   │   ├── release_publish_task.py   # NEW publish_due_releases (beat), publish_release, refresh
│   │   ├── release_image_task.py     # NEW stage/copy images
│   │   ├── changelog_email_task.py   # NEW confirmation + release emails
│   │   ├── changelog_metric_task.py  # NEW flush counters
│   │   ├── issue_activities_task.py  # + track_release_note
│   │   └── webhook_task.py           # + "release" event payload
│   ├── celery.py                     # + two beat entries
│   ├── settings/common.py            # + throttle rates, image limits
│   └── tests/
│       ├── unit/utils/               # test_release_version.py, _workflow.py, _items_paste.py, _notes.py,
│       │                             # _audience.py, _sanitizer.py, _snapshot.py, _identity.py,
│       │                             # _schedule.py, _images.py, _cache.py, _subscribers.py
│       ├── unit/bg_tasks/            # test_release_publish_task.py, test_release_image_task.py,
│       │                             # test_changelog_email_task.py
│       ├── unit/models/              # test_release_models.py
│       ├── contract/app/             # test_release_*_app.py, test_changelog_settings_app.py
│       ├── contract/api/             # test_releases.py, test_release_permission_parity.py
│       └── contract/space/           # NEW dir: test_changelog_public.py, test_changelog_embargo.py,
│                                     # test_changelog_widget.py, test_changelog_cache_isolation.py,
│                                     # test_changelog_subscribe.py, test_changelog_images.py
├── templates/emails/changelog/       # NEW confirm_subscription.html, release_published.html
└── migrations_lockfile.txt           # rewritten by makemigrations

apps/web/
├── app/routes/core.ts                                   # + releases, settings/changelog routes
├── app/(all)/[workspaceSlug]/(projects)/releases/       # NEW page.tsx, [releaseId]/page.tsx, header.tsx
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx   # NEW
├── components/releases/                                 # NEW list, filters, create modal, editor (rows,
│                                                        # sections, paste dialog, picker, note editor),
│                                                        # review bar, schedule dialog, publish log,
│                                                        # activity, people, widget-preview
├── components/settings/changelog/                       # NEW general, sections, approvals, audiences,
│                                                        # widget credentials, subscribers
├── components/issues/issue-detail/main-content.tsx      # + Release note field
├── components/issues/peek-overview/issue-detail.tsx     # + Release note field
├── components/issues/issue-detail/issue-activity/       # + release_note activity row
├── services/release.service.ts, services/changelog-settings.service.ts   # NEW
└── store/release/                                       # NEW release.store.ts, release-editor.store.ts,
                                                         #     changelog-settings.store.ts (+ root.store.ts)

apps/space/
├── app/routes.ts                                        # + changelog routes
├── app/[workspaceSlug]/changelog/                       # NEW layout.tsx, page.tsx, [releaseSlug]/page.tsx,
│                                                        #     feed[.]xml.ts, subscribe/confirm/page.tsx,
│                                                        #     unsubscribe/page.tsx, widget/page.tsx
├── components/changelog/                                # NEW page shell, preview ribbon, subscribe form
├── store/changelog.store.ts                             # NEW (+ root.store.ts)
└── public/changelog/widget.js                           # NEW dependency-free loader

apps/admin/
└── app/(all)/(dashboard)/releases/page.tsx              # NEW instance switch + internal image hosts

packages/
├── types/src/release/                                   # NEW release.ts, changelog.ts (+ index.ts)
├── constants/src/release.ts                             # NEW statuses, defaults (+ workspace.ts sidebar
│                                                        #     item, settings/workspace.ts entry)
├── services/src/changelog/                              # NEW sites-changelog.service.ts (+ tests)
├── blocks/src/changelog/                                # NEW release-entry, section, reactions, entry
│                                                        #     list — shared by Space page, widget and
│                                                        #     in-app preview (+ tests)
└── i18n/src/locales/<lang>/release.json                 # NEW namespace in all 22 locales
```

**Structure Decision**: The feature follows the monorepo as it is. Backend work stays in the existing Django project `apps/api/plane`, split the way existing features are split (`db/models`, `app/` for the web app's session API, `api/` for the token API, `space/` for public endpoints, `bgtasks/` for Celery), plus one new rules package `plane/utils/release/`. That package is the one structural addition: existing features put logic in views, but this feature has the same rules reachable from four routes, and a shared module is how the plan guarantees they cannot drift apart. Front-end work goes into the three existing apps and four existing shared packages; nothing new is added to `pnpm-workspace.yaml`.

## Design overview

The details are in the Phase 0/1 documents; this is the map.

| Concern | Where it is decided | Where it is specified |
|---|---|---|
| Who may do what, on every route | [research.md §2](./research.md#2-roles-and-permission-enforcement) | permission matrix in [contracts/app-api.md](./contracts/app-api.md#permission-matrix) |
| Which work items a person may add; what a row shows | [research.md §3](./research.md#3-adding-work-items-and-what-a-release-row-exposes) | [contracts/app-api.md](./contracts/app-api.md#items) |
| Release note field, drafts, pinning, pending updates | [research.md §4](./research.md#4-release-note-storage-drafts-and-pinning) | [data-model.md](./data-model.md#releaseitem) |
| Status machine, approval, patch exemption, re-approval | [research.md §5](./research.md#5-workflow-approval-and-the-patch-exemption) | [data-model.md](./data-model.md#state-transitions) |
| Scheduling and exactly-once publishing | [research.md §6](./research.md#6-scheduling-and-exactly-once-publishing) | [contracts/events.md](./contracts/events.md) |
| Snapshot, sanitising, public address | [research.md §7](./research.md#7-published-snapshot-sanitising-and-public-address) | [data-model.md](./data-model.md#releasesnapshot) |
| Embargo and cache isolation | [research.md §8](./research.md#8-embargo-caching-and-response-isolation) | [contracts/public-api.md](./contracts/public-api.md#caching-rules) |
| Widget, widget key, identity token | [research.md §9](./research.md#9-widget-embedding-and-reader-identity) | [contracts/widget.md](./contracts/widget.md) |
| Image copying | [research.md §10](./research.md#10-image-copying) | [contracts/public-api.md](./contracts/public-api.md#images) |
| Subscribers and email | [research.md §11](./research.md#11-subscriber-email) | [contracts/public-api.md](./contracts/public-api.md#subscriptions) |
| Reactions and feedback | [research.md §12](./research.md#12-reactions-and-feedback) | [contracts/public-api.md](./contracts/public-api.md#widget) |
| Feature switch, instance settings | [research.md §13](./research.md#13-feature-switch-and-instance-settings) | [contracts/app-api.md](./contracts/app-api.md#instance-admin) |
| Metrics, audit | [research.md §14](./research.md#14-activity-audit-and-product-measures) | [data-model.md](./data-model.md) |

### Delivery order

Stories are independently testable in the spec; the build order below keeps every increment shippable behind the `releases` switch.

1. **Foundation** — models and migration, `utils/release` (feature, roles, version, activity), permission classes, feature-switch plumbing, types/constants/i18n namespace, sidebar entry.
2. **US1** assemble — release CRUD, people, picker, paste, list filters.
3. **US2** notes — work-item Release note field + activity, release editor, drafts, sections.
4. **US3 + US5** review/publish — workflow, schedule, beat publisher, snapshot, sanitiser, patch exemption, webhook event.
5. **US6** settings — changelog settings, approvers, section map, credentials, instance-admin page.
6. **US4** public page + feed — public API, cache, Space routes.
7. **US12** images — staging, guarded fetch, verified storage, publish log, public image endpoint. (Until this lands, publishing keeps only images already uploaded to Plane and omits external links, which is the FR-062 failure behaviour, so US3/US4 never hot-link.)
8. **US7 + US8** widget and audiences — loader, iframe route, identity tokens, targeted projections.
9. **US9** preview, **US10** email, **US11** reactions/feedback, **US13** token API — independent of one another.
10. **Measures** (FR-070) and hardening pass against the SC-003/SC-005/SC-008 test suites.

### Decisions made without a human available

The run instructions say nobody can answer questions, so the following choices were made here and are recorded in [research.md](./research.md) with their alternatives. They are the ones most worth a second look by the PM / engineering lead:

- The constitution is unfilled; `AGENTS.md` was used as the gate list (above).
- The repository is the community edition (`IS_SELF_MANAGED = True`, no feature-flag service). The `releases` switch is an instance configuration value plus a per-workspace boolean that only takes effect when `IS_SELF_MANAGED` is false (research §13).
- "Entry" (widget, reactions, feedback) is defined as one note inside a published release (research §12).
- Content edits to a published release go live through an explicit **Update** action; name and version edits go live immediately (research §7).
- Notes are pinned when a release is approved or scheduled, and approval carries a digest of what the approver read (research §4, §5).
- Images referenced only by audience-targeted content are served through short-lived signed addresses (research §10).
- The feed address on the Space host redirects to the API-rendered Atom document (research §8).
- No image-decoding library is added; image type is verified by signature inspection and the type is pinned when serving (research §10).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
