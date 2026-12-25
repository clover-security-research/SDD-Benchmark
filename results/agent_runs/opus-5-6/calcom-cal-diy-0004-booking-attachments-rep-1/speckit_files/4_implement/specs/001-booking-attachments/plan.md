# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Attendees attach files to a booking by upload, link or reuse. Hosts attach pre-read resources to event types. Everyone finds the files on the booking, limited to what they may see.

The approach:

- A new slice, `packages/features/booking-attachments`, owns storage, access, claims, imports and retention. All surfaces use its one access service.
- Files are immutable content in 4 MiB chunks, in Postgres by default or S3. Copies share content instead of duplicating it.
- Files are claimed in the same transaction that creates the booking or seat.
- Link imports, delayed emails and calendar refreshes run as leased background jobs. The booking response never waits for them.
- Everything is behind the `booking-attachments` flag and ships as small PRs.

Decisions and alternatives are in [research.md](./research.md).

### Needs attention before or during the build

1. **Stripe payments can't complete in this repository.** The Stripe webhook always returns 404, so resources on Stripe-paid events would stay withheld. The PM should confirm Brightline's payment provider ([research §13](./research.md#13-stripe-payments-dont-complete-in-this-edition)).
2. **Seat links leak today.** The booking page and bookings list send every seat's private reference to other attendees. This must be fixed before the flag is turned on for anyone ([research §11](./research.md#11-seat-links-are-currently-exposed)).
3. **OneDrive and Box imports may miss SC-008.** Anonymous download is unreliable for some links. Test real links before building the link UI ([research §16](./research.md#16-share-link-conversion)).
4. **Approvals are needed** under `CLAUDE.md`: schema changes, changes across several packages, and E2E runs. No new dependency is planned.

**Status after implementation (T001, still open)**: no maintainer approval was obtained, and the PM hasn't said which payment provider Brightline uses. The code, including the schema changes and migrations, was written in the working tree at the requester's instruction and isn't committed. Nothing should be merged until maintainers approve the schema and the multi-package changes. The E2E tests were written but not run, because that also needs approval.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js, React 18

**Primary Dependencies**: Next.js 16 (App Router, with some Pages API routes), tRPC, Prisma, Zod, `@evyweb/ioctopus` for DI, NextAuth, Tailwind and `@calcom/ui`. Already present and reused: `ipaddr.js`, `@vercel/functions`. No additions

**Storage**: PostgreSQL through Prisma (metadata, and content by default); optional S3-compatible object storage for content

**Testing**: Vitest for unit and `*.integration-test.ts`, Playwright for E2E, run with `TZ=UTC`

**Target Platform**: Self-hosted Node.js or Docker, and Vercel; current Chrome, Firefox and Safari

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Confirmation within 1 second of the same booking without attachments (SC-005); 95% of emails for bookings with links within 2 minutes (SC-009); 95% import success for public links (SC-008)

**Constraints**:
- 25 MB default file limit, with request parts of at most 4 MiB.
- Imports stop at 60 seconds and emails wait at most 90 seconds.
- Rate limits and address checks work without external services.
- File bytes are never written inside the booking transaction.
- PRs stay under 500 lines and 10 code files.

**Scale/Scope**: Up to 5 files per booking or seat and 5 resources per event type; sessions of about 40 seats; 46 requirements; beta 9 Feb 2027, GA 16 Mar 2027

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the blank template, so no principles have been ratified. The binding rules in `CLAUDE.md` and `agents/rules/` are used as gates instead.

| Gate | Before research | After design |
|---|---|---|
| Vertical slice; package import directions respected | Pass | Pass: slice in `packages/features`; tRPC hooks and UI in `apps/web/modules` |
| Prisma only in repositories; `select`, never `include` | Pass | Pass: transactions are handed to repositories |
| DI containers; `ErrorWithCode` outside tRPC; no `as any` | Pass | Pass |
| DTOs at boundaries, in `packages/lib/dto` | Pass | Pass: four DTOs, none exposing storage ids or links |
| No breaking API changes | Pass | Pass: API v2 shows the question as its existing `unknown` type; webhook field is additive |
| Permission checks in `page.tsx` or the server, not layouts | Pass | Pass: every route and handler calls the access service |
| No secrets exposed or logged | Pass | Pass: links encrypted, references hashed, jobs carry ids only |
| No O(n²) work on lists | Pass | Pass: bookings list counts come from one grouped query |
| Translations for all UI text; 80%+ coverage; type check first | Pass | Pass: part of every PR below |
| Generated files not edited by hand | Pass | Pass |
| PR size limits | Pass with splitting | Pass: see [Delivery](#delivery) |
| Ask first: schema, multi-package changes, E2E | Approval needed | Approval needed; not yet given |

**Result**: No unjustified violations. Implementation must not start on schema or shared packages until maintainers approve them. Design choices that add weight are in [Complexity Tracking](#complexity-tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── spec.md
├── plan.md                        # This file
├── research.md                    # Decisions and alternatives
├── data-model.md                  # Tables, states, rules, DTOs
├── quickstart.md                  # Validation guide
├── contracts/
│   ├── http-api.md                # /api/booking-files routes
│   ├── booking-submission.md      # Question type and booking payload
│   ├── trpc-api.md                # Host, event type and admin operations
│   ├── notifications.md           # Webhooks, emails, calendars
│   └── operator-settings.md       # Environment variables
├── checklists/requirements.md
└── tasks.md                       # Created later by /speckit-tasks
```

### Source Code (repository root)

New code:

```text
packages/features/booking-attachments/
├── di/                            # tokens, modules, containers
├── lib/                           # acceptedTypes, fileName, shareLinks, addressPolicy, constants
├── repositories/                  # Prisma*Repository, one per table group
├── services/
│   ├── BookingAttachmentAccessService.ts
│   ├── BookingAttachmentClaimService.ts      # Claims, resource copies, moves
│   ├── BookingAttachmentService.ts           # List, add, replace, remove, retry
│   ├── BookingAttachmentReuseService.ts
│   ├── BookingAttachmentImportService.ts
│   ├── BookingAttachmentJobService.ts        # Leases, delayed emails, refreshes
│   ├── BookingAttachmentPresenterService.ts  # Email, calendar and webhook lists
│   ├── BookingAttachmentRetentionService.ts
│   ├── EventTypeResourceService.ts
│   ├── StagedUploadService.ts
│   └── BookingFileRateLimitService.ts
└── storage/                       # FileChunkStore, DbChunkStore, S3ChunkStore, awsSignature

packages/lib/dto/BookingAttachmentDto.ts

apps/web/app/api/booking-files/
├── route.ts                       # List, add
├── staged/route.ts
├── reuse/{route.ts,code/route.ts,verify/route.ts}
├── resources/[id]/route.ts
└── [file]/{route.ts,retry/route.ts}
apps/web/app/api/cron/booking-files/route.ts

apps/web/modules/booking-attachments/
├── components/                    # AttachmentsField, FilesCard, HostFilesList, ReuseDialog, StorageSection
└── hooks/                         # useStagedUpload, useBookingFiles

packages/trpc/server/routers/viewer/bookings/attachments/   # list, remove
packages/trpc/server/routers/viewer/eventTypes/resources/   # list, add, remove
packages/emails/                                            # files block, reuse code email
apps/web/playwright/booking-attachments.e2e.ts
```

Existing code that changes:

```text
packages/prisma/{schema.prisma,zod-utils.ts,migrations/}
packages/features/form-builder/                 # New field type
packages/features/bookings/lib/
├── service/{RegularBookingService,RecurringBookingService}.ts
├── handleNewBooking/createBooking.ts
├── handleSeats/{create,reschedule,cancel}/
├── handleConfirmation.ts, handleCancelBooking.ts, getUserBooking.ts
└── tasker/BookingEmailAndSmsTaskService.ts
packages/app-store/_utils/payments/handlePaymentSuccess.ts
packages/features/webhooks/lib/                 # Trigger, platform flag, attachments
packages/features/booking-audit/lib/            # Four actions
packages/features/flags/config.ts
packages/lib/CalEventParser.ts, packages/types/Calendar.d.ts
packages/emails/email-manager.ts
packages/trpc/server/routers/viewer/{bookings,eventTypes,users}/
apps/web/pages/api/book/{event,recurring-event}.ts
apps/web/modules/{form-builder,bookings,event-types,users,webhooks}/
apps/web/{next.config.ts,vercel.json}, .env.example, turbo.json
packages/i18n/locales/en/common.json
```

**Structure Decision**: One vertical slice in `packages/features/booking-attachments` holds all rules. Existing booking, payment, email, calendar and webhook code calls it at a few named points and holds no attachment logic. The rules say `packages/app-store` mustn't import from `packages/features`, but `handlePaymentSuccess.ts` already does so for booking services. The payment gate follows that existing exception and adds it nowhere else.

## Integration points

| Where | Change |
|---|---|
| Web booking routes | Mark the request as able to handle attachments |
| `RegularBookingService`, start | Take entries out of `responses`; validate |
| `createBooking` transaction | Claim, add links, copy resources, move on reschedule; first seat created here |
| `addSeatToBooking` transaction | Same, for a joining seat |
| `RecurringBookingService` | One claim key per series; clean up afterwards |
| Seat reschedule and combine | Move that seat's files, keep the reference, record aliases |
| `handleCancelBooking` | Mark a self-cancelled last seat |
| `handlePaymentSuccess` | Clear `awaitingPayment` for the booking or paying seat |
| Email call sites, `handleConfirmation` | Per-recipient lists; delay while links are pending |
| Webhook senders | Add `attachments` per subscriber; strip `sharedFiles` |
| `getUserBooking`, `bookings/get.handler` | Return only the viewer's own seat reference |

## Delivery

Each row is one or more draft PRs within the size limits, each with tests. Nothing is visible until the flag is on.

| Phase | PRs, in order | Covers |
|---|---|---|
| **A. Foundations** | 1. Seat reference exposure fix (useful alone) · 2. Schema: files, staging, attachments · 3. Schema: gates, jobs, aliases, enums, flag · 4. Accepted types, names, DTOs · 5. Content storage (DB) · 6. S3 store · 7. Rate limiter · 8. Access service | FR-004, 005, 008, 010–015, 045 |
| **B. Upload and booking** (US1) | 9. Staged upload route · 10. Question type and settings · 11. Upload field on the booking form · 12. Extraction and validation · 13. Claim in booking transaction · 14. First and joining seats · 15. Recurring series | FR-001–003, 006, 007, 009 |
| **C. Viewing and changing** (US2–4) | 16. Open and download route · 17. List, add, replace, remove routes · 18. Files card · 19. Host tRPC, details sheet, list count · 20. Audit actions · 21. Moves on reschedule, non-seated · 22. Moves on reschedule, seated | FR-012–023, 039, 043 |
| **D. Retention and storage admin** (US9) | 23. Sweep and cron route · 24. Storage section | FR-040–042 |
| **E. Resources** (US5) | 25. Resource operations · 26. Resources tab · 27. Payment gate · 28. Copy and release | FR-032–034 |
| **F. Links** (US6) | 29. Address policy and fetcher · 30. Share-link conversion · 31. Jobs and import service · 32. Link UI and retry | FR-024–029 |
| **G. Notifications** (US8) | 33. Email lists · 34. Delayed emails · 35. Calendar lines and refresh · 36. Webhook payloads · 37. New trigger | FR-035–038 |
| **H. Reuse and reporting** (US7) | 38. Codes and proof · 39. Reuse route and dialog · 40. Metrics and admin query | FR-030, 031, 044 |
| **I. Release** | 41. E2E suite and access matrix · 42. Enable by default at GA | SC-004–010, FR-045 |

FR-046 (translations) and test coverage apply to every PR.

**For beta**: Phases A to E plus email lists (33) are the smallest safe set. They deliver both core requests with deletion and administration in place, and FR-034 needs resources linked in emails. Until Phase F ships, "Allow links" stays hidden and off. The rest can follow in parallel, except that delayed emails (34) and calendar refresh (35) need the job runner (31). That is about 29 PRs before 9 February, a demanding schedule, so the team should confirm the beta scope early.

## Test strategy

| Area | How it is tested |
|---|---|
| FR-012 | One table-driven suite: every role against every operation on routes, tRPC, emails, calendars and webhooks |
| FR-013 | Seat 1's page, API responses, emails and calendar searched for any seat 2 data |
| Claims and limits | Integration tests with parallel requests: double claim, limit races, rollback, replace during import, sweep during reuse |
| Address policy | IPv4 and IPv6 ranges, embedded addresses, changing DNS answers, redirects, metadata, allowed hosts |
| File responses | Hostile file set, exact headers, checksums for each accepted type |
| Reschedule | Each path in research §14, including old links |
| Leaks | Payload snapshots for all webhook triggers; log capture for links and references |
| Existing behaviour | Current booking, seat, payment, webhook and email suites pass unchanged with the flag off |

## Remaining risks

| Risk | Response |
|---|---|
| Moving first-seat creation changes a critical path | Its own PR, with seat and payment suites run before and after |
| Anonymous uploads fill the database | Rate limits, 24-hour expiry and event type backstop; still possible within the limits, so operators should watch storage |
| An impersonating administrator can see a booking link and open it in another browser | Can't be blocked while the link is the credential. Tell Kestrel, along with the spec's note on database access |
| Webhook URLs let their holder change files before the start | Follows from the spec's link model; stated in webhook settings |
| No scheduled job on self-hosted installs | Expired files are refused anyway; operator notes make the cron a requirement |
| Fernwood's retention answer, due 15 Jan 2027 | Periods are constants in one file |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Own job table beside `Task` | Needs leases, early release of delayed emails and repeat jobs per booking | `Task` has no lease, blocks repeats through its unique index and logs payloads |
| Own rate limiter beside `rateLimit.ts` | FR-008 requires limits on every install | The existing one does nothing without an external key |
| Own fetcher beside `ssrfProtection.ts` | FR-025 requires private addresses blocked on self-hosted, and a pinned connection | The existing check skips both; tightening it would break self-hosted webhooks |
| Own access service beside `BookingAccessService` | FR-012 is narrower | The existing one admits any user on team events |
| Payment gate in `handlePaymentSuccess` imports from `packages/features` | Payment completion must release resources | Every provider already goes through this file, which already imports booking services |
| Direct audit writes | FR-043 requires every change recorded | The producer drops records without an organization |
| Chunked upload protocol | 25 MB files must work on Vercel | A single request exceeds its body limit |
| Two alias tables | FR-039: old links must keep working after seat moves | Reusing references alone fails when a duplicate seat is deleted or resources differ |
