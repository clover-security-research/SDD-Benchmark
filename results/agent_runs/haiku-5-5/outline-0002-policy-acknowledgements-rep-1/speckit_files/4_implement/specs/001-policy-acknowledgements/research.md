# Research: Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question for the plan. No `NEEDS CLARIFICATION` marker remains. Where the spec left a product choice open, the decision recorded here is the default; items the product owner should confirm are listed in the plan under "Decisions to confirm".

## Codebase findings that shape the design

| Area | What exists today | Implication |
|------|-------------------|-------------|
| Routes | `server/routes/api/<resource>/<resource>.ts` registers `resource.action` Koa routes with `validate(schema)`, `auth()`, `transaction` and `rateLimiter(...)` middlewares. `shares.info` is a public POST with `auth({ optional: true })`. | New feature gets its own route folder; link endpoints use the same optional-auth and rate-limit pattern. |
| Policies | `server/policies/*.ts` use `allow(User, action, Model, ...)` with `and`/`or`/`can`. `teamHasEntitlement(team, PlanFeature.X)` and `isCloudHosted()` are helpers in `server/policies/utils.ts`. | Add `server/policies/acknowledgementRequest.ts`; reuse the document `update`/`read` abilities. |
| Plans | `shared/types/plans.ts` defines `PlanFeature`; `shared/utils/PlanHelper.ts` maps features to plans. `Team.plan` in `server/models/Team.ts` returns `PlanHelper.defaultPlan` (Community) for every team in this checkout. `isCloudHosted()` is true only on cloud. | Entitlement cannot be granted by plan alone in this checkout. Gating must allow self-hosted installs (FR-039) and use a new `PlanFeature` for cloud. |
| Team switches | `shared/types/team.ts` `TeamPreference` holds per-workspace toggles read with `team.getPreference(...)`. | The admin on/off switch (FR-040) is a `TeamPreference` entry. |
| Cron | `server/services/cron.ts` runs every `CronTask` subclass registered in `server/queues/tasks/index.ts` on `daily` or `hourly` intervals, optionally staggered with `partitionWindow`. `InviteReminderTask` is the precedent for a daily reminder. | Reminders, weekly cadence, and auto-close run in one daily `CronTask`. |
| Background tasks | `BaseTask` in `server/queues/tasks/base/BaseTask.ts` carries `options` (attempts, priority) and `jobId`. `ExportTask` is an abstract task that updates `FileOperation` state, uploads to `FileStorage`, and emails `ExportSuccessEmail`. | Fan-out of first emails and the evidence export each get a task; the export reuses the `FileOperation` lifecycle. |
| Events and audit | `server/models/Event.ts` stores audit rows, emitted through `server/types.ts` event unions. `server/queues/tasks/CleanupOldEventsTask.ts` deletes events older than 365 days. | Audit rows for acknowledgements must be excluded from that cleanup, because FR-033 requires seven-year retention. |
| Realtime | `server/queues/processors/WebsocketsProcessor.ts` switches on `event.name` and emits to channels such as `document-<id>`, `user-<id>`, `team-<id>`. | New event names get new cases; per-person data is never broadcast to document channels. |
| Emails | `server/emails/templates/*.tsx` extend `BaseEmail` (`category`, `subject`, `preview`, `renderAsText`, `beforeSend`). `BaseEmail` does not consult user notification settings. `ShareSubscriptionConfirmEmail` shows the link-email pattern. | First email and reminders use a new template and are not filtered by user email preferences (FR-031). |
| Notifications | `shared/types/notifications.ts` lists `NotificationEventType` values and `NotificationEventDefaults`. | A new event type carries in-app notifications (FR-032). |
| Documents | `server/models/Document.ts` has `publishedAt`, `template`, `archivedAt`, `deletedAt`, `parentDocumentId`, `isDraft`, `isActive`. `Revision.findLatest(documentId)` returns the current revision. Document policy `update` requires read and write access. | Eligibility (FR-001, FR-037) and revision pinning (FR-009) use these existing fields. |
| Access grants | `documents.add_user` in `server/routes/api/documents/documents.ts` creates `UserMembership` rows with `DocumentPermission`. | FR-006 reuses that membership path so grants appear in sharing settings. |
| Groups | `shared/types/permissions.ts` `GroupPermission` has `Member` and `Admin`. `GroupUser.permission` stores it. | A "group manager" is a `GroupUser` with `GroupPermission.Admin`. |
| Exports | `server/models/FileOperation.ts` `createExport(ctx, options)`, `FileOperationFormat` in `shared/types/fileOperations.ts`, `FileOperationCreatedProcessor`, `CleanupExpiredFileOperationsTask`. The PDF path in `server/routes/api/documents/documents.ts` throws `IncorrectEditionError("PDF export is not available in the community edition")` unconditionally. No PDF renderer exists in this checkout. | Evidence ZIP reuses the export lifecycle. **`policy.pdf` has no renderer here; see Decision R9.** |
| CSV | `@fast-csv/parse` is in `package.json`. `server/converters/CsvConverter.ts` exists. | Sign-in sheet import uses `@fast-csv/parse` with a row cap. |
| ZIP | `server/utils/ZipHelper.ts` with its test. | Evidence ZIP uses it; it already supports per-entry limits, and aggregate limits are added per AGENTS.md. |
| Redis | `RedisAdapter.ephemeralClient` in `server/storage/redis.ts`; `MutexLock` in `server/utils/MutexLock.ts`; `rateLimiter` middleware with `RateLimiterStrategy`. | Rate limits on link endpoints, nudge throttling, and the one-open-request lock use the ephemeral client. |
| Client routes | `app/routes/index.tsx` defines public routes (share pages) outside the authenticated tree, lazily loaded. | The email landing page is a public lazy route. |
| Client UI | `app/menus/DocumentMenu.tsx` (document options), `app/scenes/Document/components/Notices.tsx` (notice above title), `app/scenes/Document/components/History/History.tsx` (side panel beside revisions), `app/components/Sidebar/components/` (sidebar sections). MobX stores live in `app/stores/`. | Dialog from the menu, banner in Notices-adjacent area, Report as a tab beside History, "To confirm" sidebar section. |

## Decisions

### R1. Storage model: dedicated tables, immutable confirmations

- **Decision**: Five new tables (`acknowledgement_requests`, `acknowledgement_request_documents`, `acknowledgement_rounds`, `acknowledgement_audience_members`, `acknowledgements`) plus `acknowledgement_reminders`. Confirmations are never edited or deleted by application code, and a database trigger rejects `UPDATE` and `DELETE` on `acknowledgements` (see data-model.md).
- **Rationale**: FR-033 and SC-005 demand immutable, long-lived evidence. A separate table with a trigger enforces that below the application layer, and keeps it out of the `events` retention window.
- **Alternatives considered**: Storing confirmations as `Event` rows (rejected: 365-day cleanup and no typed columns). Storing them in `Document.content` or `Revision` (rejected: revisions change and can be pruned).

### R2. Evidence survives document and person deletion

- **Decision**: `acknowledgements.documentId`, `userId` and `recordedById` have no cascading foreign keys (`ON DELETE SET NULL` for user references, no FK for document revision reference). Name and email are snapshotted onto each confirmation at the time it is recorded. Permanent deletion of a document that has confirmations is refused by the document deleter with a message; soft delete and archive keep the records.
- **Rationale**: FR-028, FR-033 and the edge cases require records after the document is archived or deleted and after the person leaves. A snapshot keeps the CSV meaningful after a user row is removed.
- **Alternatives considered**: Cascade delete (rejected: destroys evidence). Copying the document text into each confirmation (rejected: size; the export uses the last available revision instead, matching the spec's edge case).

### R3. Plan gating: new `PlanFeature`, self-hosted allowed

- **Decision**: Add `PlanFeature.PolicyAcknowledgements` to `shared/types/plans.ts`, included in `Plan.Business` and `Plan.Enterprise` in `shared/utils/PlanHelper.ts`. Policy checks allow the action when the instance is self-hosted, or when `teamHasEntitlement(team, PlanFeature.PolicyAcknowledgements)` holds on cloud.
- **Rationale**: Only the plan mapping is needed for cloud, and FR-039 requires all self-hosted editions to have the feature. `Team.plan` in this checkout returns Community, so the cloud path only works once the cloud plan source sets Business or Enterprise.
- **Alternatives considered**: Gating on `Plan.Community` checks only (rejected: every self-hosted team would be denied). A global env flag (rejected: no per-team plan control).

### R4. Admin off switch is a `TeamPreference`

- **Decision**: Add `TeamPreference.PolicyAcknowledgements` (boolean, default on). When off: banners, the "To confirm" section, the link confirmation endpoint and reminders are inactive. Report, export, and the owner/admin surfaces stay available (FR-040).
- **Rationale**: Matches how other workspace toggles work (`TeamPreference`), and keeps evidence reachable when the feature is off.

### R5. Eligibility and permission rules

- **Decision**:
  - Start, change, ask again, close, withdraw, and export: the actor can `update` the document (edit access), the document is published, not archived, not deleted, not a template, and not a draft. Plan/preference gating applies as in R3 and R4. Workspace admins may act on any document they can read, matching existing admin behaviour.
  - Report and progress with names: the request owner, anyone with edit access to the document, and workspace admins (FR-023).
  - Confirm in app: the actor is the audience member for the current round and can read the document.
  - Record in person: the actor is a `GroupUser` with `GroupPermission.Admin` in a group that is in the audience, or any group the actor administers when the audience is everyone (FR-015).
  - Email link: the token resolves to exactly one audience member and one request (R6).
- **Rationale**: "Owner" in the spec is the person who started the request, plus people who already have edit rights. Admins are included because the spec names workspace admins for report and export.
- **Alternatives considered**: Limiting report access to the request creator only (rejected: a team lead's successor cannot audit).

### R6. Email link tokens: opaque, hashed, per audience member

- **Decision**: Each audience member gets one random 256-bit token per request, generated with Node `crypto.randomBytes` and stored as a SHA-256 hash in `acknowledgement_audience_members.linkTokenHash`, with a unique index. The raw token appears only in the email link. Lookups hash the presented token and match the index, so a token not issued for a request matches nothing. The same token works for the life of the request, including after new rounds.
- **Rationale**: Bearer link with no sign-in (spec assumption), revocable by closing or removing the member, and it never reveals the request or audience on failure (FR-013). Hashing keeps the database from holding usable links.
- **Alternatives considered**: A signed JWT (rejected: cannot be revoked when a member is removed without a deny-list). Per-round tokens (rejected: spec says a link from weeks earlier still works while open).

### R7. Audience resolution and round semantics

- **Decision**: Audience is resolved to a deduplicated set of user IDs from individual users, groups (`GroupUser`), and "everyone" (members, viewers and guests, not suspended or deleted users for sending). Each member row records `addedVia` (`user`, `group`, `everyone`) and `sourceGroupId`. The first `addedVia` wins for display (spec assumption). The cap is 10,000 distinct users at start and on every change, checked before any write. Round 1 is created with the request; "Ask everyone again" creates the next `acknowledgement_rounds` row and sets all members to outstanding by definition (no confirmation exists in the new round).
- **Rationale**: Counting in the database keeps the 10,000 limit exact and dedupes people in several groups (spec acceptance 2.2).

### R8. Reminders and auto-close run in one daily cron task

- **Decision**: A `CronTask` subclass `AcknowledgementRequestsCronTask`, interval `daily`, with a `partitionWindow` stagger and a `limit`, does the following for open requests in batches:
  1. Auto-close requests where `dueAt + 30 days` has passed.
  2. For each open request with outstanding members, compute today's reminder kind: 3 days before due, on due date, or on due date plus 7n days until the close point.
  3. For each outstanding member, insert `acknowledgement_reminders(requestId, userId, sentOn)` with a unique key on `(requestId, userId, sentOn)`. If the insert succeeds, schedule the reminder email. A unique violation means one already went that day and nothing is sent. Confirmed members are never selected.
- **Nudge**: The owner's Nudge uses the same unique key for today, so a nudge never produces a second message for the same person on the same day. A member already reminded today is skipped with a count returned to the owner.
- **Timezones**: Due date is stored as the end of the due day in the workspace default timezone (spec assumption). If the server has no workspace timezone setting, use UTC and record that choice in the handoff.
- **Rationale**: Daily cadence matches the spec's day-granular rules. The unique key enforces the "one per person per day" rule even if the cron runs twice or the nudge races a scheduled send.
- **Alternatives considered**: Hourly cron (rejected: no hour-level rule). Per-request delayed Bull jobs (rejected: hard to cancel when a person confirms; the daily sweep naturally stops).

### R9. `policy.pdf`: no renderer exists in this checkout

- **Decision**: The evidence export defines a `PolicyPdfRenderer` seam that returns the PDF bytes for a document revision. This checkout has no implementation, and the existing PDF path refuses PDF with `IncorrectEditionError`. The export task therefore fails for this checkout with a clear message rather than producing a ZIP without `policy.pdf`. The seam is wired to the existing PDF pipeline once it is available in the edition that ships it.
- **Rationale**: The spec requires `policy.pdf` (FR-027) and an auditor-ready bundle without it would be rework. Silently shipping a partial bundle would be worse than failing loudly.
- **Impact**: User story 8 cannot be fully verified in this repository until the PDF renderer is provided. This is the main open dependency; see plan "Decisions to confirm".
- **Alternatives considered**: Substituting HTML or Markdown (rejected: spec names PDF explicitly and auditors matched it to the policy). Shipping the ZIP without the PDF (rejected).

### R10. Evidence export reuses the file operation lifecycle

- **Decision**: Add `FileOperationFormat.AcknowledgementEvidence`. `FileOperation.createExport` accepts the request. `FileOperationCreatedProcessor` dispatches to a new `AcknowledgementEvidenceExportTask`, which shares the upload, expiry, and `ExportSuccessEmail` path. The shared lifecycle code is extracted from `ExportTask` into a helper rather than copied. The CSV is streamed from a paginated query (`acknowledgements.csv` with the title and last-updated date in a header block, per FR-027 wording), and the ZIP is written with `ZipHelper` under entry and aggregate limits.
- **Rationale**: Expiry cleanup, notification email and download access already exist for exports.
- **Alternatives considered**: A new bespoke queue (rejected: duplicates expiry and email logic).

### R11. Realtime progress without leaking statuses

- **Decision**: Confirmation and change events emit `acknowledgement_requests.progress` containing only request ID, round, confirmed count and audience size to the `document-<id>` channel, which only readers of the document join. Clients that show the report refetch their filtered rows through the authorised report endpoint after a progress event (debounced). Per-person data never travels on sockets.
- **Rationale**: FR-038 and SC-003 (5 seconds). Keeps socket authorization unchanged and the report authorization in one place.
- **Alternatives considered**: A separate report room (rejected: a new authorization path for sockets). Per-person socket payloads (rejected: FR-038).

### R12. Concurrency

- **Decision**:
  - One open request per document (FR-004, FR-022): start locks the covered document rows `FOR UPDATE` inside the transaction, checks for an open request via `acknowledgement_request_documents`, and a partial unique index on `acknowledgement_requests(documentId) WHERE state = 'open'` backs it up for the root document.
  - Confirmation: insert with a unique index on `(roundId, userId, documentId)`. On a unique violation, read and return the existing row, so simultaneous confirmations produce one record each.
  - Immutability trigger on `acknowledgements` (R1).
- **Rationale**: Satisfies FR-011 and the spec's "two people confirm at the same moment" edge case without application-level locks on people.

### R13. Client architecture

- **Decision**:
  - MobX store `app/stores/AcknowledgementRequestsStore.ts` with `KeyedCoalescedFetch` keyed by document ID for banner and report loads, and a model `app/models/AcknowledgementRequest.ts`.
  - Components: request dialog (from `DocumentMenu`), banner (above the document content), report tab (beside History), "To confirm" sidebar section, and a public `/acknowledge/:token` landing page in `app/routes/index.tsx`, lazy loaded.
  - Sidebar uses `useLocationSelector` (AGENTS.md); memoized rows receive stable props; no `useLocation` in layout components.
  - Styling with styled-components; responsive breakpoints for the landing page on phone-sized screens (SC-002).
- **Rationale**: Follows the existing app architecture in `docs/ARCHITECTURE.md`.

### R14. Email content and sending rules

- **Decision**: One template `AcknowledgementRequestEmail` with a `kind` prop (`first`, `reminder`, `nudge`). Body: owner message, due date, first 600 characters of plain-text policy (`ProsemirrorHelper` plain-text output truncated after conversion), an "Open policy" action to the document URL, and an "Acknowledge" action to the link route. The `BaseEmail` category is `Notification`. The template does not consult user notification settings, satisfying FR-031 (verify with the existing email tests). Sends are scheduled from `afterCommit` and fan out in batches through a task, so a failed queue call never rolls back the committed request (AGENTS.md).
- **Rationale**: FR-031 and the spec's assumption on email preferences.

### R15. Email link confirmation for packs

- **Decision**: The email "Acknowledge" confirms the document the email is about (the parent for a pack). The landing page then lists the remaining covered documents, and each of those needs the in-app flow (sign-in required). A pack is "Confirmed" only when every covered document is confirmed (spec assumption).
- **Rationale**: Avoids attesting to documents the person did not see. Flagged because it makes pack completion slower for frontline staff.
- **Alternatives considered**: One click confirming every covered document (rejected: attests to unread content).

### R16. Testing approach

- **Decision**:
  - Server: colocated Vitest specs for policies, commands (start, confirm, record, ask-again, close, withdraw), the cron task (reminder selection, daily key, nudge limit, auto-close), the token resolver, CSV import validation, the audience resolver, and the immutability trigger (update and delete rejected). Route tests with `TestServer` for `acknowledgementRequests.*` and the link endpoints (unknown token gives the generic response). Tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.
  - Client: Vitest component tests for the dialog validation, banner states, and the typed-name guard.
  - Manual verification with the `verify-outline` skill for the end-to-end flows once the PDF seam is resolved.
- **Rationale**: Matches the existing test layout and the repository's verification rules.

## Rejected alternatives summary

- Storing the feature in `Event` or `Document` columns: rejected for retention and mutability reasons (R1).
- Hourly or per-request delayed jobs for reminders: rejected (R8).
- Per-person realtime payloads: rejected (R11).
- Community-plan gating: rejected because it would block every self-hosted install (R3).
