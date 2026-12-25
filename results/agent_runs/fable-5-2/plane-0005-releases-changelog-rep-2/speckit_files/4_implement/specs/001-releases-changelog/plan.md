# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-changelog` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-changelog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a workspace-level **Release** that collects work items across projects, a **Release note** on every work item, a review-and-publish workflow with scheduling, and the public surfaces that read a fixed **published snapshot**: a changelog page and Atom feed on the Space app, an embeddable "What's new" widget, and subscriber email. Audience targeting, reactions, feedback into Intake, preview for members, and admin settings complete it.

Technical approach, in one paragraph: new Django models and one migration in the existing `db` app; all rules (who may do what, state changes, paste resolution, safe rendering, snapshots, image copying, identity verification, caching) in one service package, `plane/utils/releases/`, called by thin views on the three existing API surfaces (session app API, public Space API, token API). Publishing is a single locked transaction driven by a one-minute Celery beat sweep plus an `eta` task. Public content and reader-specific content are served by separate endpoints so that only public-only responses are ever cached. Image copying reuses the repository's pinned, redirect-checking fetcher with a non-overridable block on local and link-local addresses and content verification. UI is added to the web app (Releases, release editor, Changelog settings, Release note field), the Space app (changelog pages), and a new small widget package.

Details and alternatives: [research.md](./research.md). Entities: [data-model.md](./data-model.md). Interfaces: [contracts/](./contracts/). Validation: [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Python 3.12 (API, workers); TypeScript 5 / React (web, space, admin); plain TypeScript for the widget

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 + django-celery-beat, django-redis, `requests` 2.33 (pinned-IP fetcher), `nh3` (HTML sanitiser), `PyJWT` 2.15, `cryptography`, boto3 / django-storages; React Router 7 (SSR in Space, client-only in web), MobX, SWR, `@makeplane/propel`, `@plane/editor`, `@plane/i18n`, `tsdown`. **No new backend dependency.**

**Storage**: PostgreSQL (new tables in the `db` app, one migration, lockfile updated); Redis (public payload cache, generation counters, throttles); S3-compatible object storage through `S3Storage` (release images as `FileAsset`)

**Testing**: pytest in `apps/api` (`unit` and `contract` markers, run through `docker-compose-test.yml`); vitest for the new widget package and for `packages/services` additions; `pnpm check` (oxfmt, oxlint, tsc) for all TypeScript; `pnpm --filter=@plane/i18n sync:check` for locale keys. `apps/web` and `apps/space` have no unit-test runner, so their logic is kept thin and rule-bearing code sits in the API or the widget package.

**Target Platform**: Linux containers (API, worker, beat, web, space, admin behind the existing proxy); evergreen browsers; the widget runs on third-party origins

**Project Type**: Web application in a pnpm/turbo monorepo: Django API plus several React apps and shared packages

**Performance Goals**: Changelog page first byte < 200 ms and widget entries < 150 ms at the 95th percentile for public content; ≥ 95% of anonymous widget entry requests served from the prepared cache; scheduled releases live within 60 s after their time; public surfaces reflect any change within 60 s (SC-005, SC-007, FR-040)

**Constraints**:

- Nothing about an unpublished release is obtainable without workspace membership; "not found" is indistinguishable across causes (FR-037)
- Reader-specific responses are never cached or shared (FR-039)
- Publication, email and webhook happen exactly once (FR-035)
- Image copying contacts only public addresses or instance-allowed internal hosts, checked at every redirect step, never local or link-local; only verified images are kept; nothing from the response is shown (FR-066 – FR-068)
- App and token APIs enforce identical rules (FR-071, FR-072)
- All rendered content passes one sanitiser (FR-021)
- Limits: paste ≤ 500 entries; note ≤ 2,000 characters; image ≤ 10 MB and 30 s; identity token lifetime ≤ 24 h; feed 50 releases; widget 20 entries

**Scale/Scope**: 76 functional requirements across 10 user stories. About 16 new tables, 2 existing models extended, ~45 API endpoints on three surfaces, 3 new web routes, 5 new Space routes, 1 new package, 1 new locale namespace across 22 locales, 5 Celery tasks and 1 beat entry.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. Rather than pass vacuously, this plan is checked against the repository's binding instructions in `AGENTS.md`, which play the same role.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Use the repository's languages, frameworks and structure; `workspace:*` / `catalog:` for dependencies | PASS | PASS — no new backend dependency; the widget package uses catalog versions of `tsdown` and `vitest` |
| Strict TypeScript; oxfmt and OxLint clean | PASS | PASS — `pnpm check` is part of the quickstart |
| MobX stores in each app's `store/` folder | PASS | PASS — `apps/web/store/release/`, `apps/space/store/changelog.store.ts` |
| Primitives from `@makeplane/propel`; composites via `@plane/blocks` subpaths | PASS | PASS — no new primitives |
| All features require unit tests, using each package's existing framework | PASS | PASS with a note — pytest for the API, vitest for the widget and services packages. The web and Space apps have no unit-test runner; nothing is added there that a test would have to prove, because the rules live in the API. See Complexity Tracking. |
| Backend dependencies through uv; lockfile committed | PASS | PASS — none added |
| Migrations via `makemigrations`; `migrations_lockfile.txt` committed, never hand-edited | PASS | PASS — one migration in `db` |
| Translations: `en` is the source of truth, every locale has the same keys, use the `translate` skill | PASS | PASS — new `release.json` namespace in all locales |
| New `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header; PRs target `preview` | PASS | PASS — noted for the tasks step |
| Error handling with proper types and logging | PASS | PASS — uses `log_exception` and typed error codes in responses |

**Result**: no violations. One justified deviation is recorded under Complexity Tracking (a new package).

**Decisions made without a stakeholder** (the skill asks for these to be recorded): the spec lists ten departures from the PRD; this plan implements them as written. The plan adds four of its own, each marked **⚠ confirm** in research.md:

1. Project Guests do not count as project members for adding items (R-4).
2. A scheduled release is re-checked at publish time and returned to draft if approval has since become required (R-7).
3. People who were editors when a release was submitted cannot approve it, even if removed as editors afterwards (R-16).
4. Internal image hosts are set through environment variables on self-managed installs, not through the instance admin UI (R-13).

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Session API for workspace members and admins
│   ├── public-api.md    # Public changelog, preview, widget, subscriptions, images, Space pages
│   ├── external-api.md  # Token API (/api/v1)
│   └── widget-embed.md  # Embed snippet, script interface, identity token, webhook event
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── migrations_lockfile.txt                     # rewritten by makemigrations
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   ├── release.py                      # NEW Release, ReleaseEditor, ReleaseSection, ReleaseItem,
│   │   │   │                                   #     ReleaseSnapshot, ReleaseSlugHistory, ReleaseActivity,
│   │   │   │                                   #     ReleaseReaction, ReleaseEmailDelivery, WorkItemReleaseNote
│   │   │   ├── changelog.py                    # NEW ChangelogSettings, ChangelogApprover, ChangelogAudience,
│   │   │   │                                   #     ChangelogSubscriber, ChangelogReaderState, ChangelogDailyStat
│   │   │   ├── asset.py                        # + RELEASE_NOTE_IMAGE entity type
│   │   │   ├── webhook.py                      # + release flag
│   │   │   └── __init__.py                     # exports
│   │   └── migrations/0126_releases_changelog.py   # NEW (generated)
│   ├── utils/
│   │   ├── releases/                           # NEW — the single home of the rules
│   │   │   ├── feature.py                      # releases_enabled(workspace)
│   │   │   ├── permissions.py                  # roles on a release, approver rules, addable_issues()
│   │   │   ├── workflow.py                     # every status change, locked and recorded
│   │   │   ├── versioning.py                   # parse, sort keys, slug, reserved words
│   │   │   ├── paste.py                        # parse identifiers and links, resolve, uniform result
│   │   │   ├── notes.py                        # set_release_note(), deterministic draft
│   │   │   ├── rendering.py                    # render_safe(), email and feed rendering
│   │   │   ├── snapshot.py                     # build snapshot, public subset, audience filter
│   │   │   ├── images.py                       # safe fetch, verification, storage, publish log
│   │   │   ├── identity.py                     # identity, preview and image tokens
│   │   │   ├── cache.py                        # generation counter, public payload cache
│   │   │   ├── scheduling.py                   # local time + zone → instant
│   │   │   └── activity.py                     # ReleaseActivity writer
│   │   ├── ip_address.py                       # + optional hard_block in resolve_and_validate
│   │   ├── url_security.py                     # + hard_block passed through the pinned fetch helpers
│   │   └── instance_config_variables/core.py   # + ENABLE_RELEASES
│   ├── settings/common.py                      # + RELEASE_IMAGE_ALLOWED_HOSTS / _IPS, RELEASE_IMAGE_MAX_BYTES,
│   │                                           #   RELEASES_ENABLED_WORKSPACES, throttle rates, widget CORS middleware
│   ├── middleware/changelog_widget_cors.py     # NEW credential-free CORS for the widget prefix only
│   ├── throttles/changelog.py                  # NEW per-address, per-reader, per-email throttles
│   ├── app/
│   │   ├── views/release/                      # NEW base.py, item.py, review.py, note.py
│   │   ├── views/workspace/changelog.py        # NEW settings, approvers, audiences, subscribers, stats
│   │   ├── serializers/release.py              # NEW explicit field lists per viewer type
│   │   ├── urls/release.py                     # NEW
│   │   ├── views/asset/v2.py                   # + binding check for RELEASE_NOTE_IMAGE
│   │   └── views/issue/…                       # + release-note endpoint; remove from releases on delete/archive
│   ├── space/
│   │   ├── views/changelog.py                  # NEW public list, release, feed, preview, assets
│   │   ├── views/changelog_widget.py           # NEW entries, session, seen, reactions, feedback
│   │   ├── views/changelog_subscription.py     # NEW subscribe, confirm, unsubscribe, open
│   │   ├── serializer/changelog.py             # NEW
│   │   └── urls/changelog.py                   # NEW
│   ├── api/
│   │   ├── views/release.py                    # NEW
│   │   ├── serializers/release.py              # NEW
│   │   └── urls/release.py                     # NEW
│   ├── bgtasks/
│   │   ├── release_publish_task.py             # NEW publish_release, publish_due_releases
│   │   ├── release_image_task.py               # NEW pre-publish check and image copying
│   │   ├── release_email_task.py               # NEW confirmation and release emails
│   │   ├── release_notification_task.py        # NEW approver and owner notifications
│   │   ├── changelog_metric_task.py            # NEW
│   │   ├── issue_activities_task.py            # + release_note activity
│   │   └── webhook_task.py                     # + release event
│   ├── celery.py                               # + one-minute beat entry
│   ├── license/api/views/instance.py           # + is_releases_enabled in instance config
│   └── tests/
│       ├── factories.py                        # + release and changelog factories
│       ├── unit/utils/releases/                # NEW versioning, paste, permissions, workflow, rendering,
│       │                                       #     snapshot, images, identity, scheduling, cache
│       ├── unit/bg_tasks/test_release_*.py     # NEW exactly-once publish, sweep, email, image task
│       ├── contract/app/test_release_*.py      # NEW roles, item field sets, review rules, note write scope
│       ├── contract/app/test_changelog_*.py    # NEW settings (admin-only), embargo, preview, widget, images,
│       │                                       #     subscription, caching headers, CORS
│       └── contract/api/test_release_*.py      # NEW token API and parity with the app API
└── templates/emails/changelog/                 # NEW confirm_subscription.html, release_published.html,
                                                #     release_review.html

apps/web/
├── app/routes/core.ts                          # + releases and settings/changelog routes
├── app/(all)/[workspaceSlug]/(projects)/releases/            # NEW list page, [releaseId] page
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx   # NEW
├── components/releases/                        # NEW list, filters, create modal, editor (rows, sections,
│                                               #     paste box, picker), review bar, schedule modal,
│                                               #     publish check, activity, people
├── components/settings/changelog/              # NEW general, branding, approval, audiences, widget, subscribers
├── components/issues/issue-detail/main-content.tsx   # + Release note field
├── components/issues/peek-overview/issue-detail.tsx  # + Release note field
├── components/issues/release-note/             # NEW the field itself
├── components/workspace/sidebar/               # + Releases entry (hidden when the feature is off)
├── services/release.service.ts, services/changelog.service.ts   # NEW
└── store/release/                              # NEW release.store.ts, release-item.store.ts, changelog-settings.store.ts

apps/space/
├── app/routes.ts                               # + changelog routes, declared before :workspaceSlug/:projectId
├── app/[workspaceSlug]/changelog/              # NEW layout.tsx, page.tsx, [versionSlug]/page.tsx,
│                                               #     feed[.]xml.ts, subscribe/confirm/page.tsx, unsubscribe/page.tsx
├── components/changelog/                       # NEW header, release card, sections, reactions, subscribe form,
│                                               #     preview ribbon
├── store/changelog.store.ts                    # NEW
└── public/changelog-widget.js                  # build output copied from the widget package (not committed)

apps/admin/
└── app/(all)/(dashboard)/…                     # + Releases on/off switch (ENABLE_RELEASES)

packages/
├── changelog-widget/                           # NEW plain TypeScript, tsdown single-file build, vitest
│   ├── src/index.ts, api.ts, render.ts, state.ts, styles.ts
│   └── src/*.test.ts
├── types/src/release/                          # NEW shared types
├── constants/src/release.ts                    # NEW statuses, emoji set, limits
├── services/src/release/                       # NEW Space-side changelog service (+ vitest)
└── i18n/src/locales/*/release.json             # NEW namespace in every locale
```

**Structure Decision**: Follow the existing monorepo layout exactly. Backend work goes into `apps/api/plane` using its current split (models in `db`, views per API surface under `app/`, `space/`, `api/`, tasks in `bgtasks/`, helpers in `utils/`). The one structural choice is to put every rule in `plane/utils/releases/` so the three API surfaces stay thin and cannot diverge. Frontend work goes into the existing `apps/web`, `apps/space` and `apps/admin` apps and shared packages. The only new workspace package is `packages/changelog-widget`.

## Design notes that tasks must preserve

These are the points where a shortcut during implementation would break a requirement. Each is detailed in research.md.

| # | Rule | Requirement | Research |
|---|---|---|---|
| 1 | Views call the service package for every permission and state decision; no rule is written in a view | FR-071, FR-072 | R-1 |
| 2 | Release notes are written only through `set_release_note`; the release editor path can touch no other work-item field | FR-017 | R-2 |
| 3 | Adding items always goes through `addable_issues(user)`; the result is `{added, not_added}` with no reasons | FR-007, FR-008 | R-4 |
| 4 | Release item responses use fixed field lists chosen by viewer type; no general work-item serializer | FR-016, FR-018 | R-5 |
| 5 | Every HTML fragment passes `render_safe` on write and again at snapshot; plain text is escaped by the renderer | FR-021 | R-6 |
| 6 | Public endpoints read only `status = published` and the snapshot's public subset, and return one uniform `404` | FR-037, FR-038, FR-045 | R-7 |
| 7 | `publish_release` is one locked transaction; email rows are unique per release and subscriber; the webhook is guarded | FR-035, FR-050 | R-8 |
| 8 | Public and reader-specific data use separate endpoints; only the public ones use the cache; `cache_response` is not used | FR-039, FR-040 | R-9 |
| 9 | The Space server render forwards no cookies; preview is fetched in the browser | FR-047 | R-10 |
| 10 | Widget endpoints have no authentication classes and credential-free CORS; preview needs an explicit token | FR-048, FR-053 | R-11 |
| 11 | Identity tokens: `HS256` only, signed with the identity secret, `exp` required, lifetime ≤ 24 h; any failure means anonymous | FR-057, FR-058 | R-12 |
| 12 | The image fetcher applies the hard block on every hop, even for allowed internal hosts; allow-lists are environment-only and self-managed-only | FR-066, FR-069 | R-13 |
| 13 | Only verified images are stored; internal asset references must belong to that note or release; failed images are omitted; the log holds address and reason only | FR-065, FR-067, FR-068 | R-14 |
| 14 | Release images are served only through the guarded endpoint, never the open static-asset endpoint | FR-041 | R-14 |
| 15 | Audience keys are never removed automatically; an empty list is the only thing that means public | FR-063, FR-064 | R-15 |
| 16 | Approval eligibility is checked against stored submission-time facts as well as current roles | FR-024 | R-16 |
| 17 | The identity signing secret is stored encrypted, returned only by admin-only endpoints, and never written to activity or logs | FR-057, FR-075 | R-12, R-20 |

## Suggested delivery order

For `/speckit-tasks` to refine. Each step is independently testable and follows the story priorities.

1. **Foundation**: models, migration, feature check, service package skeleton, factories.
2. **Story 1** (P1): releases, editors, items, picker, paste; app API and token API; Releases list and editor shell in web.
3. **Story 2** (P1): Release note field, drafts, sections, sanitiser, note images (upload).
4. **Story 3** (P1): review workflow, scheduling, publish transaction, snapshot, beat sweep, notifications.
5. **Story 4** (P1): public API, cache, Space pages, feed, settings (on/off, branding), archive.
6. **Story 5** (P2): patch exemption.
7. **Story 6** (P2): widget package, widget endpoints, CORS middleware, key regeneration.
8. **Story 7** (P2): audiences, identity tokens, personalised widget endpoint, reactions, feedback.
9. **Story 8** (P2): preview on page and in widget.
10. **Story 9** (P3): subscriptions and email.
11. **Story 10** (P3): remaining settings, instance switch, external image copying with internal hosts, metrics, webhook.

External image copying is scheduled late because it carries the most risk; until it lands, images that are not already Plane uploads are omitted at publish and listed in the publish log, which is the behaviour FR-068 already defines for a failed copy.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| A new workspace package, `packages/changelog-widget` | The widget runs on customers' sites, must load fast and must not pull in React or the app bundles (SC-007). It needs its own single-file build and its own tests. | Building it inside `apps/space`: it would share that app's bundler configuration and dependencies, and the Space app has no unit-test runner for the widget's logic. |
| No unit tests inside `apps/web` and `apps/space` | Neither app has a test runner today; `AGENTS.md` says to use the existing framework per package. | Introducing a runner in two apps is a tooling change outside this feature. Rules are tested where they live (API, widget package); UI is covered by types, lint and the quickstart scenarios. |
| A separate table for the work-item Release note instead of columns on the work item | Gives release editors a write path that structurally cannot reach other work-item fields (FR-017). | Columns on `Issue` would route that write through the general work-item serializer and rewrite a very large table. |
