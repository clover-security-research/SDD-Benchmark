---
description: "Implementation tasks for Assistant Access"
---

# Tasks: Assistant Access

Design inputs are [the specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/assistant-access.md) and [quickstart](quickstart.md). Paths below are repository-relative and include proposed files. Field references use the record and field names in the data-model table.

## Phase 1: Setup

- [X] T001 Prepare the disposable database, test mailbox, controllable clock and separate user sessions described in `specs/001-assistant-access/quickstart.md`. Capture pre-feature booking, confirmation and mail behavior as the regression baseline.

## Phase 2: Foundational authority

- [X] T002 [P] Register the disabled global feature in `packages/features/flags/config.ts` and seed it through the existing feature initialization path.
- [X] T003 [P] Model policy and grant lifecycle in `packages/prisma/schema.prisma` per [data-model.md](data-model.md) (`Instance policy.Singleton key`, `Instance policy.maximum level`, `Instance policy.positive slot limit`) and [data-model.md](data-model.md) (`Delegation.ID`, `Delegation.principal ID`, `Delegation.nullable assistant ID`, `Delegation.invited email`, `Delegation.optional label`, `Delegation.level`, `Delegation.status`, `Delegation.invited/accepted/expiry/ended/last-activity timestamps`, `Delegation.end reason`).
- [X] T004 Generate and inspect `packages/prisma/migrations/20261224000100_assistant_authority/migration.sql`. Enforce pair uniqueness for active grants, lookup indexes, non-self grants and permanent transactional termination on account lock/deletion (including pending invitations and historical reference handling). Regenerate Prisma types.
- [X] T005 Implement the fail-closed capability and ownership resolver in `packages/features/assistants/DelegationAuthority.ts` using the actual actor from `packages/trpc/server/createContext.ts`. Check live global flag, both accounts, grant, effective ceiling and personal resource owner on every entry point. Coordinate protected writes with policy changes and termination under consistent locks. Keep ordinary self-access intact.
- [X] T006 Implement admin-only policy read/update and validate inputs in `packages/trpc/server/routers/viewer/assistantPolicy.ts`, registering it in `packages/trpc/server/routers/viewer/_router.tsx`. Enforce policy defaults and reductions from the data model, including slot reservation semantics.

## Phase 3: US1 — Invite an assistant and retain control (P1, MVP)

**Independent check.** Join an alias link through sign-up and a leading-zero code by phone in under one minute. Edit one grant, remove the other and verify stale access fails.

- [X] T007 [P] [US1] Write real-Postgres claim, reservation and termination race cases in `packages/features/assistants/lifecycle.integration.test.ts` including simultaneous link/code use, expiry, resend, cancel, cap, duplicate pair, self-claim, lock/delete and unlock.
- [X] T008 [P] [US1] Specify authenticated settings, join continuation and lifecycle mail acceptance checks in `apps/web/playwright/assistant-access.e2e.ts` using separate principal and assistant sessions.
- [X] T009 [US1] Add claim and preference records to `packages/prisma/schema.prisma` per [data-model.md](data-model.md) (`Pending credentials.Grant ID`, `Pending credentials.random link-token digest`, `Pending credentials.keyed six-digit-code digest`, `Pending credentials.encrypted display code`, `Pending credentials.expiry`) and [data-model.md](data-model.md) (`Preferences.Unique grant ID`, `Preferences.digest enabled`, `Preferences.three event category toggles`, `Preferences.nullable provider`, `Preferences.encrypted destination/configuration`). Generate the migration with live-key uniqueness and credential cleanup on termination.
- [X] T010 [US1] Implement reserve, resend and cancel in `packages/features/assistants/InvitationService.ts`. Serialize reservations per principal, expire before counting, enforce current cap/ceiling, renew the same slot and rotate both credentials with collision retry.
- [X] T011 [US1] Add atomic claim, edit, remove and leave to `packages/features/assistants/GrantService.ts`. Bind first valid claim to the signed-in account, erase credentials, initialize preferences and enqueue notice within the transaction. Restrict owner operations to self-context. Lock and recheck eligibility before changes.
- [X] T012 [US1] Deliver invitation, acceptance and removal notices from durable lifecycle intents via `packages/emails/templates/assistant-grant-email.ts` and the existing instance sender, naming the actual assistant and level on acceptance.
- [X] T013 [US1] Expose list, invite, resend, cancel, edit, remove, leave and both claim methods in `packages/trpc/server/routers/viewer/assistants.ts`; register in `packages/trpc/server/routers/viewer/_router.tsx`. Use explicit selects, account/source claim throttling, uniform unavailable errors and string-preserving code validation.
- [X] T014 [US1] Build self-only Settings → Assistants and People I assist in `apps/web/app/(use-page-wrapper)/settings/my-account/assistants/page.tsx`. Separate pending codes and expiry from active identities, levels, labels, since dates and last activity. Wire management actions, code entry and settings navigation.
- [X] T015 [US1] Implement alias-safe link join in `apps/web/app/assistant/join/[token]/page.tsx` with same-origin continuation through sign-in or registration and success navigation to People I assist and preference setup.

## Phase 4: US2 — Work across calendars from one inbox (P1)

**Independent check.** Seed 14 grants and one unrelated organizer. Combine filters, act on individual rows and inspect a week response. Verify organizer scope, private intervals, attribution and exactly one winning decision.

- [X] T016 [P] [US2] Define inbox, detail, week and command contract checks in `packages/features/assistants/inbox.test.ts` for combined filters, pagination, all booking operations, unrelated IDs and interval-only responses.
- [X] T017 [P] [US2] Exercise competing owner and assistant decisions and revocation against PostgreSQL in `packages/features/assistants/bookingDecision.integration.test.ts`; assert one transition, activity row and attendee notice.
- [X] T018 [US2] Persist [data-model.md](data-model.md) (`Delegated booking activity.Operation ID`, `Delegated booking activity.booking UID`, `Delegated booking activity.immutable principal and assistant identity snapshots where known`, `Delegated booking activity.actor`, `Delegated booking activity.source`, `Delegated booking activity.action`, `Delegated booking activity.reason as appropriate`, `Delegated booking activity.timestamp`) in `packages/prisma/schema.prisma` with retention-safe history, both time indexes and a transactional outbox keyed by operation. Generate the migration.
- [X] T019 [US2] Implement bounded, organizer-scoped inbox and detail queries in `packages/features/assistants/InboxService.ts`. Intersect active grants with principal/status/date filters in SQL, page by time and ID and return owner name/avatar and state-appropriate actions. Apply assistant-local today and cancellation-time cutoff.
- [X] T020 [US2] Unify owner and delegated confirmation/decline through `packages/features/bookings/lib/handleConfirmation.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. Atomically condition on owner, pending state and request version, record attribution and enqueue idempotent ordinary side effects.
- [X] T021 [US2] Implement delegated booking commands in `packages/features/assistants/BookingCommandService.ts` with ordinary validation, reasons, reschedule, request-reschedule, cancel, guests, location and no-show paths. Bind checks to the booking's organizer in the write, update grant activity and use the same activity/outbox contract for each mutation.
- [X] T022 [US2] Project recorded actor, principal and actual assistant into personal booking history and applicable attendee mail via `packages/features/booking-audit/assistantActivity.ts` and `packages/emails/assistantAttribution.ts`. Connect both render paths to committed operations, including source-specific wording from the contract.
- [X] T023 [US2] Implement read-only delegated week queries in `packages/features/assistants/DelegatedWeekService.ts` and expose week, inbox, detail and command procedures in `packages/trpc/server/routers/viewer/assistants.ts`. Return only interval bounds and principal zone for personal busy data, including nested reads.
- [X] T024 [US2] Build `apps/web/app/(use-page-wrapper)/assistant/page.tsx` and wire active-grant navigation, Needs action/all-principals defaults, combined filters, row booking forms and each principal’s Calendar tab using `apps/web/modules/troubleshooter/components/Troubleshooter.tsx` with the scoped week projection.

## Phase 5: US3 — Work in a principal’s calendar (P1)

**Independent check.** Switch between two principals and self. Exercise every permission-table row through pages and underlying actions, then lower the level with an edit open and verify denial and redirect.

- [X] T025 [P] [US3] Cover the route, action and ownership matrix including stale submissions in `packages/features/assistants/workspace.test.ts`.
- [X] T026 [P] [US3] Cover banner, navigation, direct visits, switching and return-to-self in `apps/web/playwright/assistant-workspace.e2e.ts`.
- [X] T027 [US3] Add grant selection and Switch back to `apps/web/modules/shell/user-dropdown/UserDropdown.tsx` and the coloured principal/level banner to `apps/web/modules/shell/Shell.tsx`. Preserve the session actor, key caches by viewer/principal/grant, clear on switch or revocation and refresh navigation on focus or authorization failure.
- [X] T028 [US3] Apply page-level scope guards beginning at `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx`. Filter navigation, redirect out-of-scope direct visits to the principal’s upcoming bookings and clear lost contexts. Bind reads/forms to their originating grant and route booking mutations through the shared command service with acting-as attribution.
- [X] T029 [US3] Adapt schedule pages and underlying procedures/actions starting at `apps/web/app/(use-page-wrapper)/availability/[schedule]/actions.ts` for personal schedules, overrides, holidays, travel and OOO. Enforce the middle-tier capability and ownership at each read/write, including legacy routes and interval-only personal event serialization.
- [X] T030 [US3] Adapt personal event list/editor and Settings → Calendars starting at `apps/web/app/(use-page-wrapper)/event-types/[type]/actions.ts` and `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/actions.ts`. Enable create/edit/hide/reorder and conflict selection on existing connections at Full. Bind every reachable procedure/action to its grant, deny other settings, team resources and account/credential operations.

## Phase 6: US4 — Respond from team chat (P2)

**Independent check.** Sample an approved office redirect, deliver one pending request to a shared channel and race signed-out decisions. Check one attendee send and one eligible digest across two differently configured grants.

- [X] T031 [P] [US4] Test provider payloads, sample responses, redirect policy, delivery retries, revocation and DST digest windows in `packages/features/assistants/notifications.test.ts`.
- [X] T032 [P] [US4] Test shared decision contracts in `packages/features/assistants/sharedDecision.integration.test.ts` including passive fetch, wrong version, competing signed-in decisions, sibling replay and grant loss.
- [X] T033 [US4] Add notification storage to `packages/prisma/schema.prisma` and generate its migration per [data-model.md](data-model.md) (`Notification event and delivery.Stable event ID`, `Notification event and delivery.booking UID`, `Notification event and delivery.owner`, `Notification event and delivery.category`, `Notification event and delivery.occurrence time`, `Notification event and delivery.grant ID`, `Notification event and delivery.channel`, `Notification event and delivery.status`, `Notification event and delivery.attempt count`, `Notification event and delivery.next attempt`, `Notification event and delivery.lease expiry`, `Notification event and delivery.response status`, `Notification event and delivery.elapsed time`) and [data-model.md](data-model.md) (`Notification decision.Opaque random token digest`, `Notification decision.grant`, `Notification decision.booking UID`, `Notification decision.pending request version`, `Notification decision.source`, `Notification decision.single allowed action`). Enforce unique event/grant/channel and assistant/local-date digest ledger keys.
- [X] T034 [US4] Implement assistant-owned preference updates, encrypted configuration and sample procedures in `packages/trpc/server/routers/viewer/assistants.ts`. Wire per-principal editor into `apps/web/app/(use-page-wrapper)/settings/my-account/assistants/page.tsx` during and after join. Show bounded sample status/body as inert text.
- [X] T035 [US4] Implement and connect sample/live transport in `packages/features/assistants/ChatTransport.ts` for Slack, Google Chat, Teams, Mattermost, Rocket.Chat, Zulip and generic JSON. Enforce admin-approved origins and actual connection addresses per hop, credential scoping and protocol, redirect, size and duration bounds for office and public destinations.
- [X] T036 [US4] Build shared chat/digest content in `packages/features/assistants/NotificationContent.ts` with principal, event type, principal-local time, attendee name/email, notification-enabled answers, ordinary manage links and separate scoped action links only for pending requests.
- [X] T037 [US4] Publish new requests, cancellations and reschedules from ordinary and delegated booking lifecycles into `packages/features/assistants/DeliveryService.ts`. Fan out per subscribed grant even for identical destinations. Lease durable work, serialize eligibility with handoff, cancel stale work on disable and retry transient failures at +3/+10 minutes.
- [X] T038 [US4] Register delivery and digest workers in `packages/features/tasker/task-processor.ts` through the existing minute cron. Implement `packages/features/assistants/DigestService.ts` for one 07:00 assistant-local digest, filtering entries since the last window and rechecking each grant before sending through the instance mail template.
- [X] T039 [US4] Implement signed-out one-click action page and POST in `apps/web/app/assistant/respond/[token]/page.tsx` and `apps/web/app/assistant/respond/[token]/decision/route.ts`. Keep passive fetch read-only, validate scoped authority and request cycle, invoke the shared decision transition, invalidate siblings and show resolved state on repeat. Attribute history/mail to the principal-authorized source without naming a clicker.

## Phase 7: US5 — Review activity and control rollout (P2)

**Independent check.** Enable the feature with a one-slot policy. Fill it, attempt a second invitation, perform both signed-in action types and inspect the principal’s activity before and after removal at the 90-day boundary.

- [X] T040 [P] [US5] Cover admin versus self-only contracts, activity retention and policy reductions in `packages/features/assistants/activityPolicy.test.ts`.
- [X] T041 [P] [US5] Add operational event storage and sanitized emitters in `packages/prisma/schema.prisma` and `packages/features/assistants/OperationalEvents.ts` per [data-model.md](data-model.md) (`Lifecycle/operational events.Timestamp`, `Lifecycle/operational events.operation ID`, `Lifecycle/operational events.grant reference`, `Lifecycle/operational events.acceptance method`, `Lifecycle/operational events.source`, `Lifecycle/operational events.outcome`, `Lifecycle/operational events.response status`, `Lifecycle/operational events.latency as applicable`). Generate the migration and wire invites, claims, switches, terminations and deliveries.
- [X] T042 [US5] Wire admin feature discovery and level/count controls to policy procedures at `apps/web/app/(use-page-wrapper)/settings/admin/assistant-access/page.tsx`, guarding the page and mutation with instance-admin checks.
- [X] T043 [US5] Implement a self-principal-only cursor query in `packages/trpc/server/routers/viewer/assistants.ts` and render Assistant activity in `apps/web/app/(use-page-wrapper)/settings/my-account/assistants/page.tsx`. Select the preceding 90 days across modes and retain former assistants’ attribution.
- [X] T044 [US5] Implement operational reporting in `packages/features/assistants/AssistantMetrics.ts` for weekly activated delegations, acceptance-method share, daily successful inbox actions per assistant, chat-origin share of all confirmations and equal-period partner median request-to-confirmation comparisons.

## Phase 8: Polish and cross-cutting validation

- [X] T045 Verify all newly visible strings and emails use English translation keys in `packages/i18n/locales/en/common.json`, adding missing keys alongside the consuming screens.
- [ ] T046 Execute the focused suites, Biome on changed code, Prisma generation and forced type-check specified by `specs/001-assistant-access/plan.md`. Follow `specs/001-assistant-access/quickstart.md` for stale sessions, delivery suppression and all three partner journeys. Record timed phone onboarding, uncoached outcomes and the measured confirmation-time change against the 50% target during beta.

## Dependencies and parallel execution

Setup → authority → US1 → US2. After US2, US3 and US4 can proceed concurrently using the shared authority and booking command contract. US5 integrates their attribution and telemetry. Finish with cross-story validation. Sequence migrations and edits to shared routers and translation files. Within a phase, write the specified checks first and observe failure before implementing behavior.

| Story | Parallel example |
| --- | --- |
| US1 | Claim-race coverage and browser onboarding checks use separate fixtures/files. |
| US2 | Inbox projection checks and decision-race checks can be written together. |
| US3 | Capability contract tests and switcher browser journeys can be written together. |
| US4 | Transport/digest and decision concurrency checks can be written together. |
| US5 | Policy/activity checks and operational event plumbing can start together. |

## Implementation strategy

Deliver authority and US1 first as the onboarding MVP with the global switch defaulting off. Validate the lifecycle independently, then add the combined inbox, workspace, notifications and rollout reporting in dependency order. Keep review slices under 500 changed code lines and 10 code files, obtain implementation-time schema and multi-package approvals, and validate each story checkpoint with seeded fixtures. Use the three partner journeys for the February 15, 2027 beta and the measured results for the March 29 v6.4 rollout target.

T046 remains open for partner beta validation. Local implementation checks and their results are recorded in [quickstart.md](quickstart.md). The remaining evidence is the timed phone onboarding, the three uncoached partner journeys, and observed confirmation medians over equal before/after periods.
