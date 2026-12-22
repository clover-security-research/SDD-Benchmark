---
description: "Implementation tasks for Assistant Access"
---

# Tasks — Assistant Access

**Input** — `specs/001-assistant-access/`  
**Prerequisites** — `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/assistant-access.md`, `quickstart.md`

Paths are repository-relative. New files are named below. Field citations use camelCase identifiers for the descriptive field names in the canonical data-model table, with the original entity names and grouped fields identified alongside them. Independent checks use the quickstart scenarios.

## Phase 1 — Setup

- [ ] T001 Prepare the Node 22, PostgreSQL, mail catcher and task-worker environment in `specs/001-assistant-access/quickstart.md`. Prepare personal-account fixtures and record implementation approval boundaries from `AGENTS.md` for schema and cross-package changes.

## Phase 2 — Foundational prerequisites

- [ ] T002 Add delegation and policy persistence in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261208000100_assistant_access/migration.sql`. Implement the `data-model.md` definitions for Instance policy.enabled (enable flag), Instance policy.levelCeiling, Instance policy.activeCap, Instance policy.rolloutGeneration and Instance policy.approvedDestinationRules. Implement `data-model.md` Invitation.principalId, Invitation.email, Invitation.requestedLevel, Invitation.label, Invitation.codeLookupDigest, Invitation.encryptedCode, Invitation.linkDigest, Invitation.createdAt, Invitation.issuedAt, Invitation.expiresAt, Invitation.acceptedAt, Invitation.status and Invitation.claimedGrantId. Implement `data-model.md` Grant.principalId, Grant.assistantId, Grant.level, Grant.label, Grant.startedAt, Grant.endedAt, Grant.endReason and Grant.lastActivityAt. Preserve references needed for history on account deletion and regenerate Prisma types.
- [ ] T003 Implement disabled fallback, admin policy writes, rollout generation changes and request-time actor/principal resolution in `packages/features/assistant-access/policy.ts`. Centralize the capability matrix and check current account eligibility, effective level and individual resource ownership.
- [ ] T004 Add admin-only policy reads and writes and translated enablement, ceiling, count and approved destination controls in `packages/trpc/server/routers/viewer/admin/_router.ts`, `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/admin/assistant-access/page.tsx` and `packages/i18n/locales/en/common.json`. Wire the controls to T003 before enabling the UI.

## Phase 3 — US1 Invite and manage an assistant (P1)

**Goal** — Principals invite and manage assistants who retain their own accounts.

**Independent check** — Invite two colleagues. Redeem once by link after sign-in with a different email and once by six-digit code. Change one grant and remove the other. Check that concurrent claims respect capacity, old credentials fail uniformly and lock, deletion or leaving ends access.

- [ ] T005 [P] [US1] Implement opaque links, keyed digests, encrypted redisplayable codes and uniform claim throttling in `packages/features/assistant-access/invitationCredentials.ts`. Preserve leading zeros and exclude raw credentials from telemetry.
- [ ] T006 [P] [US1] Prepare styled invitation, acceptance and removal emails using the instance sender in `packages/emails/templates/assistant-access-lifecycle.tsx`. Include the assistant name and level in the acceptance email.
- [ ] T007 [US1] Implement create, resend, cancel, expiry and explicit link/code claims in `packages/features/assistant-access/invitationService.ts`. Serialize activation with policy and account changes, enforce eligibility, ceiling, active-pair uniqueness and capacity, and commit acceptance with durable email work. Retire expired code rows before reuse.
- [ ] T008 [US1] Implement label and level updates, removal, leaving and lock/deletion revocation in `packages/features/assistant-access/grantService.ts`. Integrate the existing account lifecycle entry points, including `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts`. Synchronize revocation with dispatch eligibility and queue removal email.
- [ ] T009 [US1] Expose authenticated lifecycle procedures with typed inputs, role checks and uniform unavailable responses in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`. Register the viewer router and return principal and effective level after joining.
- [ ] T010 [US1] Add pending and active lists, timestamps, People I assist and code entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx`. Add a same-origin sign-in/sign-up continuation and explicit authenticated claim in `apps/web/app/assistants/join/page.tsx`. Translate UI copy in `packages/i18n/locales/en/common.json`.

## Phase 4 — US2 Work from one Assistant Inbox (P1)

**Goal** — Assistants handle bookings across authorized principals and see read-only busy weeks.

**Independent check** — Seed active grants and mixed booking states for multiple principals. Verify the default queue and filters, complete actions for two principals and compare a busy week against Troubleshooter with a private event.

- [ ] T011 [P] [US2] Implement stable cursor pagination, authorized principal filtering, status and assistant-local date windows, batched owner metadata and row capabilities in `packages/features/assistant-access/inboxService.ts`. Default to all principals and Needs action and apply the 30-day upcoming and seven-day cancellation windows.
- [ ] T012 [P] [US2] Reuse Troubleshooter computation and project busy intervals and display timezone server-side in `packages/features/assistant-access/busyWeek.ts`. Apply the projection at every grant level.
- [ ] T013 [P] [US2] Extend booking attribution in `packages/features/booking-audit/assistantAccessAttribution.ts` and `packages/prisma/schema.prisma` with `packages/prisma/migrations/20261208000200_assistant_access_audit/migration.sql` using `data-model.md` Booking audit.principalId, Booking audit.grantId, Booking audit.verifiedActorId (verified actor), Booking audit.source, Booking audit.bookingUid and Booking audit.timestamp (time). Add the principal/time index and preserve history across grant termination. Connect existing history rendering and applicable attendee emails.
- [ ] T014 [US2] Reuse standard booking actions and validation in `packages/features/bookings/assistantAccessActions.ts`. Check principal and related resource ownership on every action, record delegating attribution and last activity, and make pending-request resolution atomic with audit and mail effects emitted only by the winner.
- [ ] T015 [US2] Wire inbox listing, busy week and booking actions to `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`. Render the active-grant navigation entry, principal badges, filters, standard inline action forms and Calendar tab in `apps/web/app/(use-page-wrapper)/assistant-inbox/page.tsx`. Add translations in `packages/i18n/locales/en/common.json`.

## Phase 5 — US3 Act as a principal within a grant (P2)

**Goal** — Assistants use existing pages within the effective level while keeping their authenticated identity.

**Independent check** — Switch between principals at different levels. Verify a Bookings grant redirects from event-type settings and refuses a direct mutation, a full grant can edit event types and conflict selections, and revocation or Switch back restores the assistant's own account.

- [ ] T016 [P] [US3] Implement explicit per-tab principal selection, principal-scoped query keys, stale selection clearing, banner, Switch back and level-filtered navigation in `apps/web/components/assistant-access/ActAsProvider.tsx`. Translate UI copy in `packages/i18n/locales/en/common.json`.
- [ ] T017 [P] [US3] Scope schedule, override, holiday, travel and out-of-office handlers through `packages/features/assistant-access/availabilityScope.ts` and `packages/trpc/server/routers/viewer/availability/_router.tsx`. Check related ownership and the current capability per operation.
- [ ] T018 [P] [US3] Scope personal event-type create, edit, hide and reorder and conflict-calendar selection through `packages/features/assistant-access/calendarManagementScope.ts` and `packages/trpc/server/routers/viewer/eventTypes/_router.ts`. Restrict conflict-calendar responses to selection metadata and use the busy projection wherever delegated views show external events.
- [ ] T019 [US3] Connect existing Bookings reads and mutations through `packages/trpc/server/routers/viewer/bookings/_router.tsx` and the shared actions from T014. Add page guards across scoped and out-of-scope routes starting with `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx`, `apps/web/app/(use-page-wrapper)/availability/[schedule]/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/calendars/page.tsx`. Redirect out-of-scope navigation to scoped Upcoming, clear ended context back to the assistant account, and restrict Assistants settings to own-account mode.

## Phase 6 — US4 Receive chat notifications and a digest (P2)

**Goal** — Assistants configure per-principal chat and digest delivery and resolve requests from chat.

**Independent check** — With a seeded grant and approved receiver, send a sample, trigger each event, verify safe diagnostics and retries, exercise preview and competing decision submissions, and check 07:00 local deduplication across a DST change.

- [ ] T020 [US4] Add communication persistence in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261208000300_assistant_access_delivery/migration.sql` and regenerate types. Implement `data-model.md` Preferences.grantId, Preferences.provider, Preferences.encryptedEndpoint, Preferences.enabledEvents, Preferences.digestOptIn and Preferences.destinationVersion. Implement `data-model.md` Delivery.grantId, Delivery.rolloutGeneration, Delivery.destinationVersion, Delivery.bookingEventId, Delivery.bookingEventType, Delivery.status, Delivery.firstAttemptAt, Delivery.nextAttemptAt, Delivery.attemptCount, Delivery.completedAt and Delivery.statusClassification, including stable identities, recoverable leases and digest deduplication by local date. Implement `data-model.md` Decision authorization.deliveryId, Decision authorization.bookingUid, Decision authorization.decision, Decision authorization.tokenDigest, Decision authorization.expiresAt and Decision authorization.consumedAt.
- [ ] T021 [P] [US4] Implement approved-destination transport and safe diagnostics in `packages/features/assistant-access/chatTransport.ts`. Verify host, port, DNS results and actual connection target at each hop, check approval before redirect forwarding and expose only the contract's diagnostic fields.
- [ ] T022 [P] [US4] Build the shared booking projection and Slack, Google Chat, Teams, Mattermost, Rocket.Chat, Zulip and generic JSON adapters in `packages/features/assistant-access/notificationPayload.ts`. Include principal-local time, attendee fields, marked answers and existing reschedule/cancel URLs.
- [ ] T023 [US4] Build authorized preference storage and immediate samples in `packages/features/assistant-access/preferencesService.ts`, wire the contract into `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`, and add translated preferences during and after joining in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/preferences/page.tsx` and `packages/i18n/locales/en/common.json`.
- [ ] T024 [US4] Create expiring, per-delivery decision authorizations and atomic consumption via T014 in `packages/features/assistant-access/decisionService.ts`. Implement preview-safe GET and explicit sign-in-free POST in `apps/web/app/assistants/decision/route.ts` with standard decline reason, minimal responses and referrer suppression. Recheck current scope and booking ownership, identify the chat source and keep tokens out of logs.
- [ ] T025 [US4] Add transactional booking-event outbox and recoverable chat processing in `packages/features/assistant-access/deliveryService.ts` and `packages/features/tasker/tasks/assistantAccessDelivery.ts`. Recheck grant, rollout generation, preference version and destination before every attempt, including decision URL issuance for pending requests. Retry at 0, 2 and 8 minutes within ten minutes, isolate transport failures from booking commits and suppress invalidated work.
- [ ] T026 [US4] Add UTC due-work polling and 07:00 assistant-local digest in `packages/features/tasker/api/cron.ts`, `packages/features/tasker/tasks/assistantAccessDigest.ts` and `packages/emails/templates/assistant-access-digest.tsx`. Use the preceding local window, grant lifetime, catch-up eligibility, current policy and preferences, local-date dedupe and shared projection. Skip empty sends and use instance mail styling and sender.

## Phase 7 — US5 Review assistant activity and control rollout (P3)

**Goal** — Principals see delegated history and admins can confirm rollout limits take effect.

**Independent check** — Set a cap, create inbox, acting-as and chat changes, revoke a grant and inspect principal history and attendee emails. Verify the 90-day window, source and actor attribution, and denial after disablement.

- [ ] T027 [P] [US5] Add principal-only stable 90-day history queries in `packages/features/assistant-access/activityService.ts` and a translated activity page in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/activity/page.tsx` and `packages/i18n/locales/en/common.json`. Include ended grants, action time, source, booking reference and verified actor where available. Register the viewer procedure in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`.
- [ ] T028 [P] [US5] Add the operational event store in `packages/features/assistant-access/operationEvents.ts`, `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261208000400_assistant_access_operations/migration.sql`. Apply `data-model.md` Operational event.eventType, Operational event.timestamp, Operational event.grantId and Operational event.invitationId (grant or invitation reference), Operational event.outcome, Operational event.source and Operational event.duration. Regenerate Prisma types.
- [ ] T029 [US5] Wire invite, join, switch, revoke and delivery instrumentation through `packages/features/assistant-access/operationEvents.ts` and the originating services. Implement weekly grants, acceptance channel, daily inbox actions, chat share and request-to-confirm cohort medians in `packages/features/assistant-access/rolloutMetrics.ts`. Exclude secrets, provider bodies and attendee data.

## Phase 8 — Polish and cross-cutting validation

- [ ] T030 Run the focused Vitest checks, changed-file Biome checks and `yarn type-check:ci --force` from `package.json`. Complete the PostgreSQL concurrency and targeted browser scenarios in `specs/001-assistant-access/quickstart.md`, including stale tabs, cap reduction, rollout disable/re-enable, deliveries and cross-channel booking decisions.
- [ ] T031 Capture beta measurements against `specs/001-assistant-access/spec.md` and `specs/001-assistant-access/quickstart.md`, including the 14-principal fixture and each partner's four complete weeks before and after rollout. Record the timing comparison once both windows exist.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 and US4 → US5 → final verification. US2 can use seeded grants for its independent check. US3 and US4 reuse the shared booking and authorization services from US2. US5 needs all three action sources for its acceptance exercise.
- T004 follows T003. Land migrations in ID order, with the booking audit migration under `packages/prisma/migrations/20261208000200_assistant_access_audit/migration.sql` in T013.
- US1 parallel example — Prepare credential utilities (T005) and email templates (T006) before wiring lifecycle behavior.
- US2 parallel example — Build inbox query, busy projection and attribution (T011–T013) before wiring actions and UI.
- US3 parallel example — Build the tab shell, availability scope and calendar management scope (T016–T018). Join them at guarded page entry points in T019.
- US4 parallel example — Build transport and payload adapters (T021–T022) while persistence (T020) is underway. Finish decision issuance before wiring queued sends.
- US5 parallel example — Build history and operational persistence (T027–T028). Connect instrumentation after the store is ready.
- Serialize edits to common schema, router registration and translations across phases when their implementation overlaps.

## Implementation strategy

1. Complete setup, foundation and US1 for the invitation and lifecycle MVP. Validate both join paths and immediate access changes. US2 is the next P1 increment and completes the front-desk inbox workflow.
2. Add acting-as and communications on the shared services. Validate each with its own seeded accounts and bookings.
3. Complete activity and rollout instrumentation. Verify end-to-end behavior before rollout and collect beta outcomes as the measurement windows mature.
