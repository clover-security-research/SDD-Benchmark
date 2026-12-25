# Implementation Plan: Meeting Polls

**Feature** `001-meeting-polls` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [feature specification](spec.md)

## Summary

Build two scheduling flows on the existing Cal.diy booking lifecycle. A group poll collects answers and produces one manager-confirmed or deadline-selected booking. A sign-up sheet produces one independent booking per successful claim. Both use the same poll identity, access checks, owner calendar, activity history and participant-facing views.

## Technical Context

| Area | Implementation choice |
|---|---|
| Language and runtime | TypeScript 5.9.3 in the Yarn 4.12.0/Turbo monorepo. Next.js 16.4.3 App Router and React 18.2.0 for desktop, mobile and iframe surfaces. |
| Interfaces | tRPC web routers with Zod schemas, NextAuth sessions, poll-scoped guest credentials, existing Cal UI components, Tailwind and English translation keys. |
| Persistence | PostgreSQL and Prisma 6.16.1. Short transactions own capacity, quotas, lifecycle and durable booking receipts. Indexed lookups cover share, owner list, source card and due deadlines. |
| Dependencies | Use the installed QR and iCalendar libraries, booking/cancellation services, calendar providers, email, Tasker, booking audit and webhooks. |
| Test stack | Vitest unit and PostgreSQL integration suites plus targeted Playwright flows. Run Biome and repository type checks on implementation slices. |
| Measured constraints | 400 families in two minutes, confirmed claim or refusal p95 under 300 ms, zero overbooking. Calendar checks have a shared 10 s/5 MB budget. Defaults of 50 open polls per owner and 500 participants per poll. |
| Delivery scope | Web, public poll interface and embed. Beta target 2027-04-05 with the four partners, v6.6 GA target 2027-05-10. |

## Constitution Check

**Before research — pass.** The checked-in constitution contains unratified template placeholders. Its examples impose no gates. Apply the repository's engineering rules and the feature acceptance criteria. Planning changes only feature documents. The implementation needs a cross-package review and Prisma schema approval before application edits under the repository guide.

**After design — pass.** Each surface has a server-side authority, typed input and an explicit data projection. Prisma queries use narrow selects. Page-level permissions complement procedure checks. Services own policy and use ErrorWithCode, with TRPCError at the router boundary. Direct source imports, type-only imports and translated UI strings apply to all slices. Additive migrations, installed dependencies and focused tests fit the existing stack. Split implementation into dependent draft PRs below the repository's 500-line and 10-code-file limits, subdividing the slices below as needed.

## Project Structure

| Repository location | Responsibility |
|---|---|
| specs/001-meeting-polls/ | [Research decisions](research.md), [data model](data-model.md), [web and tRPC contracts](contracts/web.md), [validation guide](quickstart.md). |
| packages/prisma/ | Schema, additive SQL migrations, referential actions, lock-supporting indexes, flag seed and booking idempotency extension. |
| packages/features/meeting-polls/ (new) | Explicit Prisma selects and persistence in repositories. Services for credentials, projection, votes, claims, scheduling and calendar checks. |
| packages/features/bookings/, packages/features/booking-audit/, packages/features/webhooks/, packages/emails/ | Shared booking lifecycle, participant-specific confirmations, calendar delivery, actor attribution and metadata. |
| packages/features/tasker/, packages/features/flags/ | Deadline/reminder and delivery work, global feature registration and suspension. |
| packages/trpc/server/routers/ | Public participant and verified delegate operations, authenticated owner operations and admin policy mutations. |
| apps/web/app/, apps/web/modules/, packages/embeds/embed-core/ | Static Bookings → Polls entry, event-type menu/card, editor and management panel, /poll/[pollUid], its embed child, and admin settings. |
| packages/i18n/locales/en/common.json, apps/web/playwright/ | Localized copy and end-to-end scenarios. Colocate unit/integration tests with domain and booking services. |

## Integration sequence

1. **Persistence and administration (FR-016).** Migrate the new tables and constraints. Seed the feature enabled on fresh installs and upgrades using an insert that preserves an existing administrator choice. Gate backend entry points, jobs and navigation from the same deployment policy. Disabling preserves records and ongoing delivery for already committed bookings.
2. **Creation and voter identity (FR-001–006).** Build owner listing, snapshot-based editor and sharing. Seed an invited row only after quota admission. An unknown person can cast an initial group vote on an open poll. Returning to an existing row requires proof. Rate-limit mailbox challenges by address and requester, expire pending changes, and atomically bind the verified normalized email. A new sheet guest can verify before claim submission so mailbox latency is outside the measured claim transaction.
3. **Management and privacy (FR-007–009, FR-019).** Use participant/co-organizer/signed-in-owner capabilities and enforce them at each read and write. Render the public grid and manager preview from identical projection rules. Add CSV, duplication, invitations, manager edits, delegation and owner-only deletion. Keep private overlaps on a manager-only request.
4. **Booking and scheduling (FR-012–014, FR-017).** First factor the ordinary booking persistence and post-commit delivery seams with regression coverage. Apply constrained server-side overrides only after poll authorization. Supply booking fields and collect missing required responses before confirmation. On auto-finalization use validated responses saved with votes, with the owner as host even if no voters selected. Reuse the owner destination and normal conference generation. Start the deadline reminder 24 hours before expiry or once on creation for shorter windows. Tag jobs with the deadline revision, cancel superseded jobs, reconcile overdue open polls and use receipts to prevent repeat reminders. Keep irreversible calendar/email work outside the database transaction. Exercise ambiguous delivery failures and both booking key variants before enabling capacity above one.
5. **Calendar checks and discovery (FR-010–011, FR-015).** Share the bounded fetch/parser and projection contracts across standalone and embed. Limit connected calendar selection to credentials owned by the viewer. Keep diagnostic previews local to the requesting view. Apply explicit publication and live eligibility in the source card query.
6. **Operations and release (FR-018, SC-001–006).** Emit create, finalize, claim and check outcomes with elapsed time and low-cardinality failure categories. For calendar checks record only approved diagnostic fields (host, HTTP status when present, bytes, latency and outcome). Count weekly creations, creations from event type divided by creations, median finalizedAt minus createdAt, distinct participating rows checking a calendar divided by participating rows, and maximum committed claims in a minute. Attribute pre-save checks using poll-scoped ephemeral identity reconciled at save. Keep contact data and personal credentials out of metrics. Use organizer-confirmed duplicates per sampled poll for SC-002, including distinct addresses. Use the quickstart to collect latency, privacy and walkthrough evidence before GA.

## Validation and rollout

Verify ordinary accepted bookings alongside overlapping poll claims, concurrent manual/automatic finalization, cancellation failures and replay after a lost response. Compare raw participant payloads across the three views and after demotion. Test installation and upgrade defaults and preservation of explicit admin choices. Use the global switch for rollback while keeping committed bookings deliverable. Record measured beta results separately from the design targets.
