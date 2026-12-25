# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` (HEAD was detached when planning; no branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

Meeting Polls lets a Cal.diy user (the owner) put 1–100 candidate times to a group, collect Yes / If need be / No answers from people who do not need an account, and then book the winning time as one normal booking on the owner's calendar. Sign-up sheets reuse the same poll model, with capacity-limited claims that each create a normal booking.

Technical approach, from `research.md`:

- **Vertical slice** in `packages/features/meeting-polls/` (services, repositories, DI modules, DTOs, calendar-check logic). The tRPC layer and the Next.js pages stay thin.
- **Data**: four new Prisma models (`MeetingPoll`, `MeetingPollTime`, `MeetingPollParticipant`, `MeetingPollAnswer`) plus a `meeting-polls` row in `Feature`. Invitations are a field on the participant row, not a separate table.
- **Participant access** is by an unguessable poll id plus a personal token (stored as a SHA-256 hash) or a per-poll browser cookie. Visibility (Hidden / Anonymous) is enforced in the server DTO mapping, never only in the UI.
- **Booking**: finalize and sign-up claims go through the existing booking creation path, with a hidden internal event type per poll so that destination calendar, video, webhooks and emails behave as for any booking. Two additions to that path: skip the owner availability check, and force `ACCEPTED`.
- **Concurrency**: sign-up capacity and per-participant limits use conditional `UPDATE ... WHERE count < limit` inside a transaction, so the limit holds under concurrent claims without application-level locks.
- **Calendar check**: a server-side fetch of a pasted link (`ical.js` already a dependency) with redirect re-validation, 10 s / 5 MB caps, and a block on link-local and cloud-metadata addresses. Private-network addresses stay readable as FR-033 requires.
- **Background work**: auto-finalize runs as a Trigger.dev scheduled task following the Tasker pattern, with a synchronous fallback. The deadline itself is enforced at request time, so task latency only delays the booking, never the closing.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version per root `package.json` engines; Next.js 13+ App Router

**Primary Dependencies**: Next.js (`apps/web`), tRPC (`packages/trpc`), Prisma (`packages/prisma`), `@evyweb/ioctopus` DI (`packages/features/di`), Zod, `ical.js` 1.5.0 and `ics` 2.37.0 (already in `packages/lib` and `apps/web`), `ipaddr.js` 2.3.0 (already in `packages/lib`), Trigger.dev SDK (`packages/features`), Unkey rate limiter (`packages/lib/rateLimit.ts`). **No new dependencies are expected**; if the SSRF guard needs an HTTP client with a custom DNS lookup, see the gate in Constitution Check.

**Storage**: PostgreSQL via Prisma. Four new tables plus one row in `Feature`. A migration per the `data-prisma-feature-flags` rule.

**Testing**: Vitest (`TZ=UTC yarn test`, unit and `*.integration-test.ts` files), Playwright for E2E (gated by the `ready-for-e2e` label). Concurrency tests run against a real Postgres.

**Target Platform**: Self-hosted Cal.diy web app (Linux, Node server). Participant pages must work signed-out, on mobile and desktop.

**Project Type**: Web application (Next.js monorepo). Feature code in `packages/features`, API in `packages/trpc`, UI and routes in `apps/web`.

**Performance Goals**: Sign-up claim response p95 ≤ 300 ms under about 400 families claiming within two minutes (SC-005). Poll view p95 ≤ 500 ms for polls with up to 500 participants and 100 times. Calendar check bounded at 10 s (FR-031).

**Constraints**: No participant may see another participant's name or email in any response in Hidden or Anonymous mode (FR-055). Owner calendar conflicts never reach participants (FR-060). Calendar links are never stored or logged in full (FR-029, FR-073). Polls are not in API v2 (FR-070). Each claim cannot exceed the time's limit under concurrency (FR-048, SC-006). No poll data is deleted when the feature is off (FR-067).

**Scale/Scope**: Up to 50 open polls per user by default, 500 participants per poll, 100 times per poll, ~400 claims per sign-up sheet within minutes (instance limits, FR-068). Around 74 functional requirements across 9 user stories.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template** (all `[PRINCIPLE_*]` placeholders). It defines no gates. The gates below therefore come from the project rules in `CLAUDE.md` and `agents/rules/`. This is recorded as a gap in the Complexity Tracking notes.

| Gate (source) | Status | How the design satisfies it |
|---|---|---|
| No `as any` (CLAUDE.md) | PASS | Zod-validated inputs and typed DTOs throughout |
| Use `select`, never `include`; never expose `credential.key` (CLAUDE.md, data-prefer-select-over-include) | PASS | All Prisma queries in repositories use explicit `select`. No credential access is required. |
| Prisma only in repositories, no business logic in repositories (data-repository-pattern) | PASS | `PrismaMeetingPollRepository` and friends are the only Prisma users; services orchestrate |
| DI via ioctopus module/container pattern (patterns-dependency-injection) | PASS | `packages/features/meeting-polls/di/` with tokens, modules, containers |
| `packages/features` must not import `@calcom/trpc` (architecture-features-modules) | PASS | tRPC routers in `packages/trpc` call the feature services; features never import tRPC. `ErrorWithCode` is used in the feature code. |
| Non-tRPC errors use `ErrorWithCode` (quality-error-handling) | PASS | Services throw `ErrorWithCode`; `TRPCError` only in routers |
| No breaking API changes; no v2 endpoints (api-no-breaking-changes, FR-070) | PASS | Additive tRPC procedures only; no changes to existing routers' contracts |
| Repository and Service naming (quality-review-checklist) | PASS | `*Repository.ts`, `*Service.ts` |
| Translations for UI strings (CLAUDE.md) | PASS (planned) | All new strings added to `packages/i18n/locales/en/common.json` |
| Use `date-fns` or native `Date` for non-TZ logic; avoid Day.js in loops (performance-dayjs-usage) | PASS | Overlap computation uses native `Date` valueOf comparisons on sorted intervals |
| No O(n²) over participants and times (performance-avoid-quadratic) | PASS | Overlap uses sort + two-pointer sweep; tallies use a single pass into a map |
| Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md) | PASS (planned) | Poll page `page.tsx` resolves the viewer's role and passes only the DTO for that role |
| Feature flags seeded by migration (data-prisma-feature-flags) | PASS with a decision | Migration seeds `meeting-polls` with `enabled = true` (spec FR-066 wants on by default), which departs from the rule's default of `false`. See research R-9. |
| Ask before schema changes, new dependencies, multi-package changes (CLAUDE.md Boundaries) | **OPEN GATE** | This plan requires a `schema.prisma` change and touches several packages. Nobody was available to approve, so the plan is written but **implementation must not start on the schema until the owner approves**. Recorded here and in research R-10. |
| PR size: <500 lines and <10 code files per PR (CLAUDE.md) | **Planned split** | The feature is far larger than one PR. Split into the PR sequence in the Project Structure section. |
| Security review before calendar check ships (spec Assumptions) | **OPEN GATE** | The calendar check ships only after the SSRF policy in research R-5 is reviewed. It is behind a separate admin switch (FR-035) and can ship last. |

**Result**: No unjustified violations. Two open gates (schema approval, SSRF review) and one planned PR split. Gates are re-checked after Phase 1 below.

**Post-design re-check**: Data model (`data-model.md`) keeps all participant-facing DTOs behind a role-based mapper and uses hashed personal tokens. Contracts (`contracts/`) expose no owner-calendar data to participant procedures. Gates still pass. The two OPEN GATES remain open and are carried into tasks.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R-1 .. R-10
├── data-model.md            # Phase 1 output: Prisma models, state, invariants
├── quickstart.md            # Phase 1 output: how to validate the feature end to end
├── contracts/
│   ├── trpc-owner.md        # Owner-side tRPC procedures (authenticated)
│   ├── trpc-participant.md  # Participant-side procedures (poll id + token/cookie)
│   └── pages-and-email.md   # Routes, embed, and email contracts
├── checklists/
│   └── requirements.md      # Existing spec quality checklist
└── tasks.md                 # Phase 2 output (/speckit-tasks, NOT created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + MeetingPoll*, Feature seed comment (GATE: owner approval)
└── migrations/<ts>_meeting_polls/migration.sql    # tables + Feature seed row (enabled = true)

packages/features/meeting-polls/
├── di/
│   ├── tokens.ts                                  # MEETING_POLLS_DI_TOKENS
│   ├── MeetingPollRepository.module.ts
│   ├── MeetingPollService.module.ts
│   ├── MeetingPollService.container.ts
│   └── ...                                        # per-service modules
├── repositories/
│   ├── PrismaMeetingPollRepository.ts             # polls, times, owner queries
│   ├── PrismaMeetingPollParticipantRepository.ts  # rows, invites, co-organizers
│   └── PrismaMeetingPollAnswerRepository.ts       # answers and claims (conditional updates)
├── services/
│   ├── MeetingPollService.ts                      # create, edit, duplicate, delete, export
│   ├── MeetingPollAnswerService.ts                # participant save, email match, notices
│   ├── MeetingPollInviteService.ts                # invitations, co-organizers
│   ├── MeetingPollFinalizeService.ts              # group finalize via booking path
│   ├── MeetingPollClaimService.ts                 # sign-up claims and unclaims
│   ├── MeetingPollVisibilityService.ts            # role- and visibility-based DTO mapping
│   ├── MeetingPollCalendarCheckService.ts         # fetch, parse, overlap
│   └── MeetingPollAutoFinalizeService.ts          # deadline job logic
├── lib/
│   ├── calendar-fetch/                            # SSRF-guarded fetch (research R-5)
│   ├── overlap.ts                                 # sorted-interval sweep (pure, unit-tested)
│   ├── tally.ts                                   # per-time Yes/If need be/No counts (pure)
│   ├── token.ts                                   # random tokens, SHA-256 hashing
│   └── tasker/                                    # Trigger.dev Tasker pattern (research R-7)
├── dto/                                           # DTOs per role (also mirrored in packages/lib/dto if shared)
└── *.test.ts, *.integration-test.ts

packages/trpc/server/routers/viewer/meetingPolls/  # owner procedures (authenticated), thin handlers
packages/trpc/server/routers/publicViewer/meetingPolls/  # participant procedures, thin handlers

packages/features/bookings/lib/                    # two small additions to the booking path (research R-4)
packages/features/booking-audit/                   # poll id + actor metadata for claims and finalize

apps/web/app/poll/[pollId]/page.tsx                # participant and owner view (permission checks here)
apps/web/app/poll/[pollId]/layout.tsx              # NO permission checks (CLAUDE.md)
apps/web/modules/meeting-polls/                    # React views and hooks using tRPC (architecture-features-modules)
apps/web/app/api/...                               # calendar-check endpoint only if tRPC cannot stream; otherwise none

packages/emails/                                   # templates: invitation, personal link, co-organizer, finalized (+ICS), deadline reminder, answers changed
packages/embeds/                                   # existing embed mechanism reused; no new embed package
packages/i18n/locales/en/common.json               # all UI strings
packages/features/flags/config.ts                  # add "meeting-polls" to AppFlags
```

**Structure Decision**: Single vertical slice in `packages/features/meeting-polls/` with the web UI in `apps/web/modules/meeting-polls/` and routes in `apps/web/app/poll/`. This follows `architecture-vertical-slices` and `architecture-features-modules`. It does not add a new package. Overlapping concerns are reused rather than copied: bookings (`packages/features/bookings`), audit (`packages/features/booking-audit`), email (`packages/emails`), calendars (`packages/features/calendars`), embeds (`packages/embeds`), and rate limits (`packages/lib/checkRateLimitAndThrowError.ts`).

### Suggested PR sequence (each under 500 lines and 10 code files)

1. **Schema and flag**: Prisma models, migration, `AppFlags` key, `Feature` seed. Gated on owner approval.
2. **Domain core**: repositories, pure `overlap.ts` / `tally.ts` / `token.ts` with unit tests, DTOs.
3. **Owner CRUD**: create / edit / delete / duplicate / export, owner tRPC procedures, and the owner page shell.
4. **Participant answers**: answer save with email matching, personal link and cookie, visibility mapping, participant page.
5. **Invitations and co-organizers**: invite parsing (CSV / lines), invitation emails, role changes.
6. **Group finalize**: finalize dialog, booking path changes (R-4), finalized email with ICS, booking link.
7. **Sign-up sheets**: claim and unclaim with conditional updates, concurrency tests, sign-up UI.
8. **Auto-finalize**: scheduled Tasker, deadline reminder, zero-Yes path.
9. **Calendar check**: SSRF-guarded fetch, parse, overlap pre-fill. Ships last, after security review (gate).
10. **Embed, public-page link, analytics events, and feature-off behavior**.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Hidden internal event type per poll (not in the spec's data list) | FR-041 requires the normal booking path. Bookings in this codebase hang off an `EventType`, and standalone polls have none. | Calling the booking service with no event type would fork the booking path and break FR-041 and FR-065 (webhooks, destination calendar, video). |
| Four new tables instead of one JSON column | Sign-up capacity needs atomic counters, email uniqueness needs a DB constraint, and answer rows need indexes for tallies. | A JSON document cannot give the concurrency guarantee in FR-048 or the uniqueness in FR-021. |
| Outbound fetch from anonymous requests (calendar check) | Spec requires it (FR-027..FR-033). | Client-side fetch fails on CORS for most providers, so it cannot be dropped. Mitigated per R-5. |
| Constitution is an unfilled template | Nothing to check against | Gates taken from CLAUDE.md and agents/rules instead. Recommend running `/speckit-constitution` before the next feature. |
