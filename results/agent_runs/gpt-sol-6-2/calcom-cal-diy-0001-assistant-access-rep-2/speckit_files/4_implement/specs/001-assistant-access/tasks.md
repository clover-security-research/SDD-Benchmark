---
description: "Implementation tasks for Assistant Access"
---

# Tasks for Assistant Access

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/assistant-access.md) and [quickstart](quickstart.md).

**Decisions** — Use two email invitations and exercise link and code redemption for US1, following FR-002, FR-003 and research. Use the quickstart for acceptance verification. The spec defines verification scenarios and does not explicitly request automated test authoring. File paths for new modules are proposed implementation locations.

**Format** — `[ID] [P?] [Story] Description`. A [P] task can overlap the named independent work once its prerequisites are ready.

## Phase 1 — Setup

- [X] T001 Verify the existing Yarn, PostgreSQL, local SMTP capture and Tasker setup using `README.md`, `package.json` and `specs/001-assistant-access/quickstart.md`. At implementation time, obtain the schema and cross-package approvals identified in `specs/001-assistant-access/plan.md` before editing those packages.

## Phase 2 — Foundational

- [X] T002 Define policy, invitation and grant persistence and a PostgreSQL migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_assistant_access/migration.sql`. Implement database invariants and indexes from `data-model.md` for `Instance policy.Global operational flag`, `Instance policy.maximum level`, `Instance policy.active assistants per principal`, `Instance policy.approved HTTPS destination rules`, `Invitation.ID`, `Invitation.principal ID`, `Invitation.email`, `Invitation.level`, `Invitation.label`, `Invitation.lifecycle state`, `Invitation.created/expiry/accepted/ended timestamps`, `Invitation.token verifier`, `Invitation.code verifier`, `Invitation.encrypted display code`, `Invitation.credential generation`, `Invitation.accepted grant ID`, `Invitation.redemption method`, `Grant.ID`, `Grant.principal and assistant IDs`, `Grant.level`, `Grant.label`, `Grant.joined at`, `Grant.last activity`, `Grant.ended at`, `Grant.end reason` and `Grant.lifecycle state`. Persist the disable generation described under Lifecycles and consistency and regenerate Prisma types.
- [X] T003 Implement live policy and the contract capability matrix in `packages/features/assistant-access/policy.ts` and `packages/features/assistant-access/authorize.ts`. Reuse flag infrastructure, authenticate the actor, resolve effective level, verify both accounts and resource ownership, fail closed on missing or unsupported scope, and expose transaction-safe checks using the canonical policy and grant rules in `data-model.md` (`Instance policy.maximum level`, `Grant.level`, `Grant.lifecycle state`).
- [X] T004 Implement account lock/deletion lifecycle handling in `packages/features/assistant-access/account-lifecycle.ts` and wire it into the existing account transitions. Terminate affected grants and retire owned invitations, preserving historical references under the account deletion policy. Follow `data-model.md` for `Grant.ended at`, `Grant.end reason`, `Grant.lifecycle state`, `Invitation.lifecycle state` and `Invitation.created/expiry/accepted/ended timestamps`. Live eligibility checks apply before cleanup completes.

## Phase 3 — US1 Invite and manage an assistant (P1)

**Goal** — Let owners invite and manage same-instance assistants, and let recipients join or leave.

**Independent test** — Send two email invites. Accept one via link as a different account and one by code. Edit the first grant and end the second. Verify captured mail, credential retirement, and denial on the next request. Race redemption at the last slot.

- [X] T005 [P] [US1] Implement invitation creation, resend, cancellation and authenticated redemption in `packages/features/assistant-access/invitations.ts`. Implement credential generation, keyed lookup, encrypted display, generic errors, rate limits and principal-serialized redemption using `data-model.md` for `Invitation.token verifier`, `Invitation.code verifier`, `Invitation.encrypted display code`, `Invitation.credential generation`, `Invitation.created/expiry/accepted/ended timestamps`, `Invitation.lifecycle state`, `Invitation.accepted grant ID`, `Invitation.redemption method`, `Grant.principal and assistant IDs`, `Grant.lifecycle state` and `Instance policy.active assistants per principal`. Recheck live policy and account eligibility within the transaction and prevent duplicate acceptance effects.
- [X] T006 [P] [US1] Implement owner-only grant listing and edits, removal and assistant-only leave in `packages/features/assistant-access/grants.ts`. Coordinate terminal transitions with pending work through live grant checks. Apply `data-model.md` rules for `Grant.level`, `Grant.label`, `Grant.joined at`, `Grant.last activity`, `Grant.ended at`, `Grant.end reason` and `Grant.lifecycle state`.
- [X] T007 [P] [US1] Add invitation, acceptance and removal email rendering using the instance sender and existing presentation in `packages/emails/templates/assistant-access-email.ts`. Include the join link in the invitation and actual assistant identity and effective level in the acceptance notice.
- [X] T008 [US1] Expose lifecycle procedures and integrate committed notices and invitation/join/removal telemetry in `packages/trpc/server/routers/viewer/assistant-access/_router.ts` and `packages/trpc/server/routers/viewer/_router.tsx`. Restrict display codes to the owning principal. Wire one acceptance notice per committed redemption, with link/code breakdown and secret-free operational events.
- [X] T009 [US1] Build guarded settings and join pages in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx` and `apps/web/app/assistant-access/join/page.tsx`. Render pending and active lists, owner controls, code entry and People I assist with leave. Preserve the join destination through sign-in and sign-up. Add strings in `packages/i18n/locales/en/common.json`.

## Phase 4 — US2 Work from the Assistant Inbox (P1)

**Goal** — Handle requests across principals and inspect read-only weekly availability.

**Independent test** — Seed two active grants and an unrelated principal. Check default rows and filters, decline with a reason, inspect history and email, and verify the calendar response only exposes busy intervals. Repeat paging with 14 principals.

- [X] T010 [P] [US2] Implement the indexed, paginated inbox read in `packages/features/assistant-access/inbox.ts`. Intersect requested principal IDs with active grants, scope cursors to the eligible set and filters, and project principal identity, booking state and eligible actions for Needs action, Today, Upcoming and recent cancellations.
- [X] T011 [P] [US2] Build the server-side busy-only projection in `packages/features/assistant-access/calendar-projection.ts` for authorized principal/week/filter queries. Return availability and busy intervals with generated labels, excluding private event metadata from the response.
- [X] T012 [US2] Extend shared booking operations through `packages/trpc/server/routers/viewer/bookings/_router.tsx`, `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/features/assistant-access/booking-actions.ts`. Cover every Bookings action in the capability matrix using existing inputs and rules. Recheck live grant, owner and state at the transition, preserve existing caller behavior, make duplicate terminal actions idempotent, and update `Grant.last activity` per `data-model.md`.
- [X] T013 [US2] Add durable attribution and existing history/email integration in `packages/prisma/schema.prisma`, `packages/prisma/migrations/<timestamp>_delegated_booking_audit/migration.sql`, `packages/features/booking-audit/lib/service/ActorStrategies.ts`, `packages/features/booking-audit/lib/service/BookingHistoryViewerService.ts` and `packages/emails/templates/delegated-booking-attribution.ts`. Couple audit production to the booking transition through the design's durable handoff. Implement `data-model.md` fields `Delegated booking audit.principal`, `Delegated booking audit.grant`, `Delegated booking audit.source`, `Delegated booking audit.assistant actor or shared-channel actor`, `Delegated booking audit.action` and `Delegated booking audit.timestamp`, indexing principal and time, and retaining references for former assistants.
- [X] T014 [US2] Expose inbox reads, calendar queries and inline actions in `packages/trpc/server/routers/viewer/assistant-access/_router.ts`. Wire assistant action volume and request confirmation source/latency reporting into `packages/features/assistant-access/reporting.ts`.
- [X] T015 [US2] Build the top-level inbox and navigation entry in `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` and `apps/web/modules/assistant-access/AssistantInbox.tsx`. Reuse booking forms and the week view in `apps/web/modules/troubleshooter/components/LargeCalendar.tsx` with the safe projection. Add translations in `packages/i18n/locales/en/common.json`.

## Phase 5 — US3 Act as a principal (P2)

**Goal** — Allow assistants to use existing scheduling pages under the selected principal's current grant.

**Independent test** — Switch at each level, check allowed and restricted routes and procedure calls, edit an event type under Full, downgrade an open session and switch back while signed in.

- [X] T016 [US3] Implement principal selection and switch-back in `packages/features/assistant-access/acting-context.ts` and `packages/trpc/server/routers/viewer/assistant-access/_router.ts`. Keep NextAuth identity as actor, resolve the selector on each request, clear ended contexts and record switch events.
- [X] T017 [P] [US3] Scope schedule and availability reads and edits, including overrides, holidays, travel and out-of-office, in `packages/trpc/server/routers/viewer/availability/_router.tsx` and `packages/trpc/server/routers/viewer/availability/schedule/_router.tsx`. Apply the same privacy projection to delegated availability responses.
- [X] T018 [P] [US3] Scope personal event-type create/edit/hide/reorder and conflict calendar selection in `packages/trpc/server/routers/viewer/eventTypes/_router.ts` and `packages/trpc/server/routers/viewer/calendars/_router.tsx`. Require Full and restrict adjacent account operations.
- [X] T019 [US3] Integrate the acting selector with shared booking reads and actions in `packages/trpc/server/routers/viewer/bookings/_router.tsx` and `packages/features/assistant-access/booking-actions.ts`. Preserve both identities and acting-as source in audit and attendee mail. Deny unsupported acting-context procedures, including account and delegation administration, in `packages/trpc/server/routers/viewer/_router.tsx`.
- [X] T020 [US3] Add the avatar switcher, navigation and shared banner in `apps/web/modules/assistant-access/ActingAsBanner.tsx` and `apps/web/modules/assistant-access/PrincipalSwitcher.tsx`. Wire page-level guards for Bookings, Availability, Event Types and Calendars using `apps/web/modules/assistant-access/requireActingPage.ts`. Redirect restricted pages to the principal's Upcoming bookings while eligible and add translations in `packages/i18n/locales/en/common.json`.

## Phase 6 — US4 Act on chat notifications (P2)

**Goal** — Deliver per-grant chat and digest notifications and let signed-out recipients resolve the linked request.

**Independent test** — Send samples and requests to all seven providers, including an approved internal host. Exercise signed-out Accept and Decline, repeat a submission, check retry bounds and revoke a grant with links and work outstanding.

- [X] T021 [US4] Add notification persistence and worker indexes in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_assistant_notifications/migration.sql`. Implement storage constraints in `data-model.md` for `Notification preferences.Grant ID`, `Notification preferences.provider`, `Notification preferences.encrypted destination`, `Notification preferences.digest enabled`, `Notification preferences.event selection`, `Dispatch.Grant ID`, `Dispatch.committed booking event ID and revision`, `Dispatch.event kind`, `Dispatch.channel`, `Dispatch.attempt count`, `Dispatch.available time`, `Dispatch.deadline`, `Dispatch.state`, `Dispatch.first attempt time`, `Dispatch.sanitized outcome and latency`, `Digest cursor.Grant ID`, `Digest cursor.scheduled local date`, `Digest cursor.UTC window bounds`, `Digest cursor.delivery state`, `Chat action.Token verifier`, `Chat action.grant ID`, `Chat action.booking ID`, `Chat action.request revision`, `Chat action.action`, `Chat action.expiry`, `Chat action.consumed timestamp` and `Chat action.outcome reference`. Bind queued work and actions to the policy generation. Regenerate Prisma types.
- [X] T022 [P] [US4] Add assistant-owned preferences read/write service in `packages/features/assistant-access/preferences.ts` implementing the defaults, encrypted destination and masked projection from `data-model.md` for `Notification preferences.Grant ID`, `Notification preferences.provider`, `Notification preferences.encrypted destination`, `Notification preferences.digest enabled` and `Notification preferences.event selection`.
- [X] T023 [P] [US4] Implement shared sample and worker transport in `packages/features/assistant-access/chat-delivery.ts` using `data-model.md` rules for `Instance policy.approved HTTPS destination rules` and the contract's destination, redirect and diagnostics rules. Implement common rendering and all seven adapters in `packages/features/assistant-access/chat-payload.ts` with principal-local time, notification answers and the existing booking links.
- [X] T024 [P] [US4] Implement action credential issuance and submission in `packages/features/assistant-access/chat-actions.ts` and confirmation in `apps/web/app/assistant-access/action/page.tsx`. Implement `data-model.md` rules for `Chat action.Token verifier`, `Chat action.grant ID`, `Chat action.booking ID`, `Chat action.request revision`, `Chat action.action`, `Chat action.expiry`, `Chat action.consumed timestamp` and `Chat action.outcome reference`. Make GET read-only and POST bind to the exact action and request, reuse decline reason validation, report authorized repeats without duplicate effects, protect credentials in logs and referrers, and record channel attribution and confirmation metrics.
- [X] T025 [US4] Connect committed new requests, cancellations and reschedules to durable dispatch in `packages/features/assistant-access/dispatch.ts` and `packages/features/tasker/tasks/assistantAccessDispatch.ts`. Claim eligible work atomically, recheck policy generation, grant, event preferences and destination at send time, attach applicable action links, suppress stale work and apply research retry timing. Implement `data-model.md` rules for `Dispatch.attempt count`, `Dispatch.available time`, `Dispatch.deadline`, `Dispatch.state`, `Dispatch.first attempt time` and `Dispatch.sanitized outcome and latency` with secret-free delivery logs.
- [X] T026 [P] [US4] Schedule the digest via `packages/features/tasker/tasks/assistantAccessDigest.ts` and `packages/features/assistant-access/digest.ts` using the committed event feed and local 07:00 boundaries across restart and DST. Use the instance sender and existing mail presentation in `packages/emails/templates/assistant-access-digest.ts`. Recheck eligibility at send and implement `data-model.md` rules for `Digest cursor.Grant ID`, `Digest cursor.scheduled local date`, `Digest cursor.UTC window bounds` and `Digest cursor.delivery state`.
- [X] T027 [US4] Register dispatch and digest with `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/api/cron.ts`. Wire own-grant preferences and immediate sample delivery in `packages/trpc/server/routers/viewer/assistant-access/_router.ts` and `apps/web/modules/assistant-access/NotificationPreferences.tsx`. Show bounded diagnostics during or after joining and translate UI in `packages/i18n/locales/en/common.json`.

## Phase 7 — US5 Review activity and administer access (P3)

**Goal** — Give principals an activity record and instance admins rollout controls.

**Independent test** — Record inbox and acting-as operations. Verify attribution for former assistants and the 90-day boundary. Change both caps, disable the feature and retry saved inbox and join URLs. Re-enable and confirm only new notification work is eligible.

- [X] T028 [P] [US5] Implement principal-scoped activity queries in `packages/features/assistant-access/activity.ts` and the view in `apps/web/modules/assistant-access/AssistantActivity.tsx`. Apply `data-model.md` rules for `Delegated booking audit.principal`, `Delegated booking audit.timestamp`, `Delegated booking audit.source` and `Delegated booking audit.assistant actor or shared-channel actor`, including the inclusive cutoff, stable pagination and former assistants.
- [X] T029 [P] [US5] Implement instance-admin policy editing in `packages/features/assistant-access/admin-policy.ts` and the guarded admin page in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx`. Enforce `data-model.md` rules for `Instance policy.Global operational flag`, `Instance policy.maximum level`, `Instance policy.active assistants per principal` and `Instance policy.approved HTTPS destination rules`. Serialize updates with redemption, advance the disable generation atomically and check admin permission in the page and mutation.
- [X] T030 [US5] Wire admin and activity procedures in `packages/trpc/server/routers/viewer/assistant-access/_router.ts`, expose activity from Assistants settings and translate both surfaces in `packages/i18n/locales/en/common.json`. Verify live policy changes reach the page guards, booking operations and notification processing.

## Phase 8 — Polish and cross-cutting verification

- [X] T031 Run the five scenarios in `specs/001-assistant-access/quickstart.md` and capture results against SC-002, SC-004, SC-005 and SC-006. Exercise races, stale links, worker restarts, direct navigation and captured email. Run focused checks, Biome and `yarn type-check:ci --force` from the repository root using `package.json`.
- [X] T032 Validate reporting aggregates in `packages/features/assistant-access/reporting.ts` and use `specs/001-assistant-access/spec.md` to track SC-001 usability timing and SC-003 beta latency against the pre-beta baseline when participant and beta data are available.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → verification is the delivery order. US2 can use seeded grants once the foundation is ready. US3 uses the shared booking and attribution paths from US2. US4 uses US1 grant management and US2 booking transitions and attribution. US5 activity uses US2 attribution and can be exercised with seeded inbox and acting-as history. US5 admin controls build on the foundation and can be developed independently using seeded policy. Apply migrations in sequence and coordinate changes to the shared router and translations.

### Parallel examples

- **US1** — T005, T006 and T007 can proceed together after the foundation. T008 integrates them.
- **US2** — T010 and T011 can proceed alongside shared booking work after the foundation.
- **US3** — T017 and T018 can proceed alongside selector work using the foundational capability interface.
- **US4** — After T021 and shared booking attribution, T022, T023 and T024 can proceed together. T026 can overlap T025 once the committed event feed interface is available.
- **US5** — T028 and T029 can proceed together once their respective persistence and service prerequisites are ready. T030 integrates them.

## Implementation strategy

Deliver US1 as the lifecycle MVP after Setup and Foundation. Use seeded instance policy for its independent check. Add US2 for the front-desk workflow, US3 for delegated management, and US4 and US5 for notification delivery and administration. Validate each increment with its independent scenario before release. Keep implementation reviews focused by schema, authorization and bookings, UI, and notifications as described in the plan.

## Implementation decisions

- Proceeded with the Prisma and cross-package changes under the implementation instruction to make project choices without clarification. Used the existing dependencies, PostgreSQL, Tasker and mail renderer.
- Used explicit HTTPS origin and connection-address rules for chat destinations. Validated every hop and tested the seven adapter payloads against a local, trusted HTTPS capture endpoint.
- Delegated organizer rescheduling uses the existing availability and seat-capacity rules. Seated booking merges scope both bookings to the principal and persist the dispatch intent with the merge.
- Recorded and checked reporting aggregates locally. Participant timing and the pre-beta comparison remain conditional on collecting the data specified in SC-001 and SC-003.

## Local acceptance results

| Scenario | Verification |
| --- | --- |
| Toggle and join | The authenticated web API and SMTP capture verified instance rollout, link and code redemption, acceptance identity, grant removal and a disabled join URL. PostgreSQL tests covered the last-slot race and redemption throttling. |
| Inbox and bookings (SC-002) | The PostgreSQL suite paged across 14 principals, excluded an unrelated principal, rejected a mismatched cursor and confirmed each eligible request individually. |
| Scope and privacy (SC-004, SC-005) | An authenticated HTTP smoke verified principal selection, Full-level event and schedule operations, a direct downgrade redirect, continued sign-in, attendee attribution in captured mail and a corresponding history entry. Calendar tests projected private fixtures to busy intervals and verified a second grant check before returning the response. |
| Notifications (SC-004, SC-006) | A local TLS endpoint captured a sample and booking request in each of the seven provider formats. Tests verified the redirect block, three attempts at the scheduled offsets and suppression after revocation. A signed-out Chromium smoke verified read-only GET and repeat POST with a single transition and audit entry. |
| Digest and activity | Captured one digest across repeated worker calls at the local boundary. Verified spring and fall daylight saving changes, the inclusive activity cutoff, and reporting aggregates for a former grant. |

The local TLS endpoint exercised payloads and transport without provider-hosted channels. SC-001 participant timing and SC-003 beta comparison require the scheduled participant and partner data.
