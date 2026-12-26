# Implementation Plan: Booking Replies

**Branch** `001-booking-replies` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Booking Replies](spec.md)

**Input** [Feature specification](spec.md)

## Summary

Route replies to one booking conversation per slot. Persist trusted deliveries before acknowledging them. Verify the actor independently, apply the current booking controls and project each entry separately for each reader or recipient. Keep operational metadata separate from durable history.

## Technical Context

- **Language and runtime** — Strict TypeScript 5.9.3, Node 22, Yarn 4.12 and Turbo.
- **Dependencies** — Next.js 16.4.3 App Router, React, Tailwind, NextAuth, tRPC, Zod, Prisma, Tasker, Nodemailer and proposed mailparser.
- **Storage** — PostgreSQL for routing, inbox, history, action records, quotas and effect claims.
- **Testing** — Vitest, database integration tests, captured SMTP, focused Playwright scenarios and provider trials.
- **Target** — Cal.diy web application and server workers, including self-hosted Postfix or Exim.
- **Performance and scale** — Durable acceptance within 10 seconds, 20-seat trial, 50 relayed messages per booking per UTC day, 10,000 characters per entry, 50 recent diagnostics retained within 30 days.
- **Constraints** — Four simultaneous delivery paths, three delayed retries, unchanged outbound transport, no body logging or new account requirement.

## Constitution Check

**Before research — pass.** The constitution contains unfilled template placeholders only. Apply AGENTS.md. Planning changes documentation alone. Keep future reviews under 500 changed code lines and 10 code files each. Obtain approval before schema, dependency or cross-package edits and full build or E2E runs.

**After design — pass.** No constitutional exceptions. Use narrow Prisma select projections, typed direct imports, service-level policy, ErrorWithCode with tRPC translation at the boundary, page.tsx checks plus server authorization, English translation keys and generated clients via tooling. No credentials or raw content in logs. Validate each slice with Biome, affected tests and type checks.

## Project Structure

### Documentation

- [Research](research.md)
- [Data model](data-model.md)
- [Mail contract](contracts/mail.md)
- [Application contract](contracts/application.md)
- [Validation guide](quickstart.md)

### Source code

```text
packages/prisma/schema.prisma and packages/prisma/migrations/
packages/features/bookings/replies/                 proposed domain services and tests
packages/features/bookings/lib/                     existing action and mail services
packages/features/tasker/tasks/                     ID-only worker registration
packages/emails/                                    booking payloads and relay templates
packages/trpc/server/routers/viewer/                owner, settings and admin procedures
apps/web/app/api/booking-replies/                   proposed hosted intake and verification
apps/web/app/api/cron/                              recovery and retention
apps/web/modules/bookings/                          details sheet and public booking view
apps/web/modules/settings/my-account/               general-view.tsx
apps/web/modules/event-types/components/tabs/advanced/  EventAdvancedTab.tsx
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/  admin page
packages/i18n/locales/en/common.json                user-facing strings
```

**Structure decision** — Keep repositories limited to persistence. Both the restricted local mail executable and HTTP adapters call the same feature service. Place the public read procedure next to existing public booking routes. Reuse BookingDetailsSheet and the booking/[uid] page with separate server projections.

## Delivery sequence and rollout

1. Introduce additive nullable routing fields, default-on preferences and indexed records behind a disabled instance flag. Deploy compatible readers before writers. Generate tokens in all creation paths and lazily for legacy mail.
2. Connect outgoing envelopes and inbound adapters, then routing, classification, verification and private Conversation reads (FR-001–005, 010, 016–017). Keep distribution disabled until audience tests pass.
3. Add per-recipient rendering, host posting, quota enforcement and seated projections (FR-010–014). Integrate guarded actions and compare both entry points under concurrent transitions (FR-006–009).
4. Expose settings, diagnostics and measurements (FR-015, 018–019). Split each layer into independently reviewable changes. Run [validation](quickstart.md) before enabling delivery.

Keep demo off January 25, 2027. Limit February 22 beta to Ledgerline, Northfield, Cohort Studio and Hartmann & Vogel. Review seats and payments March 15. Target April 5 v6.5 default-on for configured domains after SC-001–005 pass. Roll back via instance flag, suppress queued relays and pending actions, retain history, finish already committed normal booking effects and keep trusted intake available for neutral notices.

## Complexity Tracking

No gate violations.
