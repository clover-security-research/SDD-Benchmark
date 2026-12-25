# Implementation Plan: Meeting Polls

**Branch** `001-meeting-polls` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Meeting Polls](spec.md)

**Input** `specs/001-meeting-polls/spec.md`

## Summary

Build a web polling feature around a shared participant matrix and two booking decisions. Groups choose one meeting manually or at deadline. Sheets create one accepted booking per successful reservation. Keep authorization, deadlines and capacity in a poll service. Commit each booking decision with its poll changes and deliver calendar and notification effects asynchronously.

## Technical Context

- **Language and platform** — Strict TypeScript 5.9.3, Node 22, Yarn 4.12/Turbo, Next.js 16.4.3 App Router and React 18.2 on desktop, mobile and embedded web.
- **Dependencies** — NextAuth, tRPC, Zod, Tailwind, shared UI, next-i18next, qrcode, ical.js, existing calendar and booking services. No new dependencies planned.
- **Storage** — PostgreSQL via Prisma 6.16.1, additive migration, unique constraints and short transactions.
- **Testing** — Vitest, real PostgreSQL race tests, targeted Playwright journeys, timed load and beta trials in [quickstart](quickstart.md).
- **Performance and scale** — 400 families in two minutes, p95 below 300 ms through acceptance/refusal. Default 50 open polls per owner, 500 participants per poll, typically 3–10 proposals. Batch roster reads, aggregate counts in SQL and load private conflicts separately.
- **Constraints** — Calendar checks bounded to 10 seconds and 5 MB. No public search, payments, API v2, recurring polls, ranked voting, automatic matching or collective/round-robin scheduling.

## Constitution Check

Before Phase 0, pass. The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md and the feature requirements. Planning changes only Spec Kit documents.

After Phase 1, pass. Design uses narrow Prisma selects, no credential keys in responses, service-owned policy, direct source and type imports, page-level authorization and translated UI. Implementation requires schema and multi-package approval under AGENTS.md. Split code reviews below 500 changed lines and 10 code files each. Obtain approval for full build or E2E suites. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/polls.md
└── quickstart.md
```

### Source Code (repository root)

```text
apps/web/
  app/(use-page-wrapper)/(main-nav)/bookings/polls/
  app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/
  app/(booking-page-wrapper)/poll/[pollUid]/{page.tsx,embed/page.tsx}
  app/api/cron/meeting-polls/route.ts
  modules/polls/
  modules/users/views/users-public-view.tsx
  playwright/meeting-polls.e2e.ts
packages/
  prisma/{schema.prisma,migrations/}
  features/{polls,flags,bookings,booking-audit,calendars}/
  trpc/server/routers/viewer/{_router.tsx,polls/}
  lib/
  emails/templates/
  i18n/locales/en/common.json
```

**Structure decision.** Keep poll rules and transaction orchestration in packages/features/polls, persistence in focused repositories and web rendering in modules/polls. Register thin public, authenticated and admin procedures with the existing viewer router. Share the server projection with WithEmbedSSR. See [research](research.md), [model](data-model.md) and [contracts](contracts/polls.md).

## Integration sequence

1. **Foundation and administration (FR-17, FR-20).** Migrate first. Register meeting-polls in packages/features/flags/config.ts and insert enabled on fresh install and v6.6 upgrade without resetting explicit false. Enforce live global settings on every entry point including workers. Add Admin → Polls settings and test cascades.
2. **Authoring and responses (FR-01–10).** Add Bookings → Polls and personal event editor entry. Copy editable details and questions, warn about waived payment. Reuse owner weekly availability with dashed selectable conflicts and browser-zone switching. Deliver sharing, QR, invitations, proof exchange, manager controls, CSV, card and embed through the same policy. Localize all strings including “If need be”.
3. **Booking and scheduling (FR-11–14, FR-18).** Extract transaction-aware booking persistence and cancellation reconciliation before enabling either mode. Link accepted results in Bookings. Extend BookingAuditTaskerProducerService and getWebhookPayloadForBooking.ts plus cancellation payload mapping. Schedule authenticated minute sweeps for reminders and deadlines. Lease due work in batches, retry transient failures with backoff and reconcile uncertain deliveries before resend. Alert on exhausted retries.
4. **Comparison (FR-15–16).** Isolate bounded calendar transport and parsing in packages/lib. Connect suggestions to unsaved group drafts. Configure Graz only after administrator approval of its actual host and addresses.
5. **Measurement and release (FR-19).** Record outcome, latency and counts for create, finalize, claim and compare, plus calendar hostname, HTTP status and bytes when available. Exclude URLs, proofs, bodies and personal data. Aggregate UTC weekly creations, fraction from event types, median finalizedAt minus createdAt, distinct checking respondents divided by respondents and peak successful claims per minute. Use poll-scoped pseudonymous draft IDs to correlate checks with saves. Measure duplicate people by consented sample review, separately counting prevented collisions. Validate with Westbrook, Graz, Harbourside and Brightwater for 2027-04-05 beta and v6.6 on 2027-05-10. Disable globally on regressions, preserve bookings and data, then reconcile overdue work on re-enable.
