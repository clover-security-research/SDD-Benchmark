# Tasks: Assistant Access

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/assistant-access.md) and [quickstart](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] marks independent work within the indicated batch. Story numbers follow spec.md. Model citations use the exact record and descriptive field names from the table, expanding grouped fields into individual references. New filenames are proposed. Write the mandatory scenario checks before their implementations and run them at each checkpoint.

## Phase 1: Setup

- [ ] T001 Prepare the disposable database, immutable Yarn install, SMTP capture, controlled HTTPS receiver and clock from specs/001-assistant-access/quickstart.md using .env.example. Obtain schema and cross-package approvals before implementation.
- [ ] T002 Build reusable admin, alias, assistant, 14-owner and unrelated booking fixtures with clock and capture helpers in packages/features/assistant-access/testing/fixtures.ts.

## Phase 2: Foundational prerequisites

- [ ] T003 Define the nine records, relationships, retention rules and indexes in packages/prisma/schema.prisma following the field references below.
  - [data-model.md](data-model.md) — `Instance policy.Singleton`, `Instance policy.maximum level`, `Instance policy.capacity`, `Instance policy.approved internal origins`, `Instance policy.approved internal address ranges`, `Instance policy.revision`
  - [data-model.md](data-model.md) — `Feature.enabled`
  - [data-model.md](data-model.md) — `Invitation.ID`, `Invitation.principal`, `Invitation.normalized delivery email`, `Invitation.label`, `Invitation.level`, `Invitation.createdAt`, `Invitation.expiresAt`, `Invitation.generation`, `Invitation.token digest`, `Invitation.code digest`, `Invitation.encrypted code`, `Invitation.state`, `Invitation.acceptedGrantId`
  - [data-model.md](data-model.md) — `Grant.ID`, `Grant.principal`, `Grant.assistant`, `Grant.invitation`, `Grant.requested level`, `Grant.label`, `Grant.startedAt`, `Grant.lastActivityAt`, `Grant.endedAt`, `Grant.endReason`, `Grant.revision`
  - [data-model.md](data-model.md) — `Preferences.grant`, `Preferences.encrypted destination`, `Preferences.provider configuration`, `Preferences.digest enabled`, `Preferences.request`, `Preferences.cancel`, `Preferences.reschedule`, `Preferences.revision`, `Preferences.digest watermark`, `Preferences.last local digest date`
  - [data-model.md](data-model.md) — `Activity.operation ID`, `Activity.booking UID`, `Activity.successor UID`, `Activity.owner ID`, `Activity.assistant ID`, `Activity.owner display snapshot`, `Activity.assistant display snapshot`, `Activity.grant ID`, `Activity.mode`, `Activity.actor`, `Activity.channel`, `Activity.operation`, `Activity.timestamp`
  - [data-model.md](data-model.md) — `Booking event.operation`, `Booking event.kind`, `Booking event.booking UID`, `Booking event.owner`, `Booking event.request revision`, `Booking event.occurredAt`, `Booking event.notification-safe event snapshot`
  - [data-model.md](data-model.md) — `Delivery.event`, `Delivery.digest window`, `Delivery.grant`, `Delivery.channel`, `Delivery.preference revision`, `Delivery.firstDueAt`, `Delivery.nextAttemptAt`, `Delivery.attempts`, `Delivery.lease`, `Delivery.status`, `Delivery.elapsedMs`, `Delivery.assistant`, `Delivery.local date`, `Delivery.per-grant windows`
  - [data-model.md](data-model.md) — `Link.secret digest`, `Link.grant`, `Link.booking UID`, `Link.request revision`, `Link.action`, `Link.channel`, `Link.expiry`, `Link.consumedAt`
  - [data-model.md](data-model.md) — `Operational event.Timestamp`, `Operational event.kind`, `Operational event.pseudonymous party references`, `Operational event.method`, `Operational event.channel`, `Operational event.outcome`, `Operational event.duration`, `Operational event.status`
- [ ] T004 Generate and inspect packages/prisma/migrations/20261224000100_assistant_access/migration.sql for additive DDL, partial uniqueness, distinct parties, booking owner/status/start/id index, policy seed and disabled global flag. Deploy locally and regenerate Prisma.
- [ ] T005 [P] Implement transaction-aware narrow selects, ordered policy/user/grant/resource locking and serialization retries before effects in packages/features/assistant-access/repository.ts.
- [ ] T006 [P] Implement allowlisted pseudonymous lifecycle, switch and attempt telemetry with redacted tracing in packages/features/assistant-access/operations.ts.
- [ ] T007 [P] Capture request creation and first confirmation across all origins before baseline collection in packages/features/assistant-access/confirmationMetrics.ts and wire into booking writers including packages/trpc/server/routers/viewer/bookings/confirm.handler.ts.
- [ ] T008 Implement live global flag, account eligibility, grant, effective level, operation allowlist, ownership and revision checks in packages/features/assistant-access/authorize.ts. Bind NextAuth viewer separately from owner and reject missing or stale scope across reads, writes and dispatch.
- [ ] T009 Register strict scoped procedures in packages/trpc/server/routers/viewer/assistantAccess/_router.ts and packages/trpc/server/routers/viewer/_router.tsx. Map ErrorWithCode to contract tRPC errors and keep ordinary procedures self-only.
- [ ] T010 Implement transactional outbox enqueue, operation deduplication, lease recovery and post-commit dispatch in packages/features/assistant-access/outbox.ts and packages/features/tasker/tasks/assistantAccess.ts.
- [ ] T011 Connect authenticated invalidation broadcasts to committed policy and grant changes in apps/web/app/api/assistant-access/events/route.ts and apps/web/modules/assistant-access/useScope.ts. Partition cache by viewer/grant/mode, cancel and purge on change or denial, revalidate on focus/reconnect and prevent stale form retargeting.

**Checkpoint** — All stories require live authorization, durable effects and invalidation. Keep rollout off.

## Phase 3: US6 — Govern the instance (P1)

**Goal and independent test** — Start disabled, reject ordinary administration, enable globally and enforce one Bookings slot against seeded reservations and grants.

- [ ] T012 [P] [US6] Cover absent flag, admin isolation, stale policy, capacity and ceiling reductions and disable/resume in packages/features/assistant-access/policy.integration.test.ts.
- [ ] T013 [P] [US6] Register the operational flag in packages/features/flags/config.ts and suppress individual/team overrides in UI and server via apps/web/modules/feature-flags/AssistantAccessPolicy.tsx and packages/trpc/server/routers/viewer/admin/toggleFeatureFlag.procedure.ts.
- [ ] T014 [US6] Implement serialized reservation counting, level limits, trusted destinations and policy revisions in packages/features/assistant-access/policy.ts. Preserve existing grants on cap reduction. On disable invalidate links, suppress queued work and reset digest boundaries for fresh events on resume.
- [ ] T015 [US6] Connect admin-only toggle and policy read/update to packages/trpc/server/routers/viewer/admin/toggleFeatureFlag.handler.ts and packages/trpc/server/routers/viewer/assistantAccess/_router.ts.
- [ ] T016 [US6] Guard and render limits and trusted destination controls in apps/web/app/(use-page-wrapper)/settings/admin/assistant-access/page.tsx alongside the existing Features switch.

## Phase 4: US1 — Invite and join (P1, first usable MVP)

**Goal and independent test** — Join once through alias signup and once by replacement code. Verify actual identity mail and reject reused credentials.

- [ ] T017 [P] [US1] Race link and code against resend, cancellation and expiry in packages/features/assistant-access/invitation.integration.test.ts. Assert one activation and notice, capacity consistency, self/duplicate denial and generic throttled failures.
- [ ] T018 [P] [US1] Build instance-sender invitation and activation templates with actual accepting identity and level in packages/emails/templates/assistantInvitation.ts.
- [ ] T019 [US1] Implement random fragments, keyed uniform code lookup, encrypted display via packages/lib/crypto.ts, collision retry, expiry cleanup and fail-closed shared account/source/instance budgets per contract in packages/features/assistant-access/credentials.ts.
- [ ] T020 [US1] Implement mine, invite, resend, cancel and accept in packages/features/assistant-access/invitations.ts. Lock and recheck generation, parties, pair and policy, rotate without extending expiry, clear closed credentials and atomically exchange reservation for grant, preferences and mail. Record method and outcome.
- [ ] T021 [US1] Expose owner-only lists, codes and invitation commands plus signed-in acceptance independent of email match in packages/trpc/server/routers/viewer/assistantAccess/_router.ts.
- [ ] T022 [P] [US1] Strip the fragment, exchange via same-origin POST for a generation-bound short-lived HttpOnly continuation and restore explicit acceptance after login/signup in apps/web/app/assistant/join/page.tsx and apps/web/app/assistant/join/exchange/route.ts.
- [ ] T023 [P] [US1] Build guarded invitation form, limit explanations, pending and active lists with contract fields, resend/cancel and Join with a code in apps/web/app/(use-page-wrapper)/settings/assistants/page.tsx.
- [ ] T024 [US1] Exercise both return paths and captured mail using apps/web/playwright/assistant-access.e2e.ts before exposing join in a disposable instance.

## Phase 5: US3 — Control access and review activity (P1)

**Goal and independent test** — Use a seeded booking change and open scoped write to verify immediate downgrade, terminal removal and retained history. Repeat with real editors and links after US4 and US5.

- [ ] T025 [P] [US3] Cover both account directions, concurrent edits, leave, removal, lock/unlock, deletion, stale sessions and former-assistant history at the retention boundary in packages/features/assistant-access/lifecycle.integration.test.ts.
- [ ] T026 [P] [US3] Implement immutable signed-in and recipient/channel attribution, owner-only trailing activity cursor and last activity updates in packages/features/assistant-access/activity.ts. Exclude personal operations.
- [ ] T027 [US3] Implement revision-checked label/level edits, removal, leave and terminal account cleanup in packages/features/assistant-access/grants.ts. Cancel issued invitations on lock/delete, invalidate sessions, links and deliveries and queue removal mail only for removal.
- [ ] T028 [US3] Cover bypassing lock/delete writers with transactional lifecycle triggers in packages/prisma/migrations/20261224000200_assistant_lifecycle/migration.sql and preserve historical snapshots.
- [ ] T029 [P] [US3] Merge delegated history with assistant name, role and represented principal in packages/features/booking-audit/lib/service/BookingHistoryViewerService.ts without duplicating ordinary audit rows.
- [ ] T030 [P] [US3] Add termination-authorized removal mail and attendee credit for both signed-in modes and unattributed shared clicks in packages/emails/templates/assistantAttribution.ts and integrate with booking mail dispatch.
- [ ] T031 [US3] Expose updateGrant, remove, People I assist, leave and activity in packages/trpc/server/routers/viewer/assistantAccess/_router.ts and add controls and paged history to apps/web/app/(use-page-wrapper)/settings/assistants/page.tsx.

## Phase 6: US2 — Work across calendars (P1)

**Goal and independent test** — Resolve 14 owners' requests without switching. Exclude personal and unrelated rows and inspect filtered week responses for private data.

- [ ] T032 [P] [US2] Test combined filters, stable paging, cancellation boundaries, every action, stale races and private interval projection in packages/features/assistant-access/inbox.integration.test.ts.
- [ ] T033 [P] [US2] Implement one joined live-grant query with principal-local half-open filters, cancellation occurrence and start/ID cursor in packages/features/assistant-access/inbox.ts. Reject stale selections and verify indexed plans at pilot scale.
- [ ] T034 [P] [US2] Project timezone and free/busy intervals before serialization for all delegated calendar reads in packages/features/assistant-access/week.ts including nested provider results.
- [ ] T035 [US2] Extract organizer decision logic from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts into packages/features/assistant-access/bookingTransition.ts. Route organizer, API, existing links and delegates through one conditional transaction for booking, sibling invalidation, attribution, metrics and effects.
- [ ] T036 [US2] Implement scoped detail, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, location and no-show adapters in packages/features/assistant-access/bookingActions.ts using organizer validators, operation IDs and T035 transaction semantics.
- [ ] T037 [US2] Expose inbox, week, detail and applicable actions in packages/trpc/server/routers/viewer/assistantAccess/_router.ts with live owner checks before pagination or mutation.
- [ ] T038 [P] [US2] Add active-only navigation and guarded apps/web/app/(use-page-wrapper)/(main-nav)/assistant/page.tsx with all owners and Needs action defaults, Today, Upcoming, recent cancellations, multi-select, range, reset, owner avatars and inline organizer forms.
- [ ] T039 [P] [US2] Wire each principal's Calendar tab to the reusable Troubleshooter week view at every level in apps/web/modules/troubleshooter/AssistantWeek.tsx.
- [ ] T040 [US2] Integrate the week tab and verify all 14 decisions, zero switches, privacy and loss of last navigation in apps/web/playwright/assistant-access.e2e.ts.

## Phase 7: US4 — Act as a principal (P2)

**Goal and independent test** — With three levels, change an override, event duration, buffer and conflict selection only where permitted. Switch back to unchanged personal state.

- [ ] T041 [P] [US4] Exercise the cumulative matrix, nested reads, exports, denied routes and cross-tab downgrade during editing in apps/web/playwright/assistant-access.e2e.ts.
- [ ] T042 [P] [US4] Implement tab-local active principal selection, coloured persistent owner/level banner, Switch back and switch telemetry in apps/web/modules/shell/user-dropdown/UserDropdown.tsx and apps/web/modules/assistant-access/ActingBanner.tsx. Mount in the shared shell.
- [ ] T043 [US4] Implement scoped page guards and navigation allowlist in apps/web/modules/assistant-access/actingScope.ts. Apply in each affected page.tsx, hide delegation and excluded sections, redirect to scoped Upcoming or neutral access-ended on lost grant.
- [ ] T044 [P] [US4] Bind existing Bookings pages, forms and nested queries to explicit acting scope and principal actor attribution in apps/web/modules/assistant-access/useActingBookings.ts.
- [ ] T045 [P] [US4] Connect existing schedule, override, holiday, travel and out-of-office pages to scoped operations in packages/trpc/server/routers/viewer/assistantAccess/availability.ts and apps/web/modules/assistant-access/useActingAvailability.ts.
- [ ] T046 [P] [US4] Connect individual event create/edit/hide/reorder and existing conflict calendar selection to Full-only operations in packages/trpc/server/routers/viewer/assistantAccess/calendar.ts and apps/web/modules/assistant-access/useActingCalendar.ts.
- [ ] T047 [US4] Register scoped operations in packages/trpc/server/routers/viewer/assistantAccess/_router.ts and verify stale saves fail and excluded pages redirect using apps/web/playwright/assistant-access.e2e.ts.

## Phase 8: US5 — Respond from chat and email (P2)

**Goal and independent test** — Compare internal Mattermost and digest-only grants, inspect a redirected sample, race anonymous decisions and verify one local morning summary across zones.

- [ ] T048 [P] [US5] Test seven provider payloads, approved and blocked redirects, masked samples, shared endpoints, retry stops and daylight changes in packages/features/assistant-access/delivery.integration.test.ts.
- [ ] T049 [P] [US5] Race anonymous opposite actions against organizer confirmation and revocation in packages/features/assistant-access/decision.integration.test.ts. Assert inert GET, one history row, correct channel credit and one set of effects.
- [ ] T050 [US5] Capture canonical request, cancellation and reschedule events from every booking origin in packages/features/assistant-access/events.ts within booking transactions. Snapshot only contract-approved fields and enqueue per eligible grant even for matching destinations.
- [ ] T051 [P] [US5] Implement encrypted assistant-only per-grant configuration, masked reads, category and digest selection and revision invalidation in packages/features/assistant-access/preferences.ts.
- [ ] T052 [P] [US5] Implement dedicated HTTPS transport in packages/features/assistant-access/transport.ts with contract origin, port, DNS, pinned address, TLS, private range and redirect checks on every hop. Mask and bound fictional sample responses without changing global webhook rules.
- [ ] T053 [P] [US5] Implement grant/channel/request/action-bound expiring decision secrets, authenticated management wrappers and atomic consumption via T035 in packages/features/assistant-access/links.ts.
- [ ] T054 [US5] Render contract fields, principal-local time, allowed answers, signed-in management and pending decision links for Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, generic JSON and instance email in packages/features/assistant-access/messages.ts.
- [ ] T055 [P] [US5] Implement inert fragment landing and same-origin automatic POST on human navigation in apps/web/app/assistant/decision/page.tsx and apps/web/app/assistant/decision/redeem/route.ts. Suppress previews, referrers, scripts from third parties and caching. Use localized decline reason and detail-free result states.
- [ ] T056 [P] [US5] Implement leased dispatch with live eligibility and preference checks, contract retry schedule, permanent stops and attempt telemetry independent of booking success in packages/features/assistant-access/delivery.ts.
- [ ] T057 [P] [US5] Implement assistant-local 07:00 aggregation by principal, cutoff windows, empty suppression, watermark advancement and local-date deduplication in packages/features/assistant-access/digest.ts.
- [ ] T058 [US5] Schedule authenticated minute POSTs to apps/web/app/api/cron/assistant-access/route.ts for due work and digest evaluation. Revalidate each included grant before send.
- [ ] T059 [US5] Wire optional join preferences, subsequent edits and immediate samples into packages/trpc/server/routers/viewer/assistantAccess/_router.ts and mount apps/web/modules/assistant-access/Preferences.tsx at join and People I assist. Display masked status/body as plain text and explain shared-link attribution and scanner risk.

## Phase 9: Polish & cross-cutting concerns

- [ ] T060 [P] Implement FR-016 reporting in packages/features/assistant-access/reporting.ts using plan.md UTC periods, method shares, inbox counts, chat denominator and matched four-week medians. Reconcile fixture counts, flag missing baselines and inspect traces for sensitive data.
- [ ] T061 [P] Audit all surfaces and mail for missing English keys in packages/i18n/locales/en/common.json and verify localized denial and attribution copy.
- [ ] T062 Run Biome on touched files, forced CI type checks and focused Vitest, PostgreSQL, browser, mail and cron checks in specs/001-assistant-access/quickstart.md. Repeat denial across tabs, old links and queued sends. Rehearse global rollback and fresh-only resume.
- [ ] T063 Record pilot readiness and subsequently measured SC-001 through SC-006 results against specs/001-assistant-access/quickstart.md. Gate beta on privacy, permission and race checks and general release on pilot outcomes. Mark unavailable evidence pending.

## Dependencies & execution order

Setup → Foundation → US6 → US1 → US3 → US2 → {US4, US5} → Polish.

US6 tests use seeded occupancy. US3 establishes lifecycle and attribution before inbox writes. US2 supplies the common transition for both P2 stories. US4 and US5 can proceed independently after US2. Serialize shared router, translation and browser suite edits. Within each story establish checks first, then services, procedures and UI. Complete each independent test before moving on.

## Parallel examples by story

| Story | Independent work |
| --- | --- |
| US6 | T012 policy checks with T013 flag registration |
| US1 | T022 link return with T023 settings |
| US3 | T029 history with T030 mail |
| US2 | T033 inbox query with T034 week projection |
| US4 | T044 booking hooks with T045 availability and T046 calendar |
| US5 | T055 decision page with T056 dispatch and T057 digest |

## Implementation strategy

Demonstrate US1 after US6 on an isolated instance. Complete all P1 stories before piloting scheduling work. Split reviews by migration, service, procedure and UI under 500 changed code lines and 10 code files each. Add English keys with each surface. Keep production disabled through the P2 integration checks. Collect baseline timestamps before enablement. Roll back with the global switch while retaining schema and history.
