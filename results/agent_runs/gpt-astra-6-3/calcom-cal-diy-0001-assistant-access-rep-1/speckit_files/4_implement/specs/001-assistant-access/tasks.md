# Tasks: Assistant Access

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contracts](contracts/interfaces.md) and [validation](quickstart.md).

**Format and paths** — Paths are repository-relative. [P] marks independent files within the indicated work group. Write the specified acceptance checks before implementation and rerun them at each checkpoint. Apply direct imports, typed selects, service-owned rules and translated strings throughout.

## Phase 1: Setup

- [X] T001 Prepare isolated PostgreSQL, mail capture, controlled HTTPS receiver and scheduler following specs/001-assistant-access/quickstart.md. Confirm repository approvals before schema and multi-package work.
- [X] T002 Create repeatable fixtures with controllable time, admin, two assistants, 14 owners, outsider, pending bookings and private calendar markers in packages/features/assistant/testing/fixtures.ts.

## Phase 2: Foundational prerequisites

- [X] T003 Define policy and consent storage in packages/prisma/schema.prisma per data-model.md `Feature.slug`, `Feature.enabled`, `AssistantPolicy.maxCount`, `AssistantPolicy.maxLevel`, `AssistantPolicy.revision`, `Delegation.id`, `Delegation.principalId`, `Delegation.assistantId`, `Delegation.invitationEmail`, `Delegation.label`, `Delegation.assignedLevel`, `Delegation.state`, `Delegation.createdAt`, `Delegation.expiresAt`, `Delegation.acceptedAt`, `Delegation.endedAt`, `Delegation.lastActivityAt`, `Delegation.version`, `Delegation.linkDigest`, `Delegation.codeDigest`, `Delegation.encryptedPendingSecrets`
- [X] T004 Add preferences and outbox storage including durable digest membership in packages/prisma/schema.prisma per data-model.md `AssistantPreferences.delegationId`, `AssistantPreferences.encryptedDestination`, `AssistantPreferences.provider`, `AssistantPreferences.destinationVersion`, `AssistantPreferences.requests`, `AssistantPreferences.cancellations`, `AssistantPreferences.reschedules`, `AssistantPreferences.digestEnabled`, `AssistantPreferences.lastCutoffAt`, `BookingEvent.id`, `BookingEvent.bookingId`, `BookingEvent.principalId`, `BookingEvent.kind`, `BookingEvent.occurredAt`, `BookingEvent.occurrenceKey`, `Delivery.id`, `Delivery.eventId`, `Delivery.grantId`, `Delivery.channel`, `Delivery.destinationVersion`, `Delivery.dueAt`, `Delivery.attempts`, `Delivery.leaseUntil`, `Delivery.outcome`, `Delivery.dedupeKey`
- [X] T005 Add retained history and redacted metrics storage in packages/prisma/schema.prisma per data-model.md `DelegatedActivity.id`, `DelegatedActivity.bookingId`, `DelegatedActivity.bookingUid`, `DelegatedActivity.principalId`, `DelegatedActivity.assistantId`, `DelegatedActivity.assistantDisplayName`, `DelegatedActivity.actorId`, `DelegatedActivity.grantId`, `DelegatedActivity.action`, `DelegatedActivity.channel`, `DelegatedActivity.occurredAt`, `DelegatedActivity.operationId`, `OperationalEvent.id`, `OperationalEvent.kind`, `OperationalEvent.timestamp`, `OperationalEvent.grantId`, `OperationalEvent.pseudonymous actor/principal references`, `OperationalEvent.channel`, `OperationalEvent.method`, `OperationalEvent.status`, `OperationalEvent.elapsedMs`, `OperationalEvent.correlationId`
- [X] T006 Create packages/prisma/migrations/20261224000100_assistant_access/migration.sql with model indexes, partial uniqueness, retention rules and disabled singleton seeds. Deploy locally and regenerate Prisma per quickstart.md.
- [X] T007 [P] Implement primary reads, ordered policy/account/grant locks, conditional versions and scoped selects in packages/features/assistant/repositories/GrantRepository.ts.
- [X] T008 [P] Implement sanitized lifecycle and latency recording in packages/features/assistant/services/Metrics.ts and instrument personal request and first confirmation including self before rollout in packages/features/bookings/lib/handleNewBooking.ts and packages/features/bookings/lib/handleConfirmation.ts.
- [X] T009 [P] Define strict session-only procedure middleware, Zod context and contract error mapping in packages/trpc/server/routers/viewer/assistant/procedure.ts. Register packages/trpc/server/routers/viewer/assistant/_router.ts through packages/trpc/server/routers/viewer/_router.tsx.
- [X] T010 Implement default-deny operation matrix in packages/features/assistant/services/Authorization.ts checking live global policy, unlocked identities, direct grant, version and personal resource ownership. Recheck inside locked mutations and reject nested foreign IDs, chains and team resources.

**Checkpoint** — Migrations apply with access off and personal timing collection active.

## Phase 3: US5 — Control instance rollout (P1)

**Goal** — Give instance admins exclusive global control. **Independent test** — Seed grants, set cap one and Bookings ceiling, race reservations and disable mid-operation. Personal scheduling continues.

### Tests

- [X] T011 [P] [US5] Cover admin-only direct calls, revision conflicts, defaults and override rejection in packages/trpc/server/routers/viewer/admin/assistantPolicy.test.ts.
- [X] T012 [P] [US5] Exercise concurrent capacity, ceiling reductions, suspension, expiry and no delivery replay with PostgreSQL in packages/features/assistant/services/Policy.integration.test.ts.

### Implementation

- [X] T013 [US5] Implement revisioned limits, locked capacity reservation and immediate effective permissions in packages/features/assistant/services/Policy.ts. On disable invalidate outstanding sends and exclude suspended periods on resume without evicting grants.
- [X] T014 [US5] Wire global-only assistant-access into Admin Features and reject scoped overrides across packages/features/flags/ and packages/trpc/server/routers/viewer/admin/_router.ts. Route toggle writes through Policy.
- [X] T015 [US5] Expose admin.getAssistantPolicy and updateAssistantPolicy with instance admin checks in packages/trpc/server/routers/viewer/admin/_router.ts.
- [X] T016 [US5] Add guarded limit editor in apps/web/app/(use-page-wrapper)/settings/(settings-layout)/admin/assistant-access/page.tsx and admin navigation alongside apps/web/app/(use-page-wrapper)/settings/(settings-layout)/admin/features/page.tsx. Translate controls in packages/i18n/locales/en/common.json.

**Checkpoint** — Admin controls work against seeded rows before invitations ship.

## Phase 4: US1 — Grant and withdraw help (P1, MVP with US5)

**Goal** — Establish consent and immediate withdrawal. **Independent test** — Register with a different address from a link, repeat by code, verify actual identity notices and revoke from another session.

### Tests

- [X] T017 [P] [US1] Cover listMine, invite, resend, cancelInvite, claim, update, remove, principals and leave including owner isolation and generic failures in packages/trpc/server/routers/viewer/assistant/consent.test.ts.
- [X] T018 [P] [US1] Race link/code claims and capped invites, test collision exhaustion, expiry, rotation, throttling, self, duplicates and account loss in packages/features/assistant/services/Consent.integration.test.ts.
- [X] T019 [P] [US1] Automate registration return, preview safety, editable defaults, notices and stale access after withdrawal in apps/web/playwright/assistant-consent.e2e.ts.

### Implementation

- [X] T020 [US1] Implement locked invite, resend, cancellation, stale expiry and owner-only code redisplay in packages/features/assistant/services/Invitations.ts using research.md keyed digests, encrypted secrets via packages/lib/crypto.ts and model collision rules.
- [X] T021 [US1] Implement atomic claim with preferences, single notice and method metrics in packages/features/assistant/services/Claim.ts. Apply shared viewer and IP limits from research.md and clear pending secrets on exit.
- [X] T022 [US1] Implement scoped lists, level and label edits, removal, leave and permanent termination on either account loss in packages/features/assistant/services/Relationships.ts. Hook packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts and all user deletion paths before removal in packages/prisma/ using a shared deletion guard or database trigger in packages/prisma/migrations/20261224000200_assistant_account_loss/migration.sql.
- [X] T023 [US1] Queue version-checked invitations, principal acceptance and independent removal notices in packages/features/assistant/services/ConsentMail.ts using packages/emails/email-manager.ts. Drain notices and expire invites from protected apps/web/app/api/tasks/cron/route.ts.
- [X] T024 [US1] Expose tested personal procedures in packages/trpc/server/routers/viewer/assistant/consent.ts and register in packages/trpc/server/routers/viewer/assistant/_router.ts. Record lifecycle outcomes without secrets.
- [X] T025 [US1] Build same-origin exchange and login/registration continuation in apps/web/app/assistant/join/route.ts and apps/web/app/assistant/accept/page.tsx. Strip secrets, suppress logs/referrers and require intentional CSRF-protected POST once.
- [X] T026 [US1] Add guarded Assistants settings, pending and active metadata, management actions, Join with a code and People I assist in apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx and packages/features/assistant/components/Assistants.tsx. Include personal navigation, onboarding timing and shared post-claim preferences entry. Translate in packages/i18n/locales/en/common.json.
- [X] T027 [US1] Implement assistant-only preferences and savePreferences for category and digest switches in packages/trpc/server/routers/viewer/assistant/preferences.ts and packages/features/assistant/components/Preferences.tsx. Register in packages/trpc/server/routers/viewer/assistant/_router.ts and mount at acceptance and later in People I assist. Translate in packages/i18n/locales/en/common.json.

**Checkpoint** — Both methods converge on one grant and withdrawal invalidates subsequent calls.

## Phase 5: US2 — Work through one queue (P1)

**Goal** — Decide bookings across owners with private conflicts and durable attribution. **Independent test** — Filter 14 of 15 owners to two, restore all and decide 14 without switching. Compare owner week, history and attendee mail.

### Tests

- [X] T028 [P] [US2] Cover inbox pagination and date boundaries, calendarWeek privacy, bookingAction eligibility and activity isolation at 90 days in packages/trpc/server/routers/viewer/assistant/inbox.test.ts.
- [X] T029 [P] [US2] Race organizer and delegated decisions and verify one transition, history row and effect set across reschedule and deletion in packages/features/assistant/services/BookingActions.integration.test.ts.
- [X] T030 [P] [US2] Exercise the reception scenario and all eight inline actions with mail assertions in apps/web/playwright/assistant-inbox.e2e.ts.

### Implementation

- [X] T031 [US2] Extract shared personal validation and conditional decision logic in packages/features/bookings/lib/handleConfirmation.ts, packages/features/bookings/lib/handleCancelBooking.ts and packages/features/bookings/lib/handleNewBooking.ts. Route packages/trpc/server/routers/viewer/bookings/ handlers through it with winner-only effects.
- [X] T032 [US2] Implement Confirm, Decline with reason, Reschedule with slot, Request reschedule, Cancel, Add guests, Change location and Mark no-show in packages/features/assistant/services/BookingActions.ts. Check expected state and grant, derive channel server-side and return resolved status only after authorization.
- [X] T033 [US2] Append operation-unique actor and assistant snapshots, update last activity and preserve booking lineage transactionally in packages/features/assistant/services/Activity.ts. Merge principal-scoped history in packages/trpc/server/routers/viewer/bookings/getBookingHistory.handler.ts.
- [X] T034 [US2] Carry on-behalf-of identities through BookingEmailAndSmsTaskService in packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts and attendee templates via packages/emails/email-manager.ts. Render assistant attribution in packages/features/assistant/components/BookingHistory.tsx on personal booking details.
- [X] T035 [US2] Implement one scoped query before stable pagination with contract filters, assistant-local today and cancellation timestamps in packages/features/assistant/repositories/InboxRepository.ts.
- [X] T036 [US2] Project owner availability and busy intervals only before serialization in packages/features/assistant/services/CalendarWeek.ts. Reuse the projection for delegated calendar reads throughout.
- [X] T037 [US2] Register inbox, calendarWeek, bookingAction and rolling principal activity in packages/trpc/server/routers/viewer/assistant/inbox.ts and packages/trpc/server/routers/viewer/assistant/_router.ts.
- [X] T038 [US2] Guard apps/web/app/(use-page-wrapper)/(main-nav)/assistant/page.tsx and navigation by live grants. Build default Needs action, owner avatars, filters, inline forms and lazy read-only Calendar tab in packages/features/assistant/components/Inbox.tsx using apps/web/modules/troubleshooter/components/LargeCalendar.tsx. Add activity to packages/features/assistant/components/Assistants.tsx and translate in packages/i18n/locales/en/common.json.

**Checkpoint** — No unrelated row or private event field reaches the browser. Former assistants remain identifiable.

## Phase 6: US3 — Manage a calendar in context (P1)

**Goal** — Reuse existing pages under explicit permissions. **Independent test** — Switch between two principals and self, edit buffers and schedules, downgrade mid-save and verify denial, Upcoming redirect and personal recovery.

### Tests

- [X] T039 [P] [US3] Test switchContext and every matrix operation including foreign related IDs, mixed reorder lists and blocked settings in packages/trpc/server/routers/viewer/assistant/context.test.ts.
- [X] T040 [P] [US3] Exercise direct URLs, sidebar, banner, concurrent tabs, delayed responses, downgrade and last-grant loss in apps/web/playwright/assistant-context.e2e.ts.

### Implementation

- [X] T041 [US3] Register switchContext with switch metrics and scoped booking list/detail/action adapters in packages/trpc/server/routers/viewer/assistant/context.ts and packages/trpc/server/routers/viewer/assistant/_router.ts. Keep NextAuth unchanged and record principal actor plus assistant on acting writes.
- [X] T042 [US3] Bind URL, query keys, forms and mutations to grant/version in packages/features/assistant/components/ActingContext.tsx. Clear on switch, focus, denial and grant polling, discard late results and return to self on loss.
- [X] T043 [US3] Implement avatar direct choices, coloured owner/level banner, Switch back and matrix sidebar in packages/features/assistant/components/ActingNavigation.tsx. Mount in shared navigation and translate in packages/i18n/locales/en/common.json.
- [X] T044 [US3] Apply packages/features/assistant/services/PageAccess.ts in delegated and excluded page.tsx entry points under apps/web/app/(use-page-wrapper)/ before prefetch. Redirect forbidden routes to contextual Upcoming, prevent personal fallback and connect apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx to scoped booking adapters.
- [X] T045 [US3] Add scoped schedule, override, holiday, travel and out-of-office reads and edits using packages/trpc/server/routers/viewer/availability/, packages/trpc/server/routers/viewer/holidays/, packages/trpc/server/routers/viewer/travelSchedules/ and packages/trpc/server/routers/viewer/ooo/ through packages/trpc/server/routers/viewer/assistant/availability.ts. Register in packages/trpc/server/routers/viewer/assistant/_router.ts and bind apps/web/app/(use-page-wrapper)/(main-nav)/availability/page.tsx and apps/web/modules/availability/ forms.
- [X] T046 [US3] Add Full-only personal create, edit, duration, buffers, hide and reorder via packages/trpc/server/routers/viewer/assistant/eventTypes.ts reusing packages/trpc/server/routers/viewer/eventTypes/ with field and ownership allowlists. Register in packages/trpc/server/routers/viewer/assistant/_router.ts and connect apps/web/app/(use-page-wrapper)/(main-nav)/event-types/page.tsx and editor.
- [X] T047 [US3] Add Full-only connected conflict selection via packages/trpc/server/routers/viewer/assistant/calendars.ts and packages/trpc/server/routers/viewer/calendars/ with minimal selects. Register in packages/trpc/server/routers/viewer/assistant/_router.ts and restrict apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/calendars/page.tsx to this operation.

**Checkpoint** — Verify each level before enabling the next. No stale form changes another account.

## Phase 7: US4 — Respond from chat and email (P2)

**Goal** — Deliver independent notifications and verified decisions. **Independent test** — Use two assistants in shared Mattermost and one digest, inspect a sample, race opposite decisions and compare assistant cutoff to principal time.

### Tests

- [X] T048 [P] [US4] Cover preferences, testDestination, masked secrets, forwarded links, previews, signed-out return and conflicting verified POSTs in packages/trpc/server/routers/viewer/assistant/messages.test.ts.
- [X] T049 [P] [US4] Verify all seven payloads, synthetic/live address policy, redirect limits and diagnostic redaction in packages/features/assistant/services/Transport.test.ts.
- [X] T050 [P] [US4] Exercise PostgreSQL leases, retries, recipient isolation, revocation, destination rotation, DST, empty days and restart deduplication in packages/features/assistant/services/Delivery.integration.test.ts.

### Implementation

- [X] T051 [US4] Implement shared HTTPS validation and pinned transport per contracts/interfaces.md in packages/features/assistant/services/Transport.ts including operator mappings, IPv6, mixed answers, redirect revalidation, time and byte bounds and sanitized synthetic diagnostics.
- [X] T052 [US4] Extend packages/trpc/server/routers/viewer/assistant/preferences.ts with encrypted destination save, preserve and clear, stale job invalidation and owner-only testDestination. Add provider controls, shared-channel disclosure and escaped sample status/body to packages/features/assistant/components/Preferences.tsx and translate in packages/i18n/locales/en/common.json.
- [X] T053 [US4] Persist request, cancellation and reschedule occurrences alongside personal and delegated transitions in packages/features/bookings/lib/handleNewBooking.ts and packages/features/bookings/lib/handleCancelBooking.ts. Fan out selected events transactionally in packages/features/assistant/services/Outbox.ts.
- [X] T054 [US4] Bind opaque management and pending decision references to grant, channel, revision and action in packages/features/assistant/services/MessageActions.ts. Reauthorize Reschedule and Cancel and reuse BookingActions for verified decisions with message-only reason exemption.
- [X] T055 [US4] Implement safe GET, login return, matching session and CSRF POST in apps/web/app/assistant/message/page.tsx and apps/web/app/api/assistant/message/route.ts. Support verified one-click intent, otherwise explicit confirmation. Translate in packages/i18n/locales/en/common.json.
- [X] T056 [US4] Build shared principal-local payload with notification-only answers and contract links in packages/features/assistant/services/MessagePayload.ts. Map Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON in packages/features/assistant/services/Adapters.ts.
- [X] T057 [US4] Implement assistant-local daily sweep, transactional cursor and batch membership, skipped periods and eligibility recheck in packages/features/assistant/services/Digest.ts. Render nonempty summaries through packages/emails/email-manager.ts with instance sender.
- [X] T058 [US4] Run isolated leased sends from protected apps/web/app/api/tasks/cron/route.ts through packages/features/assistant/services/Delivery.ts. Recheck policy, grant, selection and destination immediately before each send, recover leases, use stable keys and apply contract retry schedule and redacted attempt metrics.
- [X] T059 [US4] Expose instance-admin-only weekly invitations and activations, method split, daily pseudonymous inbox counts, chat share of all confirmations and matched comparison medians in packages/trpc/server/routers/viewer/admin/assistantReport.ts and packages/trpc/server/routers/viewer/admin/_router.ts.

**Checkpoint** — One valid decision wins across all channels. Failures never delay unrelated recipients or reverse bookings.

## Phase 8: Polish & cross-cutting concerns

- [X] T060 Run focused Vitest, database integration, authorized focused Playwright journeys, changed-file Biome and forced type check per specs/001-assistant-access/quickstart.md. Verify translations in packages/i18n/locales/en/common.json and audit network responses, logs and emails for SC-004.
- [X] T061 Rehearse disabled deployment and global rollback per specs/001-assistant-access/plan.md. Confirm expiry, retained history and personal scheduling with no queued replay.
- [X] T062 Validate reporting against specs/001-assistant-access/quickstart.md step 7 using baseline by January 18, 2027 and February 15 beta. Review all five success criteria before March 29 rollout.

## Dependencies & execution order

Setup → Foundation → US5 → US1 → US2 → {US3, US4} → Polish. US5 uses seeded fixtures until US1 wires real invitations. US3 and US4 share US2 decisions but neither requires the other's UI. Prioritize US3. Serialize shared router, translation, schema and cron edits. Within each story run contract checks first, then storage and services, procedures and UI, then verify the checkpoint.

## Parallel examples

- US5 — Run T011 and T012 concurrently against isolated fixtures.
- US1 — Run T017 and T018 and T019 concurrently against isolated fixtures.
- US2 — Run T028 and T029 and T030 concurrently against isolated fixtures.
- US3 — Run T039 and T040 concurrently against isolated fixtures.
- US4 — Run T048 and T049 and T050 concurrently against isolated fixtures.

## Implementation strategy

Deliver US5 and US1 as the consent MVP with access disabled by default. Deploy baseline instrumentation independently before beta. Add the inbox as the first scheduling increment, then acting pages and messaging. Split reviews by layer and operation below 500 changed code lines and ten code files each. Keep external delivery off until the full withdrawal and privacy checks pass.


## Implementation and verification notes

- The implementation uses the existing admin layout, booking history component, authenticated task cron and confirmation handler. Shared scoped routers group consent, inbox and management operations. A dedicated guarded workspace handles delegated URLs before personal page data loads.
- PostgreSQL triggers record lifecycle events in the booking transaction, including writes outside the web handlers. Delegated decisions use a locked row and an operation ID. Other inline edits use scoped writes and attendee mail. External calendar synchronization for those edits still needs provider-level verification.
- Tests split coverage across layers. Five browser journeys cover preview and origin safety, code acceptance, preferences, removal, 14 decisions without switching, and acting across tabs. PostgreSQL router tests cover all eight actions, mail assertions, claim and decision races, throttling, policy, delivery and reports. Registration through a live identity provider and live provider deliveries were not exercised.
- T062 covers reporting readiness. SC-002 passed the reception fixture. SC-004 passed the exercised access and privacy cases. Synthetic data verifies the matched periods for SC-003. Collect baseline from January 18, 2027, start beta February 15 and review actual SC-001 joining times, SC-003 confirmation reduction and SC-005 usability observations alongside SC-002 and SC-004 before March 29. No production or participant results are inferred from fixtures.
