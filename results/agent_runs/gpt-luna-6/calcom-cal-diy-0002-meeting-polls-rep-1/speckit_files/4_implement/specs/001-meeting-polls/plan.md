# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

Add unlisted group polls and sign-up sheets to Cal.diy, including unauthenticated participant responses, invited-only access, visibility controls, organizer and co-organizer workflows, calendar prefill, and standard booking creation/cancellation. Implement the domain in a `packages/features/meeting-polls` module, expose app-facing operations through internal tRPC routers, and render owner, participant, and embed experiences in the existing Next.js application. Persist poll state in PostgreSQL through Prisma. Reuse Cal.diy's booking and cancellation services for all resulting bookings, with transactional capacity reservation and idempotent finalization to prevent duplicate bookings and over-capacity claims.

## Technical Context

**Language/Version**: TypeScript 5.9, Node.js runtime used by the existing web app

**Primary Dependencies**: Next.js App Router, React, tRPC, Zod, Prisma 6.16, PostgreSQL, existing Cal.diy booking, email, calendar, feature-flag, and embed packages; no new dependency planned

**Storage**: PostgreSQL via Prisma; poll, time, participant, answer, invitation, claim, activity, and instance-policy records

**Testing**: Vitest unit/integration tests and Playwright web/embed end-to-end tests

**Target Platform**: Cal.diy self-hosted and hosted web application, public poll pages, and existing embed experience

**Project Type**: Yarn/Turbo TypeScript monorepo web application

**Performance Goals**: Meet SC-006: at least 95% of successful sign-up claims confirmed within 300 ms under the stated 400-family/two-minute launch profile. Keep the capacity reservation critical section short and measure the end-to-end booking path under contention.

**Constraints**: One response row per poll and normalized email; never exceed slot capacity or per-participant claim limits; exactly one booking per successful claim and at most one booking per finalized group poll; participant views never disclose other participants' email addresses; never persist participant-supplied calendar URLs; public pages remain unlisted; preserve standard booking side effects; calendar fetching must be guarded against SSRF, redirects, oversized content, and timeouts.

**Scale/Scope**: Two poll types; 3–10 proposed times per poll; sign-up capacity 1–50 per time and 1–10 claims per participant; administrator-configured open-poll and participant limits; initial launch contention profile of 400 families arriving within two minutes. UI and service changes span the feature, Prisma, tRPC, web, email, i18n, and embed layers.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified project principles or gates. Apply the repository's supplied Cal.diy Development Guide: use type-safe TypeScript and Zod inputs, Prisma `select` projections, keep business logic in feature services, use existing booking services for booking side effects, protect organizer procedures with ownership checks, keep participant-facing data minimized, add UI strings to English translations, and follow the existing Next.js/tRPC and Biome conventions.

**Gate result**: PASS against applicable repository guidance. Schema and multiple-package work are necessary consequences of the requested persistence, booking, administration, UI, notifications, and embed requirements; this plan does not perform those changes. There are no constitution-defined exceptions to record.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── app-contract.md
└── tasks.md              # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # Poll models, enums, constraints
└── migrations/                           # Meeting Polls migration and defaults
packages/features/meeting-polls/
├── services/                             # Poll lifecycle, access, claims, finalization
├── repositories/                         # Persistence queries with select projections
├── calendar/                             # Ephemeral calendar fetch/parse/check service
└── lib/                                   # Domain schemas, visibility, normalization
packages/trpc/server/routers/viewer/meetingPolls/
├── _router.ts
├── *.schema.ts
└── *.handler.ts                          # Authenticated organizer procedures
packages/trpc/server/routers/publicViewer/meetingPolls/
├── _router.ts
├── *.schema.ts
└── *.handler.ts                          # Token-scoped participant procedures; mount under viewer.public
apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/
├── page.tsx
└── [pollId]/                              # Owner management and creation UI
apps/web/app/(booking-page-wrapper)/meeting-poll/
├── [slug]/                                # Public participant experience
└── [slug]/embed/                          # Embedded participant experience
packages/emails/src/templates/             # Poll invitation and lifecycle templates
packages/emails/templates/                 # Typed poll email senders
packages/i18n/locales/en/common.json       # New English UI strings
apps/web/playwright/meeting-polls.e2e.ts    # End-to-end owner/participant/embed flows
```

**Structure Decision**: Use an independent `packages/features/meeting-polls` domain module and integrate it through the existing tRPC routers and Next.js route groups. Keep persistence models in `packages/prisma`; route handlers should validate and delegate, while services own lifecycle and transactional rules. Use existing booking, calendar, email, admin, localization, and embed components instead of introducing a parallel application stack. Procedure and page names above are intended locations; implementation may align exact filenames with neighboring modules.

## Complexity Tracking

No constitution gate is violated. The feature's schema and cross-package integration are required by its explicit capabilities and are recorded as normal implementation scope rather than exceptions.
