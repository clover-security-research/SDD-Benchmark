---
description: "Implementation tasks for Assistant Access"
---

# Tasks: Assistant Access

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [contracts](contracts/assistant-access.md) and [validation guide](quickstart.md). Paths are repository-relative. Each story starts with its requested acceptance coverage. Run those cases before and after implementation.

## Phase 1: Setup

- [X] T001 Prepare the disposable PostgreSQL, mail catcher, redirect-capable chat receiver and two-zone test accounts described in `specs/001-assistant-access/quickstart.md`. Verify the existing app starts with its ordinary sign-in and booking flows.

## Phase 2: Foundation

- [X] T002 [P] Register the disabled instance feature in `packages/features/flags/config.ts` for the existing admin Features switch.

- [X] T003 [P] Model instance policy in `packages/prisma/schema.prisma` and apply its keys, relationships, checks, indexes and defaults in `packages/prisma/migrations/20261224000000_assistant_instance_policy/migration.sql`. Use the Instance policy row of [data-model.md](data-model.md) for `Instance policy.enablement`, `Instance policy.maximum level`, `Instance policy.maximum assistants`, `Instance policy.permitted destination rules`.

- [X] T004 Model delegation in `packages/prisma/schema.prisma` and apply its keys, relationships, checks, indexes and defaults in `packages/prisma/migrations/20261224000100_assistant_delegation/migration.sql`. Use the Delegation row of [data-model.md](data-model.md) for `Delegation.ID`, `Delegation.principal ID`, `Delegation.invited address`, `Delegation.optional label`, `Delegation.requested level`, `Delegation.accepting user ID`, `Delegation.status`, `Delegation.issued time`, `Delegation.expires time`, `Delegation.accepted time`, `Delegation.ended time`, `Delegation.last-activity time`, `Delegation.end reason`, `Delegation.pending link digest`, `Delegation.pending code digest`, `Delegation.encrypted display code`.

- [X] T005 Model preferences in `packages/prisma/schema.prisma` and apply its keys, relationships, checks, indexes and defaults in `packages/prisma/migrations/20261224000200_assistant_preferences/migration.sql`. Use the Preferences row of [data-model.md](data-model.md) for `Preferences.Delegation ID`, `Preferences.provider`, `Preferences.encrypted destination configuration`, `Preferences.request flag`, `Preferences.cancellation flag`, `Preferences.reschedule flag`, `Preferences.digest enabled`, `Preferences.next digest due instant`.

- [X] T006 Model decision capability in `packages/prisma/schema.prisma` and apply its keys, relationships, checks, indexes and defaults in `packages/prisma/migrations/20261224000300_assistant_decision_capability/migration.sql`. Use the Decision capability row of [data-model.md](data-model.md) for `Decision capability.Token digest`, `Decision capability.delegation ID`, `Decision capability.booking UID`, `Decision capability.owner ID`, `Decision capability.pending version`, `Decision capability.surface`, `Decision capability.permitted decision`, `Decision capability.expiry`, `Decision capability.consumption time`.

- [X] T007 Model notification job in `packages/prisma/schema.prisma` and apply its keys, relationships, checks, indexes and defaults in `packages/prisma/migrations/20261224000400_assistant_notification_job/migration.sql`. Use the Notification job row of [data-model.md](data-model.md) for `Notification job.ID`, `Notification job.domain-event ID`, `Notification job.local digest date`, `Notification job.delegation ID`, `Notification job.kind`, `Notification job.status`, `Notification job.attempt count`, `Notification job.due time`, `Notification job.lease expiry`, `Notification job.sent time`, `Notification job.HTTP status`, `Notification job.latency`.

- [X] T008 Model delegated booking activity in `packages/prisma/schema.prisma` and apply its keys, relationships, checks, indexes and defaults in `packages/prisma/migrations/20261224000500_assistant_delegated_booking_activity/migration.sql`. Use the Delegated booking activity row of [data-model.md](data-model.md) for `Delegated booking activity.Durable action ID`, `Delegated booking activity.booking UID`, `Delegated booking activity.principal ID`, `Delegated booking activity.name snapshot`, `Delegated booking activity.delegation ID snapshot`, `Delegated booking activity.actor ID`, `Delegated booking activity.assistant identity snapshot`, `Delegated booking activity.surface`, `Delegated booking activity.action`, `Delegated booking activity.timestamp`, `Delegated booking activity.role/level at action`.

- [X] T009 Model operational event in `packages/prisma/schema.prisma` and apply its keys, relationships, checks, indexes and defaults in `packages/prisma/migrations/20261224000600_assistant_operational_event/migration.sql`. Use the Operational event row of [data-model.md](data-model.md) for `Operational event.Event ID`, `Operational event.time`, `Operational event.grant reference`, `Operational event.principal identifier`, `Operational event.assistant identifier`, `Operational event.invitation method`, `Operational event.action/surface`, `Operational event.outcome`, `Operational event.latency`, `Operational event.partner cohort`.

- [X] T010 Apply migrations and regenerate the Prisma client from `packages/prisma/schema.prisma`. Verify existing personal accounts and bookings migrate without grants.

- [X] T011 Read and validate deployment policy through `packages/features/deployment/repositories/DeploymentRepository.ts`. Implement live owner/assistant resolution and the cumulative operation allowlist in `packages/features/assistant-access/authorization.ts`. Serialize policy/lifecycle changes with protected writes, bind nested IDs to individual owners and deny unlisted operations. Preserve NextAuth identity.

- [X] T012 Register the scoped viewer router in `packages/trpc/server/routers/viewer/_router.tsx` and implement shared Zod input and error mapping in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` using the contract’s session, scope, unavailable, conflict and throttling responses.

## Phase 3: US1 — Invite a colleague and control access (P1, MVP)

**Independent test.** Claim separate invitations by link through sign-up and by code with 2FA in under one minute. Change and revoke an active grant. Check mail, stale-session denial and the remaining principal list.

- [X] T013 [P] [US1] Exercise policy limits, claim races, duplicate pairs, self-claims, expiry, credential rotation and lock/unlock against PostgreSQL in `packages/features/assistant-access/lifecycle.integration.test.ts`.

- [X] T014 [P] [US1] Cover the link return through sign-in/sign-up with another address, code entry, grant editing and removal mail in `apps/web/playwright/assistant-access-invitations.e2e.ts`.

- [X] T015 [US1] Implement owner-serialized create/resend/cancel/claim and grant list/edit/remove/leave in `packages/features/assistant-access/lifecycle.ts`. Follow research.md for reservation counting, hashed credentials, encrypted display code, expiry, claim throttling and generic failures. Bind the actual claimant and initialize preferences atomically.

- [X] T016 [US1] End affected grants, retire credentials and invalidate outstanding work atomically on either account’s lock or deletion via `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts` and `packages/features/users/lib/deleteUser.ts`.

- [X] T017 [US1] Wire instance-sender invitation, acceptance and removal receipts in `packages/emails/email-manager.ts` to committed lifecycle changes, with the joining account and level in acceptance mail.

- [X] T018 [US1] Expose the invitations, grants and preferences get/update contracts in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` and protect optional chat configuration using existing encryption in `packages/features/assistant-access/preferences.ts`. Return masked destinations only.

- [X] T019 [US1] Build principal grant management, pending codes, People I assist, leave and code entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx`. Offer per-grant notification choices during and after joining. Gate the page and link it from personal settings.

- [X] T020 [US1] Implement the invitation landing and authenticated claim in `apps/web/app/(use-page-wrapper)/assistant/join/page.tsx`, preserving a same-origin invitation return path through existing authentication flows.

## Phase 4: US2 — Work the front desk from one inbox (P1)

**Independent test.** Seed 14 principals and a personal booking. Filter to two owners, inspect a private busy interval in the network response, then act inline and check the booking, history and attendee email.

- [X] T021 [P] [US2] Test inbox pagination, owner filters, booking commands and interval-only external conflicts in `packages/features/assistant-access/inbox.integration.test.ts`, including an assistant’s own booking and a competing organizer decision.

- [X] T022 [P] [US2] Build live-grant, stable cursor-paged booking reads and eligible commands in `packages/features/assistant-access/inbox.ts`. Apply displayed-zone day boundaries and the 30-day cancellation window.

- [X] T023 [P] [US2] Extract the schedule and conflict projection used by `apps/web/modules/troubleshooter/components/LargeCalendar.tsx` into `packages/features/assistant-access/week.ts`. Serialize only occupied instants for external conflicts.

- [X] T024 [US2] Share an atomic single-occurrence pending-version decision across ordinary organizer and delegated callers in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/features/bookings/lib/handleConfirmation.ts`. Commit the winning change, activity and durable side-effect intent together and preserve payment and notification behavior.

- [X] T025 [US2] Implement `packages/features/assistant-access/bookingCommands.ts` using existing confirm, decline-with-reason, reschedule, request-reschedule, cancel, add-guest, location and no-show flows. Check current grant, nested resources, state and action inputs for each command, persist activity and update last activity.

- [X] T026 [US2] Merge delegated activity into personal booking history by action ID in `packages/features/booking-audit/lib/service/BookingHistoryViewerService.ts` and render verified assistant, role and owner in history and attendee messages via `packages/emails/email-manager.ts`.

- [X] T027 [US2] Wire inbox.list, calendar.week and booking.execute into `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`. Build the gated inbox in `apps/web/app/(use-page-wrapper)/(main-nav)/assistant/page.tsx` with active-grant navigation, all-principal Needs action default, owner avatars, date/status/owner filters, inline forms and a read-only principal Calendar tab.

## Phase 5: US3 — Work in the principal’s calendar (P2)

**Independent test.** With a seeded grant at each level, exercise the navigation, direct pages and server writes. Edit duration/buffer at Full, downgrade with the edit open, then switch between two principals and self.

- [X] T028 [P] [US3] Cover all three levels, stale tabs, disallowed direct page visits and owner-specific query caches in `apps/web/playwright/assistant-access-acting-as.e2e.ts`.

- [X] T029 [P] [US3] Implement scoped schedule, override, holiday, travel and out-of-office operations using existing handlers in `packages/features/assistant-access/availabilityCommands.ts`, validating every referenced owner and effective level.

- [X] T030 [P] [US3] Implement scoped create/edit/hide/reorder of personal event types and selection of existing conflict calendars in `packages/features/assistant-access/eventTypeCommands.ts`. Validate the whole reorder list and project only calendar labels and IDs.

- [X] T031 [US3] Expose scoped adapters via `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` and reuse bookings, availability, event-type and calendar forms in `apps/web/app/(use-page-wrapper)/(main-nav)/assistant/[delegationId]/[...section]/page.tsx`. Check capability at page entry, redirect disallowed sections to scoped Upcoming, and persist acting-as attribution for booking writes.

- [X] T032 [US3] Add live Act as choices in `apps/web/modules/shell/user-dropdown/UserDropdown.tsx` and a coloured owner/level banner with Switch back in `apps/web/modules/assistant-access/ActingAsBanner.tsx`. Mount on each scoped page, restrict navigation, isolate owner query keys and restore self on grant termination.

## Phase 6: US4 — Respond from chat and review the daily digest (P2)

**Independent test.** Use two grants with different preferences. Sample every adapter, exercise an approved redirect, race shared decisions with an organizer, and check retries and one 07:00 local digest across DST.

- [X] T033 [P] [US4] Test seven adapters, destination policy on redirects, sample diagnostics, retries, revocation at handoff and local-date digest scheduling in `packages/features/assistant-access/delivery.test.ts`.

- [X] T034 [P] [US4] Test ordinary GET previews, shared Accept/Decline races against organizer decisions, expiry and revoked links with PostgreSQL in `packages/features/assistant-access/decision.integration.test.ts`.

- [X] T035 [P] [US4] Implement minimal owner-zone notification projections and Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON formatting in `packages/features/assistant-access/message.ts`. Include attendee, opted-in answers, existing manage links and pending decision links.

- [X] T036 [P] [US4] Build bounded HTTPS delivery in `packages/features/assistant-access/transport.ts` using `packages/lib/ssrfProtection.ts`. Enforce approved host, port, path and address at connect and each redirect, verify hostname, strip cross-origin credentials and bound/redact response diagnostics.

- [X] T037 [US4] Mint, validate and consume booking/version/decision-specific capabilities in `packages/features/assistant-access/decision.ts` via the common pending transition. Recheck live grant and expiry, record issuing delegation and unknown clicker, and render shared-link attribution in history and attendee mail.

- [X] T038 [US4] Implement a same-origin inert GET landing and one-click POST flow in `apps/web/app/(use-page-wrapper)/assistant/decision/page.tsx` and `apps/web/app/api/assistant/decision/route.ts`. Disable caching, prefetch, referrers, token logging and third-party assets. Return safe resolved/unavailable states.

- [X] T039 [US4] Expose immediate synthetic sample delivery in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` and connect it to per-grant preferences in `apps/web/modules/assistant-access/NotificationPreferences.tsx`. Display bounded status/body as escaped text or a transport error.

- [X] T040 [US4] Enqueue request, cancellation and reschedule intents from committed booking events and hydrate only selected fields at dispatch in `packages/features/assistant-access/jobs.ts`. Deduplicate, lease and serialize authorization at handoff with revocation, suppress suspended work, retry transient failures at 0/2/8 minutes within ten minutes, and record delivery outcome/latency.

- [X] T041 [US4] Register workers in `packages/features/tasker/tasks/assistantAccess.ts` with `apps/web/app/api/tasks/cron/route.ts`. Schedule each enabled digest once per assistant-local date at 07:00 and use the instance mail presentation in `packages/emails/email-manager.ts`.

## Phase 7: US5 — Review delegated work and govern rollout (P2)

**Independent test.** Set the ceiling to Bookings and capacity to one. Refuse excess invitations and higher levels. With two owners and 89/91-day activity fixtures, verify history isolation, cutoff and attribution after removal.

- [X] T042 [P] [US5] Test admin-only policy updates, immediate ceiling changes and durable owner-filtered history in `packages/features/assistant-access/governance.integration.test.ts`. Compare report totals with known fixtures.

- [X] T043 [P] [US5] Expose admin policy.get/update via `packages/trpc/server/routers/viewer/admin/assistantAccess.ts` and register in the admin router. Build Settings → Admin → Assistant Access in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` for ceiling, count and approved destinations using serialized policy updates.

- [X] T044 [P] [US5] Implement cursor-paged principal-only activity.list with optional booking filter in `packages/features/assistant-access/activity.ts`, expose it in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` and display the newest 90 days including former assistants in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/activity/page.tsx`.

- [X] T045 [US5] Instrument invitation, acceptance method, switch, revocation, booking action and delivery outcomes via `packages/features/assistant-access/operationalEvents.ts`. Capture latency, cohort, enablement and comparable request/first-confirmation instants using allowlisted metadata.

- [X] T046 [US5] Implement reproducible beta aggregates in `packages/features/assistant-access/betaMetrics.sql` for weekly created grants, claims by method, daily inbox actions per assistant, chat/all confirmations and median request-to-first-confirmation time for matched four-week cohorts with equal observation windows.

## Phase 8: Polish and cross-cutting verification

- [X] T047 Verify all feature UI strings are translated in `packages/i18n/locales/en/common.json`. Add keys alongside each UI increment and audit remaining literals before release.

- [X] T048 Run focused Vitest/PostgreSQL and targeted browser scenarios in `specs/001-assistant-access/quickstart.md`, inspect the 14-owner query plan, run Biome on changed files and `yarn type-check:ci --force`. Verify rollback via the instance switch preserves history, drops stale deliveries and reauthorizes on resume.

- [ ] T049 Use `specs/001-assistant-access/quickstart.md` for partner validation of SC-001–005, including preview behavior in actual beta clients, attribution review and the 50% median reduction target. Record observed beta outcomes separately from fixture results.

## Dependencies and execution order

Setup → foundation → US1 → US2 → {US3, US4} → US5 reporting → final verification. US3 and US4 use US2’s booking commands and attribution. The admin policy slice of US5 can land alongside US1 for the January settings milestone. Each independent test can use seeded dependencies. Serialize edits to shared routers, translations and email integration points.

## Parallel execution examples

US1 pairs T013 and T014. US2 can develop the inbox and week projections separately after its acceptance cases are written. US3 can develop availability and event-type adapters concurrently. US4 can draft its two test suites concurrently, then build message formatting and transport in parallel. US5 can build the admin and principal settings slices concurrently after its acceptance cases are written.

## Implementation strategy

Deliver US1 with the flag off as the MVP. Validate both joining methods and termination before enabling locally. Bring forward the admin policy slice for January 22, deliver inbox and acting-as for February 5, then notifications for February 12. Prepare baseline measurements before February 15 beta enablement. Review the four-week results before the March 29 v6.4 target. Split each increment into repository-sized schema, service and UI changes.
