# Implementation Plan: Account Move

**Branch** `001-account-move` (Spec Kit identifier, detached checkout) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Build one server-side import pipeline for Settings, signup, admin batches and From Cal.com. Native exports are owner-scoped snapshots. Validate into private staging, preview deterministic decisions, then publish each confirmed stage atomically in a background worker. Retain enough history to resume safely without replaying booking side effects.

## Technical Context

- **Language and dependencies** — TypeScript 5.9.3, Yarn 4.12.0, Node, Next.js 16.4.3 App Router, React, tRPC, Zod, NextAuth, Prisma, Tasker and Node crypto. Proposed streaming ZIP dependency subject to approval.
- **Storage** — PostgreSQL for state, mappings and encrypted temporary chunks. Publish sanitized images to destination-owned storage.
- **Testing** — Vitest, PostgreSQL integration tests and targeted Playwright flows on hosted and self-hosted web deployments.
- **Scale and constraints** — 31+ independent batch entries, bounded worker concurrency, 200 MB default input, seven-day exports and 30-day import retention. No continuous sync or public move management endpoints.
- **Performance** — Target over half of exports ready within one minute and 90% of supported beta moves completed unaided within ten minutes. Measure queue delay separately from stage execution.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains unratified placeholders only. Apply AGENTS.md. Planning touches documentation only. Obtain approval before implementation changes spanning packages, schema or dependencies and before full builds or E2E suites.

**After design — pass.** Use explicit Prisma selects, direct type imports, service-owned policy, ErrorWithCode mapped to TRPCError in routers, page-level authorization and English translations. No credential.key queries or generated-file edits. Split implementation into reviewable changes below 500 changed code lines and ten code files each. No constitutional exceptions.

## Project Structure

### Documentation

[Research](research.md) records Phase 0 decisions. Phase 1 defines the [data model](data-model.md), [archive and web contracts](contracts/account-move.md) and [validation guide](quickstart.md).

### Source code

| Repository location | Planned responsibility |
|---|---|
| packages/prisma/schema.prisma and packages/prisma/migrations/ | Add move records, uniqueness constraints, leases and expiry indexes |
| packages/features/account-move/ | New schemas, repositories, export selectors, conversion, preview, stage services and colocated tests |
| packages/features/flags/config.ts and packages/features/tasker/tasks/ | Instance flag, job registration and cleanup |
| packages/lib/ssrfProtection.ts and packages/features/credentials/services/CredentialDataService.ts | Reuse network checks and protected provider adapters |
| packages/trpc/server/routers/ and apps/web/app/api/ | Authenticated control procedures, scoped signup operations, binary transfer and conversion |
| apps/web/app/(use-page-wrapper)/settings/ and apps/web/modules/signup-view.tsx | My account → Move account and Import, Admin → Features, Users → Import accounts and Account moves, signup invitation below form |
| apps/web/app/api/auth/signup/ and packages/i18n/locales/en/common.json | Share hosted and self-hosted registration policy and localize all UI |
| apps/web/playwright/ | Cross-instance acceptance coverage |

## Implementation sequence

1. **Lifecycle and export (FR-001–004, 020).** Seed account-move off for beta on 2027-02-22. Change the unset default to on for v6.5 on 2027-04-05, preserving explicit overrides. Enforce at server entry, download and worker stage boundaries. Pause disabled work while deletion and cleanup continue. Read personal records only, excluding team and delegated visibility. Select bookings by userId and startTime at or after export time minus 24 UTC calendar months with no upper bound. Traverse answers and references only through these bookings. Never mutate source data.
2. **Intake and decisions (FR-005–009, 015).** Implement bounded transport, archive validation and read-only reconciliation first. Feed all entry paths through the same proposal service. Isolate batch rows. Reuse signup handlers' policy and verification checks. Bind authorization to the reviewed revision.
3. **Publication (FR-010–014).** Stage expensive reads outside transactions. Claim a fenced lease and serialize by target. Recompute conflicts under serializable isolation before each commit. On uniqueness races roll back and compare again, returning changed decisions for review. Commit set-based writes, mappings, counters and checkpoint together. Follow [domain order](data-model.md) with separate schedules, event types and apps transactions. For signup make account creation the profile commit. Use direct persistence without booking workflows, calendar writes, SMS, attendee mail or webhook dispatch. Test Google, Outlook, CalDAV, Zoom and Stripe under destination protection. Publish image pointers only after local copies exist and reap unreferenced staging.
4. **Recovery and rollout (FR-016–019).** Poll durable reports, retry individual entries and expire artifacts independently of flag state. Reconcile abandoned leases and pending outbox work via cron. Instrument export creation, readiness and downloads, import path, stage durations, median confirmation-to-completion time and retry share (imports retried / imports started). Use short-lived pseudonymous cohort IDs to correlate native connected movers with reconnects over 14 days and same-domain booking lookups with misses over 30 days. Keep a keyed UID digest cohort independent of live booking rows to count missing records. Separate Cal.com. Exclude answers, secrets and full links. Gate rollout on [acceptance checks](quickstart.md). Disable the flag to halt new work without undoing committed stages.

## Complexity Tracking

No gate violations. Storage costs and provider compatibility require beta measurement.
