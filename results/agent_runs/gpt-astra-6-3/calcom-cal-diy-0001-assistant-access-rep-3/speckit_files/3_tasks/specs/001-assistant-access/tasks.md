# Tasks: Assistant Access

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

Paths are repository-relative. [P] marks independent work within a ready group. Story numbers follow the spec. Use the independent checks below as acceptance criteria with quickstart fixtures. No separate automated test authoring was requested.

## Phase 1: Setup

- [ ] T001 Prepare isolated PostgreSQL, clock, SMTP capture, mock chat and local environment per specs/001-assistant-access/quickstart.md using .env.example and immutable Yarn installation. Keep secrets local.
- [ ] T002 Map existing organizer writes and account lifecycle callers starting at packages/trpc/server/routers/viewer/bookings/confirm.handler.ts and packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts. Identify transaction boundaries and obtain repository approvals before schema or cross-package changes.

## Phase 2: Foundational prerequisites

- [ ] T003 Register the global disabled slug in packages/features/flags/config.ts and exclude targeted overrides.
- [ ] T004 Define policy, relationships, invitation storage and throttling in packages/prisma/schema.prisma per data-model.md `AssistantPolicy.maxLevel`, `AssistantPolicy.maxSeats`, `AssistantPolicy.revision`, `AssistantPolicy.enabled generation`, `AssistantPolicy.updatedBy`, `AssistantPolicy.updatedAt`, `Feature.enabled`, `Delegation.principalId`, `Delegation.assistantId`, `Delegation.invitedEmail`, `Delegation.label`, `Delegation.level`, `Delegation.state`, `Delegation.createdAt`, `Delegation.expiresAt`, `Delegation.acceptedAt`, `Delegation.joinMethod`, `Delegation.endedAt`, `Delegation.endReason`, `Delegation.lastActivityAt`, `Delegation.revision`, `InvitationSecret.delegationId`, `InvitationSecret.linkDigest`, `InvitationSecret.codeDigest`, `InvitationSecret.encryptedCode`, `InvitationSecret.generation`, `ClaimAttempt.keyed subject`, `ClaimAttempt.window`, `ClaimAttempt.count`.
- [ ] T005 Add preferences, event outbox, delivery and decision records to packages/prisma/schema.prisma per data-model.md `AssistantPreference.delegationId`, `AssistantPreference.provider`, `AssistantPreference.encrypted destination and auth`, `AssistantPreference.destinationRevision`, `AssistantPreference.requests`, `AssistantPreference.cancellations`, `AssistantPreference.reschedules`, `AssistantPreference.digest`, `AssistantPreference.cursor`, `AssistantPreference.lastLocalDate`, `NotificationEvent.eventId`, `NotificationEvent.booking UID`, `NotificationEvent.request revision`, `NotificationEvent.owner`, `NotificationEvent.category`, `NotificationEvent.occurredAt`, `NotificationEvent.minimal protected message snapshot`, `AssistantDelivery.grant`, `AssistantDelivery.event or digest window`, `AssistantDelivery.channel`, `AssistantDelivery.generation`, `AssistantDelivery.destinationRevision`, `AssistantDelivery.dueAt`, `AssistantDelivery.attempts`, `AssistantDelivery.leaseUntil`, `AssistantDelivery.status`, `AssistantDelivery.dedupeKey`, `DecisionToken.tokenDigest`, `DecisionToken.delivery`, `DecisionToken.grant`, `DecisionToken.booking UID`, `DecisionToken.request revision`, `DecisionToken.action`, `DecisionToken.generation`, `DecisionToken.resolvedAt`.
- [ ] T006 Add booking revision and historical, operational and baseline records in packages/prisma/schema.prisma per data-model.md `AssistantActivity.delegationId`, `AssistantActivity.principalId`, `AssistantActivity.assistantId`, `AssistantActivity.name snapshots`, `AssistantActivity.booking UID`, `AssistantActivity.operationId`, `AssistantActivity.action`, `AssistantActivity.source`, `AssistantActivity.actorId`, `AssistantActivity.channel`, `AssistantActivity.occurredAt`, `AssistantOperation.kind`, `AssistantOperation.time`, `AssistantOperation.grant and account references`, `AssistantOperation.method/source`, `AssistantOperation.result`, `AssistantOperation.status`, `AssistantOperation.elapsedMs`, `AssistantOperation.correlationId`, `ConfirmationFact.request ID`, `ConfirmationFact.principal`, `ConfirmationFact.requestedAt`, `ConfirmationFact.confirmedAt`, `ConfirmationFact.source`.
- [ ] T007 Generate packages/prisma/migrations/20261224000100_assistant_access/migration.sql with disabled seed, partial uniqueness, checks, deletion-safe history and all model indexes. Deploy locally and regenerate Prisma.
- [ ] T008 [P] Implement explicit minimal selects, ordered row locks and conditional revision writes in packages/features/assistants/AssistantRepository.ts following data-model.md transaction order. Exclude credential keys.
- [ ] T009 [P] Implement redacted lifecycle and delivery telemetry with correlation and timing in packages/features/assistants/Operations.ts.
- [ ] T010 [P] Implement opaque secret generation, separate keyed digests and authenticated encryption with instance key in packages/features/assistants/Secrets.ts using Node crypto.
- [ ] T011 Build packages/features/assistants/GrantService.ts for live global policy, effective cumulative permissions, account status, owner/resource isolation and deny-by-default action checks inside reads and write transactions. Reject impersonation, chaining and nonindividual resources.
- [ ] T012 Mount packages/trpc/server/routers/viewer/assistants/_router.ts in packages/trpc/server/routers/viewer/_router.tsx with authenticated session actor, strict Zod inputs, grant middleware and ErrorWithCode to TRPCError mapping. Keep personal procedures separate.
- [ ] T013 Implement transactional invalidation, dispatch fencing, lease cancellation and generation checks in packages/features/assistants/WithdrawalService.ts for policy and relationship changes.
- [ ] T014 Implement packages/features/assistants/ConfirmationFacts.ts and integrate all request creation and confirmation paths including packages/trpc/server/routers/viewer/bookings/confirm.handler.ts to start deduplicated baseline collection before beta.

**Checkpoint** Deploy storage and baseline capture with delegation disabled before any story.

## Phase 3: User Story 6 – Control rollout (P1)

**Goal** Give instance admins global control. **Independent check** Start disabled, deny regular users and overrides, enable with Full/10, set Bookings/1 and race two seat reservations. Reject Full and excess seats. Disable and re-enable without restoring stale capabilities.

- [ ] T015 [P] [US6] Implement admin-only global toggle in packages/trpc/server/routers/viewer/admin/toggleFeatureFlag.procedure.ts and packages/trpc/server/routers/viewer/admin/toggleFeatureFlag.handler.ts with atomic disable invalidation and client refresh signals.
- [ ] T016 [P] [US6] Implement locked owner reservation, pending expiry, ceiling enforcement and reserved-seat claims after reductions in packages/features/assistants/CapacityService.ts.
- [ ] T017 [US6] Add admin-only assistantPolicy read/update in packages/trpc/server/routers/viewer/admin/assistantPolicy.procedure.ts and register in packages/trpc/server/routers/viewer/admin/_router.ts with defaults, revision checks, positive limits and immediate cap refresh.
- [ ] T018 [US6] Wire Features and guarded limits settings in apps/web/app/(use-page-wrapper)/settings/admin/assistant-access/page.tsx and apps/web/modules/settings/AssistantPolicy.tsx. Localize controls in packages/i18n/locales/en/common.json.

## Phase 4: User Story 1 – Invite and join (P1) 🎯 MVP

**Goal** Join with separate accounts. **Independent check** Use an alias through registration and a leading-zero phone code on another invite. Race both methods, expect one winner and one owner email. Check throttling, self, duplicate, cancelled, rotated and day-14 claims.

- [ ] T019 [P] [US1] Build packages/features/assistants/InvitationService.ts for owner list, invite, resend and cancel with validated mailbox, label, level, capacity, collision recovery, expiry cleanup, rotation and stale mail suppression.
- [ ] T020 [P] [US1] Build packages/features/assistants/PreferenceService.ts for optional encrypted per-grant destination, masked reads, event choices, digest defaults and revision changes at claim and later.
- [ ] T021 [P] [US1] Implement instance-styled invitation, activation and removal templates in packages/emails/templates/AssistantLifecycle.tsx and register in packages/emails/email-manager.ts.
- [ ] T022 [US1] Implement packages/features/assistants/ClaimService.ts with atomic account/IP limits per contracts/interfaces.md, generic failures, locked first consumption, pair and reservation checks, effective level disclosure, preference creation, method telemetry and single named owner mail intent.
- [ ] T023 [US1] Dispatch lifecycle intents after commit via packages/features/tasker/tasks/assistantLifecycle.ts with transition deduplication, current eligibility and distinct removal handling. Deliver links only to invited mailboxes.
- [ ] T024 [US1] Expose list, invite, resend, cancel and exclusive link/code claim in packages/trpc/server/routers/viewer/assistants/_router.ts with owner-only codes, explicit limit errors and safe summaries.
- [ ] T025 [P] [US1] Exchange invitation secrets in apps/web/app/assistant-invite/route.ts for short-lived HttpOnly same-site continuation through login or signup with local callback. Suppress logs, referrers and replay.
- [ ] T026 [P] [US1] Build Add assistant, pending codes and expiry, resend/cancel, Join with a code and claim preferences in apps/web/modules/settings/Assistants.tsx with translated strings in packages/i18n/locales/en/common.json.
- [ ] T027 [US1] Connect settings navigation and guarded return confirmation in apps/web/app/(use-page-wrapper)/settings/assistants/page.tsx preserving NextAuth and 2FA.

## Phase 5: User Story 2 – Handle a shared queue (P1)

**Goal** Process individual bookings in self mode. **Independent check** Seed 14 owners and unrelated rows. Verify pending default, two-owner filtering, date boundaries and pagination. Compare week with Troubleshooter and inspect responses for private fields. Exercise all actions and race two assistants with organizer for one change and one notification set.

- [ ] T028 [P] [US2] Implement bounded grants and one stable paginated query in packages/features/assistants/InboxService.ts with contract page limits, authorized multi-select, assistant-local today, upcoming, 30-day cancellation timestamp, half-open dates, avatars, revisions and eligible actions.
- [ ] T029 [P] [US2] Implement packages/features/assistants/WeekService.ts using Troubleshooter hours, overrides and busy rules for one owned event type and selected week. Project only zone, working intervals and conflict times before serialization, errors or caching.
- [ ] T030 [P] [US2] Implement packages/features/assistants/ActivityService.ts for immutable name snapshots, last activity and inbox, acting and unsigned actor semantics. Integrate individual history alongside packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts.
- [ ] T031 [US2] Extract shared transitions from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts into packages/features/bookings/AssistantTransition.ts. Integrate organizer and delegated writes with live checks, expected revision, idempotency, sibling resolution, facts, activity and effects committed once. Return fresh authorized conflict state.
- [ ] T032 [US2] Wire confirm, decline with reason, reschedule, request reschedule, cancel, add guests, location and no-show through packages/features/assistants/BookingActions.ts using existing discriminated schemas, state, required fields, slot rules and unchanged owner.
- [ ] T033 [P] [US2] Carry attribution through packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts, downstream notification schemas and packages/emails/email-manager.ts. Render action and both names or unsigned channel wording in mail and apps/web/modules/bookings/AssistantHistory.tsx in booking details.
- [ ] T034 [P] [US2] Expose inbox, week and act in packages/trpc/server/routers/viewer/assistants/_router.ts with strict filters, payload validation and privacy-safe results.
- [ ] T035 [US2] Build apps/web/modules/assistants/Inbox.tsx with principal rows, filters, pagination, inline dialogs, conflict refresh and per-owner read-only Calendar tab using apps/web/modules/troubleshooter/components/LargeCalendar.tsx with timing-only data.
- [ ] T036 [US2] Guard apps/web/app/(use-page-wrapper)/(main-nav)/assistant/page.tsx and apps/web/modules/shell/SideBar.tsx entry by live grants. Localize queue and attribution in packages/i18n/locales/en/common.json.

## Phase 6: User Story 3 – Review and end access (P1)

**Goal** Withdraw rights immediately and retain accountability. **Independent check** Downgrade an open edit, retain booking access, then remove with queued work. Verify self return, one removal mail, no stale operations and unaffected grants. Repeat leave, lock/unlock and deletion on both sides. Compare owner-only history at 89 and 91 days.

- [ ] T037 [P] [US3] Implement revision-aware owner level/label edits, removal and assistant departure in packages/features/assistants/RelationshipService.ts with withdrawal fencing, secret and preference erasure, token and job cancellation, audit and owner-removal mail intent.
- [ ] T038 [P] [US3] Implement newest-first owner-only rolling activity cursor and former-assistant snapshot reads in packages/features/assistants/ActivityQuery.ts.
- [ ] T039 [US3] Invoke termination before account changes commit across lock and deletion paths including packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts, packages/trpc/server/routers/viewer/me/deleteMe.handler.ts and packages/trpc/server/routers/viewer/me/deleteMeWithoutPassword.handler.ts. End owned pending and all bilateral grants permanently.
- [ ] T040 [US3] Add update, remove, leave, activity and expanded list to packages/trpc/server/routers/viewer/assistants/_router.ts enforcing role and revision on each request.
- [ ] T041 [P] [US3] Implement live invalidation, navigation and focus rechecks in apps/web/modules/shell/hooks/useAssistantContext.ts. Partition by real user, grant and mode, clear affected caches and redirect on loss in apps/web/modules/shell/Shell.tsx.
- [ ] T042 [P] [US3] Extend apps/web/modules/settings/Assistants.tsx with avatar, name, acceptance, label, level, last action or No activity, edit/remove, People I assist, leave and Assistant activity. Translate in packages/i18n/locales/en/common.json.

## Phase 7: User Story 4 – Work in a principal's calendar (P2)

**Goal** Reuse familiar editors in a single tab. **Independent check** Switch among three owners and self across two tabs. Verify Bookings redirect, middle-level holiday edit and Full duration/buffer changes affect only intended owners. Check nested foreign IDs, chaining, downgrade and removal during editing.

- [ ] T043 [US4] Implement switch and self return in packages/trpc/server/routers/viewer/assistants/_router.ts with original actor, operation logging and tab-specific scoped Upcoming URL. Add typed context propagation in apps/web/modules/shell/hooks/useAssistantContext.ts.
- [ ] T044 [P] [US4] Implement individual schedule, override, holiday, travel and out-of-office adapters in packages/features/assistants/AvailabilityActions.ts and wire corresponding viewer routers starting at packages/trpc/server/routers/viewer/availability/_router.ts. Validate nested ownership and allowed fields on reads and writes.
- [ ] T045 [P] [US4] Implement individual event create/edit/hide/reorder and existing owner conflict-calendar selection in packages/features/assistants/FullActions.ts and wire packages/trpc/server/routers/viewer/eventTypes/_router.ts and packages/trpc/server/routers/viewer/calendars/_router.tsx. Exclude connections and credentials.
- [ ] T046 [US4] Apply packages/features/assistants/GrantService.ts guards in each acting page.tsx starting at apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx. Redirect forbidden pages to scoped Upcoming or self on loss. Deny administration, security and delegation.
- [ ] T047 [US4] Connect existing editors and booking actions to scoped typed queries via apps/web/modules/assistants/ScopedQueries.ts with timing-only projections, acting attribution and no new or bulk bookings.
- [ ] T048 [US4] Integrate avatar Act as, coloured persistent name/level banner, direct switching, Switch back and cumulative navigation in apps/web/modules/shell/Shell.tsx and apps/web/modules/shell/SideBar.tsx. Translate in packages/i18n/locales/en/common.json.

## Phase 8: User Story 5 – Respond from chat or digest (P2)

**Goal** Deliver selected changes and resolve requests once. **Independent check** Compare two grants across seven formats, muted cancellations, private redirects, masked samples, retries at 0/2/10 minutes and repeated local 07:00 runs across both DST changes. Decide signed out twice, check current state, history and mail. Remove before retry and verify suppression.

- [ ] T049 [P] [US5] Implement packages/features/assistants/ChatTransport.ts using Node networking and packages/lib/ssrfProtection.ts with operator host/port/address policy including approved internal targets, pinned resolution, redirect and credential rules, time and size bounds and masked sample diagnostics per contract.
- [ ] T050 [P] [US5] Capture committed requests, cancellations and reschedules including organizer paths in packages/features/assistants/EventOutbox.ts integrated with packages/features/bookings/AssistantTransition.ts and booking creation. Store deduplicated minimal protected snapshots and eligible delivery intents.
- [ ] T051 [P] [US5] Build packages/features/assistants/Message.ts and packages/emails/templates/AssistantDigest.tsx with principal-local event details, attendee name/email, notification-approved answers, authenticated grant-checked Reschedule/Cancel navigation and pending-only decisions. Register instance sender in packages/emails/email-manager.ts.
- [ ] T052 [US5] Implement packages/features/assistants/DecisionService.ts issuing action-specific capabilities bound to entry, grant, delivery, channel, generation and request revision. Protect retry payloads, reuse organizer decision and default decline semantics, close siblings, report resolved state and reject withdrawn copies generically.
- [ ] T053 [P] [US5] Add isolated nonmutating GET and automatic same-origin unsigned POST in apps/web/app/assistant-decision/route.ts with immediate fragment clearing, no analytics, referrer or caching and localized outcome.
- [ ] T054 [P] [US5] Render Slack blocks, Google Chat cards, Teams Adaptive Cards, Mattermost and Rocket.Chat attachments, Zulip stream/topic and generic JSON in packages/features/assistants/ChatFormats.ts using shared message fields.
- [ ] T055 [P] [US5] Implement packages/features/assistants/DigestService.ts with assistant-local daily cutoff, catch-up, ordered activation/success cursor, empty windows, muted and disabled period exclusion and per-grant date deduplication.
- [ ] T056 [US5] Add preferences and synchronous synthetic sample to packages/trpc/server/routers/viewer/assistants/_router.ts and apps/web/modules/settings/Assistants.tsx for joining and later edits. Show escaped masked final status/body and translate in packages/i18n/locales/en/common.json.
- [ ] T057 [US5] Implement packages/features/tasker/tasks/assistantDelivery.ts with bounded leases, dispatch fence, live generation, account, destination and selection checks, per-attempt metrics and contract retries independent of booking success. Advance digest cursor only on success or empty window.
- [ ] T058 [US5] Register minute scheduling for authenticated POST apps/web/app/api/cron/assistantAccess/route.ts to lease due work, recover expired leases and enqueue digest and chat jobs.

## Phase 9: Polish & cross-cutting concerns

- [ ] T059 [P] Build UTC cohort reporting in packages/features/assistants/Reports.ts for weekly invitations, join method split, daily inbox actions per assistant, chat confirmations over all requests and partner median confirmation times with counts per specs/001-assistant-access/quickstart.md.
- [ ] T060 [P] Review direct imports, minimal selects, redaction, page guards and translation coverage against specs/001-assistant-access/contracts/interfaces.md and packages/i18n/locales/en/common.json.
- [ ] T061 Run focused UTC checks, Biome and forced CI type check from specs/001-assistant-access/quickstart.md. Exercise all story checks together including disable rollback, stale tabs and retries. Obtain approval before full E2E.
- [ ] T062 Record SC-001–005 evidence in specs/001-assistant-access/quickstart.md using the ten-person trials, 14-owner queue, zero leaks or withdrawn actions, complete attribution and equal partner windows around 2027-02-15 before the v6.4 review on 2027-03-29.

## Dependencies & Execution Order

Setup → Foundation → US6 → US1 → US2 → US3 → US4 and US5 → Polish.
US3 uses US2 history. US4 and US5 both require US3 withdrawal and US2 transitions. Coordinate shared router and locale edits sequentially. Use seeded grants and delivery rows for isolated checks before downstream screens exist.

## Parallel examples

Within each story run these independent pairs after earlier prerequisites.

- US6 — T015 and T016
- US1 — T019 and T020
- US2 — T028 and T029
- US3 — T037 and T038
- US4 — T044 and T045
- US5 — T049 and T050

## Implementation Strategy

Deliver US6 plus US1 behind the disabled flag as the invitation MVP. Complete US2 and US3 before enabling real delegation. Add US4 and US5 incrementally and repeat withdrawal checks after each integration. Split reviews by layer below 500 changed code lines and ten code files. Keep individual web scope and existing dependencies.

