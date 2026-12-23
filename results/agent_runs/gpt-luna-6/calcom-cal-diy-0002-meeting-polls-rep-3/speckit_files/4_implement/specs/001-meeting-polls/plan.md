# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

Add unlisted group polls and capacity-limited sign-up sheets to Cal.diy. Put domain rules and persistence behind a `packages/features/meeting-polls` service boundary, expose web operations through a dedicated tRPC router, and build owner and participant experiences in `apps/web/modules/meeting-polls`. Add poll and response records to Prisma, and associate poll-created bookings with their poll so the regular booking lifecycle remains visible in booking history and webhooks. Reuse existing booking, cancellation, email, calendar, embed, and Tasker patterns wherever they support the poll-specific invariants. The feature does not add a standalone developer API.

## Technical Context

**Language/Version**: TypeScript with strict project settings; Node.js runtime follows the web app deployment (the root manifest does not pin a Node major)

**Primary Dependencies**: Next.js App Router, React, tRPC, Zod, Prisma, existing booking/email/calendar services, Tasker, and existing `ical.js` dependency

**Storage**: PostgreSQL through Prisma; new normalized poll domain tables and nullable poll-origin relation on Booking

**Testing**: Vitest for service, repository, router, and component coverage; Playwright for participant, owner, and embed journeys

**Target Platform**: Cal.diy web app and same-origin public poll embed, deployed as SaaS or self-hosted

**Project Type**: TypeScript monorepo web application

**Performance Goals**: Meet SC-006: at a 400-family / two-minute surge, at least 95% of successful sign-up claim confirmations complete within 300 ms. Capacity and participant-limit invariants must remain correct under concurrent claims.

**Constraints**: Polls are unlisted; public data is filtered by access and visibility on the server. Personal links are bearer credentials and are stored hashed. Signup claims bypass organizer availability but still use normal booking side effects and cancellation. Calendar URLs and response bodies are never persisted; requests have strict timeout, redirect, and byte limits and SSRF protections. Use no new dependency unless later implementation demonstrates a gap in existing packages.

**Scale/Scope**: 50 open polls per user, 500 participants per poll, 3–10 proposed times per poll, capacity 1–50 per sign-up time, and 1–10 claims per participant. Scope spans Prisma, feature services, tRPC, web UI/routes, email and background jobs, booking history/webhooks, admin settings, and translations; implementation should be divided into reviewable PRs under repository size limits.

## Constitution Check

The file `.specify/memory/constitution.md` is an uncustomized Spec Kit template, not a ratified project constitution. No formal constitution gates can be evaluated from it. The repository's `AGENTS.md` and `agents/rules/` guidance is therefore used as the applicable engineering baseline:

- **Architecture**: Pass. Domain rules and repositories stay in the feature package; web UI and tRPC-specific hooks stay in the web app; the router is an adapter.
- **Data safety**: Pass. Use Prisma `select`, normalized-email uniqueness, hashed bearer tokens, and explicit server-side response filtering. Booking and capacity transitions are transactional/idempotent where possible.
- **Booking integration**: Pass with an explicit design constraint. Poll booking creation must enter the existing booking lifecycle for calendar, video, notification, cancellation, and webhook effects; do not create bookings by bypassing those effects with a raw Prisma insert.
- **Security and privacy**: Pass. Treat poll links as unlisted rather than secret-free; guard personal links, invite-only access, visibility modes, CSV export, and calendar URL fetching at every server boundary.
- **Schema and migration**: Required. This design adds Prisma models and Booking provenance. Follow the repository migration and generated-client workflow during implementation.
- **Scope**: The release is broader than one repository-sized PR. Split delivery by dependency layer while preserving this feature's contracts; this plan itself does not create tasks or implementation code.

No justified constitution exceptions are recorded because no project constitution has been ratified and the design follows the available repository rules.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── poll-web-contract.md
└── tasks.md              # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # Poll entities and Booking provenance
└── migrations/                           # Feature flag, settings and poll schema

packages/features/meeting-polls/
├── repositories/                         # Prisma-backed poll persistence
├── services/                             # Access, responses, claims, finalization
├── calendar/                             # Transient calendar compare adapter
├── emails/                               # Poll invitation/reminder orchestration
└── types.ts

packages/trpc/server/routers/viewer/meetingPolls/
├── _router.ts
├── *.schema.ts
└── *.handler.ts                          # Thin authenticated/public adapters

apps/web/modules/meeting-polls/
├── components/
├── hooks/
└── views/

apps/web/app/
├── (use-page-wrapper)/(main-nav)/meeting-polls/  # Owner management
├── (booking-page-wrapper)/polls/[uid]/           # Public participant page
└── (booking-page-wrapper)/polls/[uid]/embed/     # Embedded view

packages/features/tasker/tasks/meetingPolls/       # Deadline and reminder work
packages/emails/templates/                         # Poll-specific email templates
packages/i18n/locales/en/common.json               # English UI strings
```

**Structure Decision**: Follow the repository's vertical-slice split: framework-neutral rules and persistence in `packages/features/meeting-polls`, web-specific screens in `apps/web/modules/meeting-polls`, and thin tRPC handlers under the viewer router. Reuse the booking feature's supported creation and cancellation paths, the existing embed route conventions, and Tasker's scheduled work. Add no API v2 module because a separate developer-facing poll API is explicitly out of scope.

### Post-design Constitution Re-evaluation

The same repository rules still pass after design. The added schema/migration is required by the uniqueness, capacity, provenance, and settings requirements; no added package dependency is needed. Public and embed routes share server-filtered DTOs, participant tokens are treated as secrets, and all poll booking/cancellation effects remain routed through booking services. The release still exceeds the repository's single-PR size guidance, so implementation should be split into dependency-ordered PRs. The placeholder constitution provides no further ratified gates.

## Complexity Tracking

No constitution violations. The size of the requested release is handled through the repository's normal dependency-ordered PR splitting guidance.
