# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

A principal invites another user on the same instance to run their calendar at one of three levels. The assistant works from a combined inbox, by acting as the principal, or from chat and digest links.

Three choices carry most of the design:

- **The assistant never becomes the principal.** Their sign-in token is unchanged. A separate cookie remembers whom they are acting as, and the delegation is checked in the database on every request.
- **Refused by default.** In acting-as mode, a procedure or route works only if it has been assigned a level. Code that nobody reviewed behaves as signed out.
- **One path for booking actions.** The inbox, acting-as mode and links all go through one service, which checks access, calls the existing booking handlers as the principal and records the assistant.

The existing code needs repairs first. Booking history is currently never written for users without an organization, and several booking handlers use the signed-in person as the organizer. See [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict)

**Primary Dependencies**: Next.js 16.4.3, React 18.2, tRPC 11 beta, NextAuth 4.24, Prisma 6.16, Zod, `ipaddr.js`, `@evyweb/ioctopus`, React Email templates. No new dependencies.

**Storage**: PostgreSQL through Prisma. Eight new tables, three nullable columns on `BookingAudit`, one trigger.

**Testing**: Vitest for unit and integration tests, Playwright for end-to-end tests

**Target Platform**: Self-hosted Node.js servers and Vercel; current desktop and mobile browsers

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Inbox list visible within 2 seconds for 14 principals (SC-003). 95% of chat notifications delivered within 1 minute (SC-011).

**Constraints**: Access changes apply from the next request. No external service may be required. Chat delivery must not delay or fail a booking. The public API does not change.

**Scale/Scope**: 73 functional requirements. Defaults allow 10 assistants per principal; the largest known partner has one assistant for 14 principals.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the blank template, so it sets no gates. The repository's own rules in `CLAUDE.md` and `agents/rules/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Prisma only in repositories; `select`, not `include` | Pass | Pass. New code follows it. Existing handlers that use Prisma directly are edited in place, not rewritten |
| Services and repositories use dependency injection | Pass | Pass |
| `packages/features` does not import tRPC or the web app | Pass | **Exception**, see Complexity Tracking |
| tRPC hooks and pages in `apps/web`; permission checks in `page.tsx` | Pass | Pass. Layouts only show the banner |
| `ErrorWithCode` outside tRPC, `TRPCError` inside it | Pass | Pass |
| DTOs at boundaries; `credential.key` never returned | Pass | Pass. Delegated outputs are built from allowed fields |
| No breaking API changes | Pass | Pass. API v2 is untouched and webhook payloads are unchanged |
| At least 80% test coverage for new code | Pass | Pass, planned in each increment |
| PRs under 500 lines and 10 files | At risk | Pass if delivered in the increments below |
| UI text in `packages/i18n/locales/en/common.json` | Pass | Pass |
| Ask first: schema changes, several packages | Needs approval | Needs approval. Nobody was available to ask, so reviewers should confirm before increment 1 merges |

There are no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── access-policy.md
│   ├── trpc-assistant-access.md
│   ├── http-routes.md
│   └── chat-delivery.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # New models, BookingAudit columns
├── zod-utils.ts                          # showInNotifications
└── migrations/                           # Tables, partial indexes, trigger, feature seed

packages/features/assistant-access/       # New vertical slice
├── di/                                   # Tokens, modules, containers
├── lib/                                  # Levels, cookie, token and code helpers, text safety
├── repositories/                         # Delegation, settings, links, deliveries, limits, claims
├── services/
│   ├── AssistantAuthorizationService.ts  # The only place that decides access
│   ├── RequestIdentityService.ts
│   ├── AssistantInvitationService.ts
│   ├── AssistantDelegationService.ts
│   ├── AssistantInboxService.ts
│   ├── AssistantCalendarViewService.ts
│   ├── AssistantActivityService.ts
│   ├── AssistantNotificationService.ts
│   ├── AssistantResponseLinkService.ts
│   ├── AssistantDigestService.ts
│   └── AssistantMetricsService.ts
└── outbound/                             # HTTP client and one formatter per chat product

packages/features/
├── auth/lib/                             # getServerSession, next-auth-options, session utils
├── booking-audit/                        # Assistant context, direct write, display
├── bookings/lib/                         # Scoping, claims, attribution, notification hooks
├── flags/                                # New flag, uncached read
└── tasker/tasks/                         # assistantNotificationDelivery

packages/trpc/server/
├── trpc.ts                               # Typed metadata
├── middlewares/sessionMiddleware.ts      # Identity and default-deny check
└── routers/viewer/
    ├── assistantAccess/                  # New router
    ├── bookings/
    │   └── AssistantBookingActionService.ts
    └── travelSchedules/                  # New update procedure

packages/emails/                          # Invitation, joined, removed, left and digest emails;
                                          # attribution line in attendee emails
packages/lib/dto/                         # DTOs
packages/lib/outboundAddressPolicy.ts     # Address rules; ipaddr.js is a dependency of this package
packages/i18n/locales/en/common.json

apps/web/
├── proxy.ts                              # Navigation redirects in acting-as mode
├── pages/api/trpc/assistantAccess/
├── app/api/assistant/                    # act-as, ended, respond
├── app/api/cron/assistant-digest/
├── app/assistant/                        # Join and respond pages, without the app shell
├── app/(use-page-wrapper)/(main-nav)/assistant-inbox/
├── app/(use-page-wrapper)/(main-nav)/availability/   # Holidays, travel, out-of-office
├── app/(use-page-wrapper)/settings/      # Assistants, and admin Assistant Access
├── modules/assistant-access/             # Views, hooks, banner, identity provider
└── playwright/assistant-access/

apps/docs/content/                        # Admin guide
```

**Structure Decision**: One vertical slice in `packages/features/assistant-access` owns the rules. The tRPC and web layers call it. Existing booking, audit and email code is changed only where the feature meets it.

## How a request is decided

1. `RequestIdentityService` reads the sign-in token and the acting-as cookie.
2. In acting-as mode it loads the delegation, both accounts, settings and feature flag, uncached.
3. If access has ended, the request is refused. It does not continue as the assistant.
4. The tRPC middleware checks the page's identity header, the procedure's assigned level and the effective level.
5. The handler receives the principal as `ctx.user` with `role: USER`, and the assistant as `ctx.assistantAccess`.
6. The service checks that each referenced record belongs to the principal.

The inbox uses steps 2, 3 and 6 without a cookie, taking the delegation from the booking's organizer. Response links do the same, starting from the link.

## Existing booking handlers

| Action | Change needed |
|---|---|
| Confirm, decline | Claim before side effects; require a pending booking for delegated calls; limit a series to its organizer; pass attribution |
| Request reschedule | Build the organizer from the booking, not from the signed-in user |
| Cancel | Set `cancelledBy` on the server; limit a series to its organizer; pass the principal for host, seat and fee rules |
| Reschedule | Pass the principal's ID so the owner's confirmation rules apply; check the event type; set `rescheduledBy` on the server |
| Add guests | Call as the principal, so attending the booking gives no access |
| Change location | Use the principal's calendar and conferencing credentials |
| Mark no-show | Check access before marking the host or attendees |

Each change first gets a test that fixes today's behaviour for the principal.

## Delivery increments

Each increment is a stack of small PRs behind the disabled feature flag. Pure repairs come first and are useful on their own.

| # | Increment | Stories | Requirements |
|---|---|---|---|
| 1 | Schema, feature flag, settings, authorization service, attempt limits | Base | FR-014 to FR-016, FR-039, FR-070 to FR-072 |
| 2 | Repairs to booking handlers, booking history, attribution in emails | Base | FR-017, FR-018, FR-024, FR-063 to FR-065 |
| 3 | Invitations, join codes, assistant settings, ending access | 1, 3 | FR-001 to FR-013, FR-037, FR-038, FR-040 to FR-042 |
| 4 | Inbox and existing Reschedule and Cancel pages | 2 | FR-021 to FR-026, FR-062 |
| 5 | Identity resolver, default-deny policy, cookie, banner, pages | 4 | FR-019, FR-020, FR-027 to FR-036 |
| 6 | Outbound client, chat preferences, notifications, response links | 5 | FR-045 to FR-055, FR-057 to FR-061 |
| 7 | Daily digest | 5 | FR-056 |
| 8 | Activity list and Calendar tab | 6, 7 | FR-043, FR-044, FR-066 |
| 9 | Admin page, metrics, admin guide, full security test pass | 8 | FR-067 to FR-069, FR-071, FR-073 |

Rules for the order:

- Increments 1 and 2 block everything else.
- Masking for `availability.user` and the troubleshooter ships in increment 5, because acting-as mode would otherwise expose event titles.
- The security log events of FR-067 and the text rules of FR-068 are added with each increment. Increment 9 checks them as a whole.
- Admin settings can be set through tRPC from increment 1; increment 9 adds the page. Partners testing internal chat need that page or a temporary admin step before then.
- The flag must not be enabled for beta partners until increments 1 to 6 are merged and the access-policy tests pass.
- Each PR that changes the schema has one consolidated migration, merged before the code that uses it, followed by `yarn prisma generate`. Increment 1 adds only the tables it needs; later increments add their own.

## Testing approach

| Area | Test |
|---|---|
| Access policy | Generated tests call every procedure at every level, plus an inventory test that fails on an unassigned or newly assigned procedure |
| Session callers | Inventory of `getServerSession` and `getToken` callers, with the reviewed list checked in |
| Ending access | For each way access can end, repeat every delegated route in an already open session |
| Record ownership | For each input ID, substitute one from another principal and from the assistant |
| Concurrency | Two people accepting one invitation, confirming one booking, and guessing codes in parallel |
| Calendar privacy | A distinctive event title must not appear in any response body, at any level |
| Outbound requests | Embedded IPv4 forms, changing DNS answers, redirects to forbidden destinations, approved internal hosts |
| Link previews | Fetch each link with GET and HEAD, and in a browser with scripts; the booking stays pending |
| Chat text | Formatting, links and mentions for each product |
| Logs | Capture output during a full run and search for tokens, codes, addresses and answers |
| Attribution | Forged `cancelledBy`, `rescheduledBy` and session updates have no effect |
| Digest | Daylight-saving changes, half-hour zones, repeated cron runs |
| Regression | The principal's own booking, availability and troubleshooter behaviour is unchanged |

SC-009 also needs a manual check in the six real chat products. SC-001, SC-002, SC-004 and SC-012 are measured with beta partners.

## Risks

| Risk | Response |
|---|---|
| The inventory tests miss a route that identifies people another way | `getServerSession` returns `null` by default, and the API v2 token never carries the principal |
| Handler repairs change behaviour for principals | Tests of current behaviour come first; repairs ship as separate PRs |
| Self-hosted instances do not run the cron routes | The first chat attempt does not need cron. The guide covers setup, and the admin page shows the last digest run |
| Checking each delegated request in the database adds load | Lookups use primary keys or indexed columns and run only for delegated requests |
| A forwarded invitation link admits the wrong person | Accepted by the spec; the principal is emailed and can remove them |
| Instance-wide code limit can be used to block code entry | Accepted by the spec; links keep working |

## Confirm at design review

1. The spec's table of decisions that narrow the PRD.
2. Full-level assistants can edit an event type's redirect address, which can keep forwarding booking details after they leave (research D16).
3. Public chat addresses must use HTTPS; plain HTTP works only for approved internal servers (research D12).
4. In acting-as mode, bookings the principal only attends are hidden, because access comes from the organizer (FR-017).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `AssistantBookingActionService` sits in `packages/trpc`, not `packages/features` | It calls the confirm, reschedule, guest and location handlers, which live in `packages/trpc`. Features may not import tRPC | Moving all four handlers would be a large refactor of critical code. Copying them would let behaviour drift from FR-024. Authorization stays in the features package |
| Second outbound safety check beside `ssrfProtection.ts` | The existing one accepts any address on self-hosted installs and does not fix the address used | Tightening it would break webhooks to internal servers on existing installs |
| Database trigger for locked accounts | Accounts are locked from several places, and unlocking must not restore access | Calls at each place would miss future ones |
| Separate claim table for confirm and decline | Emails and calendar events are created before the booking status changes | A status check alone lets two people both send emails |
