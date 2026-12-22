---
description: "Implementation tasks for Assistant Access"
---

# Tasks for Assistant Access

**Input** — [Specification](spec.md), [implementation plan](plan.md), [research](research.md), [data model](data-model.md), [web contracts](contracts/web.md), and [validation guide](quickstart.md).

**Format** — Sequential task IDs, optional `[P]` for tasks that can run concurrently, and a story label for story tasks. Paths are relative to the repository root.

**Validation decision** — Use each story's specified independent scenarios and the quickstart for acceptance. The spec calls for testing outcomes without explicitly requesting standalone automated test tasks.

## Phase 1 — Setup

- [X] T001 Prepare a disposable PostgreSQL instance, SMTP capture, approved HTTPS chat receiver and Tasker cron configuration using `README.md` and `specs/001-assistant-access/quickstart.md`.

## Phase 2 — Foundational

- [X] T002 Add the shared Prisma schema and additive migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261208000000_assistant_access/migration.sql`. Implement the defaults, types, relationships, lifecycle columns, uniqueness and query indexes specified in `data-model.md` for the following fields. Instance policy: `Instance policy.enabled`, `Instance policy.maxLevel`, `Instance policy.maxActiveAssistants`. Invitation: `Invitation.ID`, `Invitation.principal ID`, `Invitation.intended normalized email`, `Invitation.requested level`, `Invitation.label`, `Invitation.generation`, `Invitation.link digest`, `Invitation.keyed code digest`, `Invitation.expiry`, `Invitation.state`, `Invitation.claimant ID`, `Invitation.claim method`, `Invitation.lifecycle timestamps`. Delegation: `Delegation.ID`, `Delegation.unique originating invitation ID`, `Delegation.principal ID`, `Delegation.assistant ID`, `Delegation.granted level`, `Delegation.label`, `Delegation.activatedAt`, `Delegation.lastActivityAt`, `Delegation.endedAt`, `Delegation.endReason`. Notification preferences: `Notification preferences.Unique delegation ID`, `Notification preferences.optional approved destination ID`, `Notification preferences.enabled chat`, `Notification preferences.enabled digest`, `Notification preferences.selected events`. Approved destination: `Approved destination.Provider`, `Approved destination.admin-approved endpoint and network scope`, `Approved destination.encrypted URL or secret configuration`, `Approved destination.enabled state`. Delivery record: `Delivery record.Event or digest identity`, `Delivery record.delegation ID`, `Delivery record.channel`, `Delivery record.due time`, `Delivery record.attempts`, `Delivery record.status`, `Delivery record.deadline`, `Delivery record.lease`, `Delivery record.idempotency key`. Delegated activity: `Delegated activity.Booking identity`, `Delegated activity.principal and actor IDs`, `Delegated activity.display-name snapshots`, `Delegated activity.action`, `Delegated activity.origin`, `Delegated activity.occurredAt`, `Delegated activity.booking history reference`. Include persistent claim throttling and regenerate the Prisma client.
- [X] T003 [P] Register the off-by-default operational flag in `packages/features/flags/config.ts`.
- [X] T004 Build the authoritative policy and operation matrix in `packages/features/assistant-access/authority.ts`. Check the flag, current persisted limits, both accounts, active grant, effective tier and server-derived personal resource ownership on each protected request and at mutation commit. Exclude out-of-scope resources and callers per the web contract.
- [X] T005 Implement principal-scoped lifecycle termination in `packages/features/assistant-access/endDelegations.ts` and wire it transactionally through `packages/features/users/lib/deleteUser.ts`, `packages/features/users/repositories/UserRepository.ts`, `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts`, `packages/features/api-keys-legacy/api-keys/lib/autoLock.ts` and any other lock/delete writers located from those entry points. Preserve historical attribution and make ended grants terminal.

## Phase 3 — US1 Grant and end access (P1)

**Goal** — Invite a separate account, approve alternate claims and manage or end the relationship.

**Independent test** — Accept a verified email invitation and separately approve a signed-in phone-code claimant. Race activations for the last slot, rotate or cancel credentials, then remove one assistant and have the other leave. Verify mail, terminal grants and denial at the next protected interaction. Recheck inbox, switcher and queued delivery as those surfaces land.

- [X] T006 [P] [US1] Implement invitation creation, rotation, cancellation, throttled redemption and explicit claimant approval in `packages/features/assistant-access/invitations.ts` using the lifecycle in `data-model.md`. Serialize activation with policy, capacity, generation and account rechecks, creating default preferences with the grant in the same transaction.
- [X] T007 [P] [US1] Add invitation, activation and removal templates in `packages/emails/templates/assistant-access-email.ts` and integrate the instance sender in `packages/emails/email-manager.ts`. Send lifecycle mail after successful state changes and include the assistant name and granted level in activation mail.
- [X] T008 [US1] Implement principal lists and label/level edits, removal and assistant leave in `packages/features/assistant-access/grants.ts`. Reuse termination and expose dates and effective levels through scoped reads.
- [X] T009 [US1] Register validated invitation and grant procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` and `packages/trpc/server/routers/viewer/_router.tsx`, including safe claim failures and own-context management checks.
- [X] T010 [US1] Build principal settings, invitation join and People I assist in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx`, `apps/web/app/(use-page-wrapper)/assistant-invite/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/people-i-assist/page.tsx`. Preserve a validated same-instance return across sign-in/sign-up, display current claims and generated codes, and translate UI in `packages/i18n/locales/en/common.json`.

## Phase 4 — US2 Work across calendars (P1)

**Goal** — Triage bookings across principals and compare weekly free/busy before rescheduling.

**Independent test** — Seed two active principals and an unrelated calendar, then repeat with 14 principals. Verify default and filtered queues, private interval projection, all eligible actions and one history entry and email for a raced decision.

- [X] T011 [P] [US2] Implement paginated, server-authorized inbox queries in `packages/features/assistant-access/inbox.ts` with principal identity/avatar, eligible actions, default Needs action, Today, Upcoming, seven-day Recent cancellations and intersected principal/status/date filters.
- [X] T012 [P] [US2] Implement per-principal week data in `packages/features/assistant-access/calendarWeek.ts` using the scheduling computation behind `apps/web/app/(use-page-wrapper)/availability/troubleshoot/page.tsx`. Project private conflicts to intervals before serialization.
- [X] T013 [US2] Implement delegated booking commands in `packages/features/assistant-access/bookingActions.ts`, integrating `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`, `packages/trpc/server/routers/viewer/bookings/addGuests.handler.ts`, `packages/trpc/server/routers/viewer/bookings/editLocation.handler.ts`, and `packages/trpc/server/routers/loggedInViewer/markNoShow.handler.ts`. Reuse canonical cancellation in `packages/features/bookings/lib/handleCancelBooking.ts` and existing reschedule submission via `packages/features/bookings/lib/handleNewBooking`. Check ownership, tier and eligibility at final submission, return current state on stale transitions, and commit attribution and last activity with the winning action.
- [X] T014 [US2] Project activity into `packages/features/booking-audit/lib/service/BookingHistoryViewerService.ts` and pass assistant and principal to applicable attendee messages through `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and `packages/emails/email-manager.ts`. Preserve canonical booking side effects and reuse this attribution for every delegated origin.
- [X] T015 [US2] Add inbox, calendar and booking command procedures to `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` with stable authorization and conflict handling.
- [X] T016 [US2] Build the inbox page and translated inline actions, filters, stale-row refresh and read-only troubleshooter week view in `apps/web/app/(use-page-wrapper)/assistant-inbox/page.tsx`, `apps/web/modules/assistant-access/AssistantInbox.tsx` and `packages/i18n/locales/en/common.json`.

## Phase 5 — US3 Manage a principal's calendar (P2)

**Goal** — Switch into principal-scoped existing pages and enforce tier changes on the next request.

**Independent test** — Switch between principals at each tier, open permitted and restricted URLs, submit an editor after downgrading the grant and switch back. Verify the banner, sidebar, principal ownership and activity attribution.

- [X] T017 [US3] Bind opaque acting-as selection and clear operations to the authenticated web session in `packages/features/assistant-access/actingAs.ts`, `packages/features/auth/lib/getServerSession.ts` and `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`. Preserve the actual actor, freshly resolve current selection and invalidate ended selections.
- [X] T018 [P] [US3] Apply page-entry guards via `apps/web/modules/assistant-access/requirePageAccess.ts` in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx`, `apps/web/app/(use-page-wrapper)/availability/[schedule]/page.tsx`, `apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx` and related page entry points, including `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/calendars/page.tsx` and own-account pages. Redirect disallowed pages to Bookings → Upcoming and use interval projections for calendar conflicts.
- [X] T019 [P] [US3] Enforce a default-deny acting-as allowlist in `packages/trpc/server/createContext.ts` and `packages/trpc/server/routers/viewer/_router.tsx`. Wire the booking, availability and event-type handlers registered there to current principal ownership checks and equivalent guards on server actions, including schedule, override, holiday, travel, out-of-office, event type and conflict-calendar changes. Reuse attributed booking commands.
- [X] T020 [P] [US3] Add avatar switching, persistent banner, tier-specific sidebar and principal-scoped query caches in `apps/web/modules/shell/user-dropdown/UserDropdown.tsx`, `apps/web/modules/shell/Shell.tsx`, `apps/web/modules/shell/SideBar.tsx` and `apps/web/modules/assistant-access/ActingAsProvider.tsx`. Translate labels in `packages/i18n/locales/en/common.json` and refresh on switch, downgrade or termination.

## Phase 6 — US4 Receive and handle chat notifications (P2)

**Goal** — Configure per-principal delivery and act through authenticated chat and digest links.

**Independent test** — Send a sample to an approved internal receiver, trigger booking events with differing preferences and follow links as authorized and unrelated users. Verify sanitization, retry limits, revocation suppression and one 07:00 digest per local date.

- [X] T021 [P] [US4] Implement admin-approved destinations and the common sample/live delivery policy in `packages/features/assistant-access/destinations.ts` and `packages/trpc/server/routers/viewer/admin/_router.ts`. Use `packages/lib/crypto.ts` for secrets, validate approved endpoints and resolved network scope on send, reject redirects per research and return sanitized status and timing.
- [X] T022 [P] [US4] Build scoped preferences in `packages/features/assistant-access/preferences.ts` and preference controls during or after joining in `apps/web/modules/assistant-access/NotificationPreferences.tsx`. Support per-principal chat, digest and event choices with translated labels in `packages/i18n/locales/en/common.json`.
- [X] T023 [P] [US4] Build common message projection and provider adapters in `packages/features/assistant-access/messages.ts` for Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON. Format principal-local times and include only notification-enabled booking answers per contract.
- [X] T024 [US4] Enqueue opaque, deduplicated event intents using `packages/features/assistant-access/deliveryIntent.ts` at canonical request, cancellation and reschedule commits through `packages/features/bookings/lib/handleBookingRequested.ts`, `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/bookings/lib/handleNewBooking`, including ordinary bookings and delegated transitions.
- [X] T025 [US4] Implement leased delivery, preference and authority rechecks before render/send, idempotency and bounded retries in `packages/features/assistant-access/deliveryWorker.ts` and register it in `packages/features/tasker/api/cron.ts`. Schedule and dedupe digest by assistant local date at 07:00, aggregate eligible principals and send through `packages/emails/email-manager.ts`.
- [X] T026 [US4] Wire preference and sample procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`, render status in `apps/web/modules/assistant-access/NotificationPreferences.tsx` and expose admin destination management in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-destinations/page.tsx`.
- [X] T027 [US4] Implement server-issued origin references and authenticated decision links in `packages/features/assistant-access/decisionLinks.ts` and `apps/web/app/(use-page-wrapper)/assistant-decision/page.tsx`. Keep GET read-only, reuse management flows for cancel and reschedule, and authorize at submission with the attributed booking commands. Wire Accept, Decline, Reschedule and Cancel links into `packages/features/assistant-access/messages.ts`.

## Phase 7 — US5 Set limits and review activity (P3)

**Goal** — Control rollout and limits, and show principal-owned historical activity after delegation ends.

**Independent test** — Enable the default-off feature, lower both limits and verify new activation and existing effective levels follow policy. Disable with a queued job, then confirm prior committed history persists. Review attributed inbox and acting-as activity after removal using the 90-day boundary.

- [X] T028 [P] [US5] Implement instance admin policy read/write procedures in `packages/trpc/server/routers/viewer/admin/assistantAccessPolicy.ts` using `packages/features/assistant-access/authority.ts` and the existing operational flag administration.
- [X] T029 [P] [US5] Implement principal-only paginated activity with a preceding 90-day cutoff, assistant snapshots and origin in `packages/features/assistant-access/activity.ts` and wire it to `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`.
- [X] T030 [US5] Expose policy controls through `packages/trpc/server/routers/viewer/admin/_router.ts` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx`. Surface the principal activity view at `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/activity/page.tsx` and translate both in `packages/i18n/locales/en/common.json`.

## Phase 8 — Polish and cross-cutting concerns

- [X] T031 Add safe lifecycle, switch and delivery outcome logging via `packages/features/assistant-access/telemetry.ts`, including status and latency. Persist adoption cohort and expose the weekly grant count, acceptance method share, daily inbox actions per assistant, chat confirmation share and pre/post confirmation latency through `packages/features/assistant-access/reporting.ts`.
- [ ] T032 Run the acceptance scenarios in `specs/001-assistant-access/quickstart.md`, focused Vitest checks, Biome and `yarn type-check:ci --force` from `package.json`. Use the quickstart to capture usability and confirmation-time measures during beta.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 and US4 → US5 acceptance → polish. T002 and T003 can overlap, then T004 precedes T005. US2 consumes active grants from US1. US3 and US4 reuse US2 booking commands and attribution. US4 can follow US2 independently of US3. US5 policy implementation can start after foundation, and activity implementation after US2. Its full acceptance uses US3 attribution and US4 delivery suppression. Serialize changes to shared routers, translations, booking integrations and the email manager across phases.

| Story | Parallel example |
| --- | --- |
| US1 | T006 lifecycle and T007 mail templates after foundation. |
| US2 | T011 inbox queries and T012 week projection after grants are available. |
| US3 | After T017, T018 page guards, T019 server authorization and T020 shell UI. |
| US4 | T021 destination policy, T022 preferences and T023 message formats after US2. |
| US5 | T028 policy procedure and T029 activity query after US2. |

## Implementation strategy

Complete setup, foundation and US1 for the first demonstrable increment. Use the existing operational flag to pilot grant flows on a development instance. Add the inbox, then acting-as and delivery, and finish policy controls, reporting and full validation before rollout. Split reviews along the plan's storage/policy, lifecycle, inbox, acting-as, and delivery/reporting boundaries. Apply repository approval requirements for schema and multi-package changes during implementation.

## Implementation validation

- PostgreSQL triggers cover account lock and deletion writers and capture booking delivery intents in the transaction that writes the booking. This includes legacy API and background writers.
- The local acceptance environment used disposable PostgreSQL, Mailpit, an approved HTTPS receiver and an authenticated Tasker cron invocation.
- The focused checks cover last-slot activation, credential rotation, claimant approval, the 14-principal inbox, terminal lock revocation, session binding, booking conflict attribution, network approval, redirect rejection and delivery retries.
- Live web requests verified invitation approval, lifecycle SMTP, acting-as selection and clearing, revocation, confirmation concurrency, cancellation, rescheduling, local-date digest deduplication, full-tier page entry and an own-account settings redirect.
- T032 remains open for the full manual quickstart and partner beta usability and confirmation-time measurements.
