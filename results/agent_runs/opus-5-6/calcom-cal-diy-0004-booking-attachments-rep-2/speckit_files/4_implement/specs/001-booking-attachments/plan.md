# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Attendees attach files to a booking by upload, link or reuse. Hosts attach pre-read resources to event types. Everyone entitled to a file finds it on the booking, in emails and through webhooks.

The feature is one new slice, `packages/features/booking-attachments/`, that owns storage, access decisions and background jobs. Existing booking, seat, payment, email and webhook code calls into it at defined points:

- **Storage**: immutable contents in PostgreSQL chunks (default) or private S3 objects, always served through the application.
- **Access**: one service decides every request. Seat attendees need their own seat link, and hosts must be assigned to the event type.
- **Booking**: uploads are claimed inside the transaction that creates the booking or seat.
- **Resources**: copied once, and unlocked only after confirmation and payment.
- **Links**: fetched after booking by a dedicated fetcher that connects only to addresses it has checked.

Two things must happen outside the slice first: seat identifiers must stop leaking to other people, and Stripe payment completion must be restored if paid events using Stripe are to deliver resources. Details are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js, React 18.2

**Primary Dependencies**: Next.js 16.4.3 (App Router, with Pages Router booking endpoints), tRPC, Prisma 6.16.1, zod 3.25, react-hook-form 7.43, `@evyweb/ioctopus` DI, trigger.dev 4.5 (optional at runtime). One proposed addition: `@aws-sdk/client-s3`, used only with S3 storage

**Storage**: PostgreSQL through Prisma; contents in PostgreSQL by default, or S3-compatible storage

**Testing**: Vitest 4.1 (unit and `*.integration-test.ts` against PostgreSQL), Playwright (end to end, Chrome, Firefox and WebKit for file display)

**Target Platform**: Self-hosted Node server or container; also Vercel, with lower upload limits ([R17](./research.md#r17-upload-transport-and-hosting-limits))

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: at most 1 second added to confirming (SC-008); resources visible within 10 seconds for 99% of qualifying bookings (SC-007); 95% of public provider links attached within 90 seconds (SC-009)

**Constraints**: 25 MB default file size, streamed rather than held whole in memory; imports limited to 60 seconds and 5 redirects; no setup required for default storage; changes to public APIs are additive, except for withholding seat identifiers from callers not entitled to them

**Scale/Scope**: 49 functional requirements, 8 user stories; up to 5 files per booking or seat, 5 resources per event type, 40 or more seats per session and long recurring series; beta 9 February 2027, GA 16 March 2027

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. These gates come from the repository's binding rules in `CLAUDE.md` and `agents/rules/` instead.

| Gate | Before research | After design | How the design meets it |
|---|---|---|---|
| Vertical slice, allowed dependency direction | Pass | Pass | Server logic in `packages/features`, no tRPC imports; web UI in `apps/web/modules` |
| Prisma only in repositories; services through DI; DTOs at boundaries | Pass | Pass | Repositories per aggregate; DTOs in `packages/lib/dto/`. Existing transactions receive the transaction client |
| `select` not `include`; no quadratic work | Pass | Pass | Counts and file lists are loaded in batches |
| No secrets or credential keys exposed | Pass | Pass | Links encrypted, codes and tokens hashed, logs restricted |
| No breaking API changes | Pass | Pass, with exception | Fields are additive. Withholding other people's seat identifiers is a justified security exception, see below |
| 80% coverage, including access tests | Pass | Pass | Access matrix is tested cell by cell |
| Pull requests under 500 lines and 10 files | At risk | Pass, with split | Delivery sequence below; steps that grow beyond a limit are split again |
| Ask first: dependencies, schema, multi-package changes | Needs approval | Needs approval | Nobody was available. Recorded under open items; must be approved before the affected pull requests merge |
| Translations, Biome, type checks, draft pull requests | Pass | Pass | Applied to every pull request |

**Result**: No unjustified violations. The approvals are conditions on implementation, not on this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── access-matrix.md
│   ├── booking-form.md
│   ├── http-booking-files.md
│   ├── operations.md
│   ├── trpc.md
│   └── webhooks-emails-calendar.md
├── checklists/
│   └── requirements.md
└── tasks.md              # Created later by /speckit-tasks
```

### Source Code (repository root)

New:

```text
packages/features/booking-attachments/
├── di/                        # tokens, modules, containers
├── repositories/              # attachment, blob, staged file, resource, verification,
│                              # email hold, rate limit, metric
├── services/
│   ├── BookingFileAccessService.ts      # every access decision
│   ├── BookingFileClaimService.ts       # claims and limits inside transactions
│   ├── BookingAttachmentService.ts      # add, replace, remove, move
│   ├── BookingResourceService.ts        # resources and delivery
│   ├── BookingFileReuseService.ts
│   ├── BookingLinkImportService.ts
│   ├── BookingFileEmailHoldService.ts
│   ├── BookingFilePresenter.ts          # per-recipient file lists
│   └── BookingFileRetentionService.ts
├── storage/                   # BlobStore interface, database and S3 implementations
├── lib/                       # types, file names, link rewriting, SafeLinkFetcher, tokens
└── lib/tasker/                # tasker, trigger.dev tasks, schemas

packages/lib/dto/              # booking file DTOs
packages/prisma/migrations/    # schema, flag seed, later GA enablement

apps/web/app/api/booking-files/
├── route.ts                   # list, add
├── staged/route.ts
├── resources/route.ts
├── reuse/{route.ts,code/route.ts,verify/route.ts}
└── [number]/{route.ts,retry/route.ts}
apps/web/app/api/cron/booking-attachments-retention/route.ts

apps/web/modules/booking-attachments/    # question input, Files card, host list,
                                         # Resources tab, storage panel
apps/web/playwright/booking-attachments*.e2e.ts
```

Changed:

```text
packages/prisma/{schema.prisma,zod-utils.ts}
packages/features/form-builder/
packages/features/bookings/lib/
├── getBookingResponsesSchema.ts, getUserBooking.ts, handleConfirmation.ts, handleCancelBooking.ts
├── handleNewBooking/{createBooking.ts,getBookingData.ts}
├── handleSeats/               # create, reschedule, merge, cancel
└── service/{RegularBookingService.ts,RecurringBookingService.ts}
packages/features/{webhooks,booking-audit,tasker,flags}/
packages/app-store/_utils/payments/handlePaymentSuccess.ts
packages/emails/, packages/lib/CalEventParser.ts, packages/types/Calendar.d.ts
packages/trpc/server/routers/viewer/{bookings,eventTypes,admin}/
packages/i18n/locales/en/common.json
apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts
apps/web/modules/{bookings,event-types,form-builder,users,webhooks}/
apps/web/vercel.json, turbo.json, .env.example
```

**Structure Decision**: Use the existing monorepo layout and one new feature slice. `packages/app-store` already imports booking features in `handlePaymentSuccess.ts`; the delivery hook follows that existing exception and adds no new kind of dependency.

## Delivery Sequence

Each row is one or more draft pull requests under 500 lines and 10 code files. Everything stays behind the flag.

| # | Slice | Depends on | Stories | Requirements |
|---|---|---|---|---|
| 1 | Stop seat identifiers reaching other people (web, tRPC, API v2, shared calendars) | — | US4 | FR-009 prerequisite |
| 2 | Schema, flag seed, field type schema | — | all | FR-008, FR-047 |
| 3 | Blob storage (database), settings, purge | 2 | US1 | FR-002, FR-003, FR-020, FR-048 |
| 4 | Rate limiter, staged upload | 3 | US1 | FR-004, FR-005 |
| 5 | Access service, serving, host list and remove, audit | 1, 3 | US1, US4 | FR-009 to FR-016, FR-044, FR-046 |
| 6 | Claims for bookings, recurring series and seats | 4, 5 | US1, US4 | FR-006, FR-007 |
| 7 | Question in builder and booking form | 6 | US1 | FR-001, FR-049 |
| 8 | Files card, attendee changes, bookings list | 5, 6 | US1, US2 | FR-017 to FR-019 |
| 9 | Reschedule, seat moves, merges and cancellation | 6 | US2, US4 | FR-035 |
| 10 | Resources: tab, delivery, payment and confirmation hooks | 5, 9 | US3, US4 | FR-031 to FR-034 |
| 11 | Retention, deletion paths, administrator storage | 3, 5 | US8 | FR-041 to FR-043 |
| 12 | Emails and calendars per recipient | 8 to 10 | US2, US3, US7 | FR-036, FR-037 |
| 13 | Webhooks and signed links | 5, 10 | US7 | FR-039, FR-040 |
| 14 | Link fetcher, import job, retry | 8 | US5 | FR-021 to FR-026 |
| 15 | Email hold | 12, 14 | US5, US7 | FR-038 |
| 16 | Reuse with one-time codes | 8 | US6 | FR-027 to FR-030 |
| 17 | S3 storage | 3 and dependency approval | US8 | FR-048 |
| 18 | Metrics and report | 10, 14 | — | FR-045 |
| 19 | GA: enable the flag | all | — | FR-047 |

Slices 1 to 13 give complete P1 behaviour, plus retention, administration and webhooks. Slice 1 must be live before the flag is enabled for anyone. Slices 11 and 12 must also land before beta, because files need a deletion path and resources must be linked in email. Slices 14 to 18 are P2 but in scope for the release.

## Key Risks

| Risk | Mitigation |
|---|---|
| Files exposed between strangers on a seated event | Slice 1 first; one access service; per-recipient copies; tests for every matrix cell |
| Regressions in the booking, seat and payment paths | Small hooks, existing suites run on each slice, flag-off tests showing unchanged behaviour |
| Link import used to reach internal systems | Address checked and pinned on every hop; tests with rebinding and redirects. Private networks remain reachable on self-hosted instances, as the spec requires |
| Provider link formats change | Small rewriting rules, scheduled check with real links, clear failure message |
| Emails rebuilt from the database differ from direct ones | Comparison tests; only bookings with links use that path |
| Database and backup growth with built-in storage | Limits, retention, instance total and S3 option |

## Open Items for Maintainers

None blocks task generation. Each has a working assumption.

1. **Stripe**: both Stripe webhook routes return 404 here, so Stripe payments and card holds never complete and their resources stay locked. Decide whether to restore that handling before beta. The spec's paid scenario can be tested only with another provider until then.
2. **Spec decisions D1–D11** still need confirmation from Marta K. and Joaquín R. This plan assumes they stand.
3. **Administrator impersonation**: an impersonating administrator can see a non-seated booking's uid and could open its link in another browser, where nothing identifies them. This falls short of SC-005. Closing it means hiding booking links while impersonating or changing how they grant access. Kestrel should be told if it is accepted.
4. **Approvals**: the Prisma schema changes, `@aws-sdk/client-s3`, and changes across several packages.
5. **API v2**: callers who are not entitled to them stop receiving other attendees' `seatUid`. Integrators need notice. Bookings through API v2 also cannot satisfy a required Attachments question.
6. **Vercel hosting**: the 25 MB default exceeds its request limit, so such operators must lower `BOOKING_FILES_MAX_MB`.
7. **Self-hosted schedules**: operators must run the daily retention route and the minute task route, or files will not be deleted on time.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| API v2 stops returning some optional `seatUid` values without a new version | The value lets its holder cancel, move and now read a stranger's seat files | Keeping it in the old version leaves the leak open |
| Two job runners (trigger.dev and internal) | The repository supports both, and trigger.dev is optional | Inline fallback would hold bookings for up to 60 seconds; trigger.dev alone would need setup |
| Separate limiter and one-time codes | FR-005, FR-026 and FR-029 must hold on every instance | The existing limiter does nothing without an external service; existing codes are reusable and not tied to a booking |
| Separate link fetcher | Checks must apply to the address actually contacted | The existing check resolves separately from the request and allows loopback when self-hosted |
| Shared blobs with purge tracking | Recurring series and resources would otherwise multiply storage | A physical copy per booking is simpler, but stores a 25 MB file once per occurrence |
| Several new tables | Each has a different lifetime or is written concurrently | JSON on `Booking` cannot enforce unique numbers, single claims or limits |
