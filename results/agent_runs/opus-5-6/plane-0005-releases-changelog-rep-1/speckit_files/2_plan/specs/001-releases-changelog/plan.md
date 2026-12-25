# Implementation Plan: Releases & Public Changelog

**Branch**: `001-releases-changelog` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-releases-changelog/spec.md`

## Summary

Teams assemble a workspace-level release from work items in any project, edit customer-facing notes, get approval and publish on schedule. Readers see the result on a hosted page, in a feed, in an embeddable widget and by email, with some content targeted to audiences.

The approach has three layers:

1. **Working copy**: Django models and in-app endpoints for releases, items, notes, review and scheduling, used by new screens in `apps/web`.
2. **Published version**: publishing writes a separate, fixed copy in one transaction. Public surfaces read only this copy, and one renderer applies targeting and HTML clean-up for all of them.
3. **Public surfaces**: server-rendered pages and feed in `apps/space`, a small script in a new package for the widget, and background tasks for email, webhooks and image copying.

The main risks are leaks (embargoed, targeted or private content) and unsafe image fetching. The design removes whole classes of leak: Release notes are not a column on `Issue`, copied images are not `FileAsset` rows, and the public HTML document never varies by reader.

## Technical Context

**Language/Version**: Python 3.12 (API); TypeScript in strict mode on Node 22 (front end)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, requests, PyJWT, nh3, boto3; React, React Router 8, MobX, SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/editor`. No new Python or npm runtime dependencies

**Storage**: PostgreSQL 15; Redis for rendered content, rate limits and counters; S3 or MinIO for images; RabbitMQ as the task broker

**Testing**: pytest in Docker for `apps/api` (unit and contract); vitest in packages; manual scenarios in [quickstart.md](./quickstart.md) for `apps/web` and `apps/space`, which have no unit test runner

**Target Platform**: Linux containers, both Plane Cloud and self-managed; current evergreen browsers

**Project Type**: Web application monorepo (Django API, React Router front ends, shared packages)

**Performance Goals**: 95% of changelog visits show content in under 200 ms; 95% of widget requests answered in under 150 ms; 95% of anonymous widget requests served without regenerating content; scheduled releases public within 60 seconds

**Constraints**: Nothing about a release leaves the workspace before its publish time. Changes are visible within 60 seconds. Works on self-managed instances with no CDN and one task queue. Existing endpoints keep their behaviour

**Scale/Scope**: 71 functional requirements, 11 user stories, 22 new tables, 4 changed models, 22 languages. Pastes of up to 500 items, 50 releases in the feed, 20 entries in the widget

All unknowns were resolved in [research.md](./research.md). Six points need stakeholder confirmation and are listed there as O1 to O6; none blocks implementation.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Rule from `AGENTS.md` | Before research | After design | How |
|---|---|---|---|
| Strict TypeScript, `workspace:*` and `catalog:` imports | Pass | Pass | New package follows the existing package layout |
| All features have unit tests, using each package's framework | Pass | Pass, with a limit | API and packages are tested. `apps/web` and `apps/space` have no runner, so logic is placed in packages (research R25) |
| UI from `@makeplane/propel` and `@plane/blocks` | Pass | Pass, one exception | The widget cannot use React components (see Complexity Tracking) |
| Stores in each app's `store/` folder | Pass | Pass | `apps/web/store/release/` |
| Migrations through `makemigrations`, lockfile committed | Pass | Pass | Schema changes only, no backfill |
| Strings in every locale, using the `translate` skill | Pass | Pass | New `release` and `changelog` namespaces |
| `COPYRIGHT.txt` header on new `.py`, `.ts`, `.tsx` files | Pass | Pass | |
| Pull requests against `preview` | Pass | Pass | |

**Result**: Pass before research and after design.

## Design Overview

### Requirement coverage

| Area | Requirements | Design |
|---|---|---|
| Releases and items | FR-001 to FR-014 | [data-model](./data-model.md), [app-api](./contracts/app-api.md), [integrations](./contracts/integrations.md) |
| Release notes | FR-015 to FR-023 | Research R1, R2, R18, R23 |
| Review and publishing | FR-024 to FR-035 | [Status transitions](./data-model.md#release-status-transitions), research R7, R8, R16 |
| Images | FR-036 to FR-043 | Research R3 to R6 |
| Page, feed, preview | FR-044 to FR-050 | [public-api](./contracts/public-api.md), research R9 to R11, R17 |
| Email | FR-051 to FR-054 | [integrations](./contracts/integrations.md#emails), research R8, R22 |
| Widget and audiences | FR-055 to FR-063 | [widget](./contracts/widget.md), research R12 to R16 |
| Reactions and feedback | FR-064 to FR-067 | Research R19, R21 |
| Settings, rollout, measurement | FR-068 to FR-071 | Research R20, R24 |

### Service layer

Existing views often hold their own logic. Here the in-app API, the automation API, tasks and public reads share rules, so the rules live in `apps/api/plane/utils/releases/` and views stay thin.

| Module | Responsibility |
|---|---|
| `access.py` | `releases_enabled`, who may edit, run or approve, and which work items a user can see |
| `items.py` | Parse and resolve pasted entries, assign sections, remove deleted work items |
| `notes.py` | Save notes, automatic drafts, held copies, offered text |
| `workflow.py` | Status transitions, approval rules, scheduling and time zones. Always locks the release row |
| `targeting.py` | Clauses, "can this reader see it", "does this change broaden visibility" |
| `publishing.py` | `publish_release()`, edits to the published version, `content_revision` |
| `rendering.py` | Strict HTML clean-up and the single function that builds public output for a given reader |
| `images.py` | Find images in notes, fetch, check content, store, issue signed addresses |
| `identity.py` | Reader tokens and preview passes |

`rendering.py` is the only code that produces public output. The page, feed, widget, email and webhook all call it with a reader: `anonymous`, `identified(audiences)` or `preview`.

### Existing code that must change

| File | Change | Why |
|---|---|---|
| `apps/api/plane/utils/ip_address.py`, `url_security.py` | Optional `address_policy` parameter | Research R4 |
| `apps/api/plane/settings/common.py` | `CORS_URLS_REGEX`, `RELEASE_IMAGE_SIZE_LIMIT` | Research R13 |
| `apps/api/plane/celery.py` | Beat entries: publish due (10 s), announcement sweep (1 min), metric roll-up (hourly), subscriber clean-up (daily) | Research R7, R8 |
| `apps/api/plane/middleware/logger.py` | Redact changelog tokens in logged paths | Research R22 |
| `apps/api/plane/space/serializer/intake.py`, `space/views/intake.py` | Explicit fields; exclude changelog feedback from the public list | Research R19 |
| `apps/api/plane/app/views/asset/v2.py` | Support `ISSUE_RELEASE_NOTE` in project routes, refuse it in the workspace route | Research R2 |
| Project serializers in `app/` and `api/` | `open_to_releases` read-only | FR-008 |
| Webhook model, serializer, views and web form | `release` option | FR-034 |
| `apps/space/app/providers.tsx`, `routes.ts` | Instance provider moved to a layout route; new routes | Research R11 |
| Deployment files: compose (root, CLI) and all-in-one | `API_BASE_URL` for the Space server | Research R11 |

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-changelog/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1 to R25, open points
├── data-model.md        # Tables, status transitions, validation
├── quickstart.md        # Validation scenarios
├── contracts/
│   ├── app-api.md       # In-app and settings API
│   ├── public-api.md    # Pages, feed, public API, page previews
│   ├── widget.md        # Embed snippet, widget API, reader identity
│   └── integrations.md  # Automation API, webhook, email
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/release.py, changelog.py          # new
│   │   ├── migrations/0126_*.py                     # generated
│   │   └── management/commands/set_releases_rollout.py
│   ├── utils/
│   │   ├── releases/                                # service layer (new)
│   │   └── release_image_policy.py                  # new
│   ├── app/{serializers,urls}/release.py, changelog.py
│   ├── app/views/release/, app/views/changelog/     # in-app API, page previews
│   ├── api/{serializers,urls,views}/release.py      # automation API
│   ├── space/urls/changelog.py
│   ├── space/views/changelog/                       # public API and widget API
│   ├── throttles/changelog.py
│   ├── bgtasks/release_publish_task.py, release_image_task.py,
│   │           changelog_email_task.py, changelog_metrics_task.py
│   └── tests/
│       ├── unit/utils/releases/, unit/bg_tasks/, unit/models/
│       └── contract/app/, contract/api/, contract/space/
└── templates/emails/changelog/

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/releases/              # list and [releaseId] editor
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/releases/
├── app/routes/core.ts
├── components/releases/                 # list, editor, review, schedule, images, activity
├── components/changelog-settings/
├── components/issues/release-note/      # shown in the detail and peek views
└── store/release/, hooks/store/use-release.ts

apps/space/
├── app/(changelog)/                     # layout, list, release, subscription
├── app/(changelog)/feed.ts, widget.ts   # resource routes
├── app/(changelog)/api.server.ts        # server-side requests
└── components/changelog/                # page, entry, reactions, preview merge

apps/admin/app/(all)/(dashboard)/releases/   # switch and permitted image hosts

packages/
├── changelog-widget/                    # new: embeddable script, vitest
├── types/src/release/, changelog.ts
├── services/src/release/, changelog/
├── constants/src/release.ts             # statuses, emoji set, sidebar and settings entries
├── utils/src/release.ts                 # version and paste parsing
└── i18n/src/locales/<lang>/release.json, changelog.json
```

**Structure Decision**: Extend the existing monorepo in place. The one new workspace package is `packages/changelog-widget`, because the widget runs outside Plane and is built differently. `packages/utils` gets the `vitest` script used by `packages/services`. No new Django app is added, because all core models live in `plane.db`.

## Delivery Order

Each step can be reviewed and tested alone, and stays hidden behind the rollout switch.

| Step | Contents | Stories |
|---|---|---|
| 1. Foundations | Models, switch, access rules, targeting, clean-up, settings record with defaults | - |
| 2. Assemble and write | Items, paste, notes, sections, activity, automation API, web list and editor | US1, US2 |
| 3. Review and publish | Transitions, scheduling, published version, patch path, webhook | US3, US4 |
| 4. Public changelog | Space rendering fix, pages, feed, enabling and branding the changelog | US5, part of US11 |
| 5. Images | Fetching, checks, serving, publish log | US7 |
| 6. Widget | Package, identity, audiences, unread count | US6, part of US11 |
| 7. Preview and email | Page previews, passes, subscriptions | US8, US9 |
| 8. Feedback and finish | Reactions, Intake, remaining settings, measurement, translations | US10, US11 |

Until step 5 ships, public output leaves out every linked image, so there is never a period when readers load images from other hosts. Steps 1 to 5 cover all P1 stories and safe images; the Cloud beta on 2027-03-08 needs at least these.

## Security Tests That Must Exist

These protect the requirements whose failure would expose customer data.

| Test | Protects |
|---|---|
| Keys of every public response match an allow-list, at every nesting level | FR-023, FR-062 |
| For each public endpoint and each unpublished status, the response equals that of a release that does not exist | FR-032, SC-003 |
| `release_note` text and image ids appear in no space, webhook or `api/v1` issue response | FR-016 |
| Generic asset endpoints cannot reach changelog images, and board endpoints cannot reach note images | FR-042, FR-043 |
| Pasting a hidden secret item, an unknown item and another workspace's item gives the same result | FR-009, SC-011 |
| Two simultaneous publishes, and a publish at the scheduled moment, produce one publication, one email per subscriber and one event | FR-034 |
| Image fetches to never-allowed addresses are refused directly, after redirects, through IPv6 forms, and when listed as permitted | FR-038, FR-040, SC-010 |
| The widget rejects tokens signed with the widget key, with `alg: none`, or while the stored secret cannot be decrypted | FR-056, FR-059 |
| No widget response has a credentials header or a shareable `Cache-Control`, and a session cookie changes nothing | FR-048, FR-049 |
| Broadening is detected for every kind of edit, checked against a brute-force comparison over small audience sets | FR-027, FR-029 |

## Risks

| Risk | Handling |
|---|---|
| Widget speed target from distant regions, because widget reads are not cached at the edge | Measure during the beta. Fallback in open point O2 |
| Changing Space's providers affects existing public boards | Existing routes keep the same provider order inside the new layout. Check boards and sign-in by hand before merging |
| Self-managed upgrades without `API_BASE_URL` on Space | Default in the shipped compose files. If it is missing, the page loads its content in the browser and the feed returns 503 with a clear server log message |
| Client addresses can be forged when `NUM_PROXIES` is unset | Limits per recipient and per workspace do not depend on the address. Document the setting |
| Rotating `SECRET_KEY` makes the identity secret unreadable | Identified readers fall back to public entries. Settings ask the admin to regenerate the secret |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New package for the widget, without React or propel | It runs in customers' pages and must be small and isolated | Building it in `apps/space` ties it to that app's bundle; React adds a large download to other companies' sites |
| Separate published tables next to the working copy | FR-033 needs a fixed version, and FR-029 needs edits that wait for confirmation | Reading working rows with a status filter would make every query a possible leak |
| Service layer in `utils/releases/`, unlike most existing views | Four callers share the same access and publishing rules | Repeating the rules in each view is how the app and automation API would drift apart |
