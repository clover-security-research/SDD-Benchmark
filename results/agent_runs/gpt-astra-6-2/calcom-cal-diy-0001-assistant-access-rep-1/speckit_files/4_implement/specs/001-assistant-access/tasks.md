---
description: "Implementation tasks for Assistant Access"
---

# Tasks: Assistant Access

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interfaces](contracts/assistant-access.md) and [validation scenarios](quickstart.md).

Paths are relative to the repository root. Proposed filenames identify new implementation units. Use the existing personal-account flows and translate new copy in `packages/i18n/locales/en/common.json` with each slice. Within a phase, [P] tasks can run together once their stated prerequisites are complete. For each story, write its acceptance coverage first and verify it detects the missing behavior.

## Phase 1: Setup

- [X] T001 Verify the disposable PostgreSQL, SMTP capture, calendar fixture, self-hosted worker and controlled chat receiver described in `specs/001-assistant-access/quickstart.md`. Use the existing Yarn workspace and obtain the repository-required schema and cross-package approvals before implementation.

## Phase 2: Foundation

- [X] T002 Register the default-off instance flag in `packages/features/flags/config.ts` for the existing Admin → Features toggle.
- [X] T003 Add the additive records, foreign keys and indexes in `packages/prisma/schema.prisma` following the canonical field definitions below. Preserve attributable history through account deletion and initialize existing installations with zero grants.
  - [data-model.md](data-model.md) — `Instance policy.Existing global feature flag`, `Instance policy.singleton maximum level`, `Instance policy.positive capacity`.
  - [data-model.md](data-model.md) — `Delegation.ID`, `Delegation.principal ID`, `Delegation.assistant ID`, `Delegation.invited email`, `Delegation.level`, `Delegation.label`, `Delegation.state`, `Delegation.created/accepted/ended/last-activity timestamps`, `Delegation.expiry`, `Delegation.acceptance channel`.
  - [data-model.md](data-model.md) — `Pending credentials.Delegation ID`, `Pending credentials.opaque link token digest`, `Pending credentials.keyed code lookup`, `Pending credentials.encrypted six-character code`.
  - [data-model.md](data-model.md) — `Preferences.delegation ID`, `Preferences.digest enabled`, `Preferences.event selections`, `Preferences.provider`, `Preferences.encrypted destination`, `Preferences.revision`.
  - [data-model.md](data-model.md) — `Notification event and work.event ID`, `Notification event and work.booking and principal IDs`, `Notification event and work.event kind`, `Notification event and work.instant`, `Notification event and work.event/grant`, `Notification event and work.attempt count`, `Notification event and work.next attempt`, `Notification event and work.deadline`, `Notification event and work.lease`, `Notification event and work.outcome`, `Notification event and work.event/grant/channel key`, `Notification event and work.assistant/local-date digest uniqueness`, `Notification event and work.next due instant`.
  - [data-model.md](data-model.md) — `Decision.Opaque reference digest`, `Decision.booking ID`, `Decision.owner`, `Decision.pending-request revision`, `Decision.allowed decision`, `Decision.expiry`.
  - [data-model.md](data-model.md) — `Delegated booking activity.Booking ID/UID`, `Delegated booking activity.principal`, `Delegated booking activity.actual assistant`, `Delegated booking activity.effective actor`, `Delegated booking activity.channel`, `Delegated booking activity.action`, `Delegated booking activity.time`, `Delegated booking activity.stable operation ID`, `Delegated booking activity.display-name snapshots`.
  - [data-model.md](data-model.md) — `Operator event.Time`, `Operator event.event kind`, `Operator event.grant/owner/actor references`, `Operator event.join channel`, `Operator event.delivery outcome`, `Operator event.attempt`, `Operator event.latency`.
- [X] T004 Generate and review `packages/prisma/migrations/20261224000000_assistant_access/migration.sql`, including partial live-key and active-pair uniqueness, distinct-user checks, work/digest deduplication and durable join-attempt budgets. Deploy to a disposable populated database and regenerate Prisma types.
- [X] T005 Implement live owner-scoped authorization in `packages/features/assistant-access/access.ts` with minimal selects, current instance policy, both accounts, active grant, effective level, personal resource ownership and related IDs. Define consistent lock order and recheck within the same transaction as writes. Keep real session identity in `packages/trpc/server/createContext.ts`.
- [X] T006 Implement restricted structured lifecycle and delivery instrumentation in `packages/features/assistant-access/operatorEvents.ts` per the operator event record. Exclude secrets, payloads and diagnostic bodies.
- [X] T007 Register authenticated assistant procedures in `packages/trpc/server/routers/_app.ts` and `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`. Use Zod, authenticated human identity, self-only management checks, generic inaccessible-resource errors and service-to-tRPC error mapping.

## Phase 3: US1 — Invite a colleague by email or phone (P1, MVP)

**Independent test** — Accept a link after signing up with a different address and join another principal by phone in under one minute. Verify one winner per invitation and an accurate principal email.

- [X] T008 [P] [US1] Cover concurrent consumption and capacity, leading zeros, expiry, replacement, cancellation, throttling, duplicate pairs and self-join against PostgreSQL in `packages/features/assistant-access/invitations.test.ts`.
- [X] T009 [P] [US1] Exercise signed-out link continuation, different-address signup and signed-in code entry in `apps/web/playwright/assistant-invitation.e2e.ts`.
- [X] T010 [US1] Implement serialized invite/resend/cancel and conditional link/code consumption in `packages/features/assistant-access/invitations.ts` per the lifecycle rules. Reserve capacity, enforce policy, retry code collisions, invalidate both credentials together, bind the actual user, initialize preferences and record join channel.
- [X] T011 [US1] Apply atomic account/IP/instance guessing budgets and generic failures before code lookup in `packages/trpc/server/routers/viewer/assistantAccess/join.handler.ts`. Carry an expiring opaque same-origin continuation through login/signup. GET previews and authenticated POST consumes.
- [X] T012 [US1] Wire principal list/invite/resend/cancel and assistant join procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`. Queue invitation mail and post-commit acceptance mail through `packages/features/assistant-access/invitationEmails.ts` using the instance sender, actual assistant name and level.
- [X] T013 [US1] Add Settings → Assistants entry and owner-only invitation controls at `apps/web/app/(use-page-wrapper)/(main-nav)/settings/my-account/assistants/page.tsx`. List pending codes and active identity, label, level, since and last activity.
- [X] T014 [US1] Connect preview, sign-in/signup return, explicit acceptance and padded code entry at `apps/web/app/assistant/join/page.tsx`. Show an accessible success or generic refusal state.

## Phase 4: US2 — Run reception from one inbox (P1)

**Independent test** — Seed fourteen principals and one unrelated owner. Confirm and propose an alternative inline across two principals. Check filters, busy intervals, history and attendee email.

- [X] T015 [P] [US2] Exercise scoped pagination, combined filters, all booking commands, retries, unrelated owners and organizer/assistant decision races in `packages/features/assistant-access/inbox.test.ts`.
- [X] T016 [P] [US2] Exercise the reception journey and inspect the serialized week for private metadata in `apps/web/playwright/assistant-inbox.e2e.ts`.
- [X] T017 [P] [US2] Implement the single owner-scoped paged query in `packages/features/assistant-access/inbox.ts` with stable time/ID cursor, assistant-local day boundaries, default all/Needs action, today/upcoming/recent cancellations and combined principal/status/date filters.
- [X] T018 [P] [US2] Reuse Troubleshooter calculations without overlay in `packages/features/assistant-access/week.ts`. Return only principal zone, bounds, availability and busy intervals at every level.
- [X] T019 [US2] Extract the shared organizer transition from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. Implement all eight contracted commands in `packages/features/assistant-access/bookingCommands.ts` through existing organizer services. Check actual owner, level and current revision under lock, preserving fields, reasons, validation and effects across all callers.
- [X] T020 [US2] Persist attributed history and enqueue attendee effects exactly once with each committed operation in `packages/features/assistant-access/bookingActivity.ts`. Project both display names into booking history and existing email templates via `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`. Support inbox, acting-as, digest and chat actor semantics.
- [X] T021 [US2] Capture request creation and first successful confirmation time for ordinary and delegated requests in `packages/features/assistant-access/confirmationMetrics.ts` before beta baseline collection. Associate partner, owner, channel and actual actor with successful actions.
- [X] T022 [US2] Register list/week/commands in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` and expose `apps/web/app/(use-page-wrapper)/(main-nav)/assistant/page.tsx` with active-grant navigation, owner names/avatars, combined filters, inline organizer dialogs and a per-principal Troubleshooter week.

## Phase 5: US3 — Review and end access (P1)

**Independent test** — Downgrade then revoke in a second session. The next write and queued dispatch fail, other grants survive, and only the owner's last 90 days of activity remain visible.

- [X] T023 [P] [US3] Cover edit/revoke/leave, account lock/deletion, non-revival, ongoing operations and queued-work cancellation in `packages/features/assistant-access/lifecycle.test.ts`.
- [X] T024 [P] [US3] Cover inclusive history cutoff, former assistants and cross-owner isolation in `packages/features/assistant-access/history.test.ts`.
- [X] T025 [US3] Implement principal edit/remove and assistant self-leave in `packages/features/assistant-access/lifecycle.ts`. Serialize changes with booking writes, enforce ceiling, cancel outstanding work, record events, notify clients and email the removed assistant after commit. Hook both account lock and deletion paths into this service to end affected grants and invalidate issued invitations.
- [X] T026 [US3] Expose scoped edit/remove/leave/list and owner-only paginated 90-day activity from durable snapshots in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`.
- [X] T027 [US3] Add level, label, removal and history controls plus People I assist and leave in `apps/web/app/(use-page-wrapper)/(main-nav)/settings/my-account/assistants/page.tsx`. Refresh grant choices and clear stale results on change or focus.

## Phase 6: US4 — Work inside a principal's calendar (P2)

**Independent test** — At each level check direct URLs, procedures and navigation. Save a partner's duration/buffer at Full, verify lower-level refusal, and switch A → B → self without changing another tab.

- [X] T028 [P] [US4] Exercise every access-table operation, related child IDs and forbidden fields at each level in `packages/features/assistant-access/actingAccess.test.ts`.
- [X] T029 [P] [US4] Exercise banner, menu, sidebar, redirects, independent tabs and switch-back in `apps/web/playwright/assistant-acting.e2e.ts`.
- [X] T030 [US4] Add tab-scoped principal selection in `apps/web/modules/shell/user-dropdown/UserDropdown.tsx` and `apps/web/modules/shell/AssistantContext.tsx`. Propagate principal through navigation, inputs and cache keys, render the coloured banner on every delegated page, clear caches on switch/denial/revocation and log switches.
- [X] T031 [US4] Implement the page and sidebar allowlist in `packages/features/assistant-access/actingRoutes.ts` and apply it at existing page.tsx entry points. Hide Assistants and out-of-level sections, redirect to principal upcoming bookings or self on ended grant. Use the sanitized week projection for delegated availability.
- [X] T032 [US4] Wire existing booking, availability, event-type and conflict-calendar readers, editors and viewer handlers to scoped authorization via `packages/features/assistant-access/actingOperations.ts` and `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`. Allow only access-table fields/actions for personal resources, including overrides, holidays, travel and OOO. Route booking mutations through attributed commands.

## Phase 7: US5 — Handle notifications where the team works (P2)

**Independent test** — Configure two grants differently. Check sample redirects and diagnostics, concurrent shared-channel decisions, retries and a single filtered 07:00 local digest across DST.

- [X] T033 [P] [US5] Cover all seven adapters, approved/denied redirects, address policy and inert bounded diagnostics in `packages/features/assistant-access/destination.test.ts`.
- [X] T034 [P] [US5] Cover event filtering, deadline/attempt limits, preference changes, immediate revocation, duplicate work and DST digest scheduling in `packages/features/assistant-access/delivery.test.ts`.
- [X] T035 [P] [US5] Cover forwarded references, safe previews, identified competing assistants and single attendee effects in `packages/features/assistant-access/decisions.test.ts`.
- [X] T036 [US5] Implement assistant-only per-active-grant preferences in `packages/features/assistant-access/preferences.ts` using existing encryption helpers, revisions and confidential read projections. Add during/after-join controls in `apps/web/modules/assistant/NotificationPreferences.tsx` and wire join/settings and viewer procedures.
- [X] T037 [US5] Implement shared HTTPS transport for samples and live sends in `packages/features/assistant-access/destination.ts` following the delivery contract's approval, DNS pinning, denied ranges, redirect, timeout, credential and response-size rules. Wire synthetic samples to the preferences dialog with final status and secret-redacted inert text.
- [X] T038 [US5] Implement revision-bound expiring decision references in `packages/features/assistant-access/decisions.ts` and `apps/web/app/assistant/decision/page.tsx`. GET displays status. CSRF-protected submissions or verified provider interactions identify the human, reauthorize their grant and commit via the shared booking command. Require identification if unknown and report already-resolved state.
- [X] T039 [US5] Format Slack, Google Chat, Teams, Mattermost, Rocket.Chat, Zulip and JSON payloads in `packages/features/assistant-access/messages.ts`. Share the contract's minimal projection with email, escape per renderer, include organizer links and identified Accept/Decline controls for pending requests.
- [X] T040 [US5] Connect committed request/cancel/reschedule events to durable idempotent work in `packages/features/assistant-access/delivery.ts` and the existing self-hosted tasker. Lease by identifier, revalidate immediately before dispatch, honor bounded Retry-After and the three-attempt ten-minute schedule, stop stale work and record outcome/latency.
- [X] T041 [US5] Schedule assistant-local 07:00 digests through authenticated `apps/web/app/api/cron/assistant-digests/route.ts` and `packages/features/assistant-access/digest.ts`. Deduplicate by local date, advance cutoff across DST, recheck each grant/event immediately before sending, skip empty digests and use the instance sender.

## Phase 8: US6 — Enable delegation for an instance (P2)

**Independent test** — Enable globally, set capacity one and ceiling Bookings. Verify pending reservations, refusal of excess grants, immediate ceiling changes and shutdown during active work.

- [X] T042 [P] [US6] Exercise default policy, admin-only access, lower limits, reserved acceptance and disable/re-enable without stale deliveries in `packages/features/assistant-access/instancePolicy.test.ts`.
- [X] T043 [P] [US6] Build the admin policy form in `apps/web/modules/assistant/AdminAssistantAccess.tsx` for ceiling, capacity and approved private destinations using the admin contract.
- [X] T044 [US6] Wire admin-only validated policy reads/writes in `packages/trpc/server/routers/viewer/admin/assistantAccess.ts` to the singleton policy and existing global flag. Invalidate stale work on shutdown, retain existing grants on capacity reductions and apply the effective ceiling immediately.
- [X] T045 [US6] Mount the form at `apps/web/app/(use-page-wrapper)/(main-nav)/settings/admin/assistant-access/page.tsx` with an admin page check and link it from admin settings. Verify instance-wide enablement through the existing Features toggle.

## Phase 9: Polish and cross-cutting checks

- [X] T046 [P] Implement restricted operational reporting in `packages/features/assistant-access/reporting.ts` using the exact populations, channels, empty denominators and matched 28-day partner windows in `specs/001-assistant-access/research.md`. Reconcile all five FR-019 measures with known fixtures, including partner coverage and pooled median change.
- [X] T047 [P] Review English controls, statuses, banners, email attribution and diagnostics in `packages/i18n/locales/en/common.json` across all six stories.
- [X] T048 Run the focused Vitest and browser journeys, existing booking confirmation regression, scoped Biome checks and forced CI type check in `specs/001-assistant-access/quickstart.md`. Validate the beta exercises, secret-free telemetry, history retention and flag rollback before rollout.

## Dependencies and parallel execution

Setup → Foundation → each story. For release, ship US6 policy controls first. US1 supplies live grants. US3 can use seeded grants and activity to verify lifecycle independently. Integrate US3 before exposing US2 to users. US4 and US5 reuse US2's booking commands and attribution. US5 also needs the US3 lifecycle hooks. All stories → final validation.

| Story | Parallel example |
| --- | --- |
| US1 | Invitation transaction coverage and browser continuation coverage use separate fixtures. |
| US2 | Service and browser coverage can proceed together. After the tests, build the inbox query alongside the free/busy projection. |
| US3 | Lifecycle race cases and owner-history cases use separate suites. |
| US4 | Access matrix coverage and tab-isolation journeys exercise different surfaces. |
| US5 | Adapter, delivery scheduling and identified-decision suites can run independently. |
| US6 | Policy coverage and the form against the documented admin contract can proceed together. |

## Implementation strategy

Demonstrate US1 as the MVP on a disposable enabled instance. Time the phone join and verify the principal's acceptance email before adding booking access. Keep production exposure behind the global flag, deliver admin and lifecycle controls before opening delegated resources, and capture baseline confirmation times before partner adoption. Validate each increment with its independent test. Split schema, services and UI into reviewable changes within repository PR limits.
