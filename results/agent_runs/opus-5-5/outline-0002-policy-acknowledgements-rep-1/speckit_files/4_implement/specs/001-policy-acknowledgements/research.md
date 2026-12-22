# Research: Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the plan's Technical Context. Nobody was available to answer questions, so each item records a decision made from the spec, the repository's conventions (`AGENTS.md`, `docs/ARCHITECTURE.md`) and the existing code it builds on.

---

## R1. Where the feature lives in the monorepo

- **Decision**: Implement it as a core feature across `server/`, `app/` and `shared/`, not as a plugin under `plugins/`.
- **Rationale**: The feature changes core models (`UserMembership`, `Team` preferences, `Event` types, `PlanFeature`), core processors (websockets, group membership, document lifecycle), core policies, the document scene and the MCP tool set. Plugins in this repository wrap integrations (Slack, GitHub, storage); they don't add core document behaviour. Access requests (`server/models/AccessRequest.ts`, `server/routes/api/accessRequests/`) are the closest existing feature and live in core.
- **Alternatives considered**: A plugin (`plugins/acknowledgements`). Rejected because plugin hooks don't cover policies, websockets presenters, the document banner or `UserMembership` columns.

## R2. Persistence model and immutability of acknowledgements (FR-015, FR-018, FR-039)

- **Decision**: Use seven new PostgreSQL tables: `acknowledgement_requests`, `acknowledgement_request_documents`, `acknowledgement_request_targets`, `acknowledgement_audience_members`, `acknowledgements`, `acknowledged_versions` and `acknowledgement_deliveries`. Add one new column, `user_permissions.acknowledgementRequestId`. All are created with Sequelize migrations (`yarn sequelize migration:create`). Acknowledgements are append-only. This is enforced in three layers:
  1. The Sequelize model rejects updates and destroys in `@BeforeUpdate`, `@BeforeDestroy` and `@BeforeBulkUpdate`/`@BeforeBulkDestroy` hooks, and it has no `updatedAt` or `deletedAt`.
  2. A PostgreSQL trigger on `acknowledgements` and `acknowledged_versions` rejects `UPDATE`, and rejects `DELETE` unless the transaction set `SET LOCAL outline.allow_evidence_delete = 'on'`. Only `teamPermanentDeleter` sets that variable.
  3. No API endpoint updates or deletes these rows.
- **Rationale**: G1 and FR-018 require that nobody, admins included, can edit or delete evidence. The trigger also guards against future code paths, cascades and bulk operations. Whole-workspace deletion (`server/commands/teamPermanentDeleter.ts`) is the only legitimate removal path. It already runs in a transaction, so a session-local flag is narrow and auditable.
- **Alternatives considered**: (a) Model hooks only. Rejected because bulk `destroy` without `individualHooks`, raw queries or FK cascades bypass them. (b) A separate append-only log store. Rejected because it adds infrastructure that self-hosted installs don't have. (c) Revoking DELETE privileges from the app's DB role. Rejected because the same role must run workspace deletion and migrations.

## R3. Surviving document, revision and user deletion (FR-039, SC-005)

- **Decision**:
  - Evidence tables reference documents and users **without cascading FKs**. `documentId`, `userId` and `recordedById` are plain UUID columns with an index, or FKs with `ON DELETE NO ACTION` only where the referenced row is soft-deleted (users are paranoid and anonymised, not hard-deleted, by `UserDeletedProcessor`). They never use `ON DELETE CASCADE`. `teamId` keeps an FK to `teams` because workspace deletion is the one allowed removal.
  - `acknowledgement_audience_members` stores `nameSnapshot` and `emailSnapshot` at the time the person is added. `acknowledged_versions` stores the full ProseMirror `content`, `title` and a `contentHash`, independent of `revisions`.
  - Permanent document deletion (`documents.permanent_delete`, `EmptyTrashTask`, `CleanupDeletedDocumentsTask`) and revision cleanup never touch these tables. Tests cover each path.
- **Rationale**: Revisions cascade with documents, and `UserDeletedProcessor` anonymises user rows. Evidence has to stay readable after both.
- **Alternatives considered**: Pointing acknowledgements at `revisions.id`. Rejected because revisions are created on a debounce, so the latest edit might not have one yet. They are also deleted with the document.

## R4. Identifying "the version shown to the person" (FR-014, FR-023, US1-AS9)

- **Decision**: Every read path that shows a covered document to an audience member also returns that document's `updatedAt`. This includes the document scene, which already has `document.updatedAt` and receives live updates, and the email confirm page's `acknowledgements.emailInfo`. The confirm call sends `versions: { [documentId]: updatedAt }`. In the confirm transaction, the server locks each covered document row (`LOCK.NO_KEY_UPDATE`, `lock.of: Document`) and compares timestamps:
  - If they're equal, it upserts an `acknowledged_versions` row from the document's current `content` (keyed by `documentId + contentHash`, `ON CONFLICT DO NOTHING`) and records the acknowledgement against it.
  - If they differ, it returns `409 DocumentChanged` with the fresh `updatedAt`. The client reloads the latest text and asks the person to review it before they confirm again.
- **Version identifier**: The version identifier shown in reports and exports is `acknowledged_versions.id` plus `documentUpdatedAt`. The latest `revisionId` at or before `documentUpdatedAt` is also stored as an informational link when one exists (`Revision.findAt`).
- **Rationale**: A confirmation is never attributed to text the person didn't see. Snapshots are content-addressed, so 10,000 people who confirm the same version share one snapshot row (SC-008).
- **Alternatives considered**: (a) Hashing the content on the client. Rejected because ProseMirror/Y.js serialisation on the client isn't byte-identical to the server's. (b) Always recording "latest at confirm time". Rejected by the spec.

## R5. Email Acknowledge link and token design (FR-022 to FR-025, US2)

- **Decision**:
  - **Link format**: `${team.url}/acknowledge/${token}`. The token is `base64url(audienceMemberId + ":" + round) + "." + base64url(HMAC-SHA256(env.SECRET_KEY, "acknowledgement:" + teamId + ":" + requestId + ":" + audienceMemberId + ":" + round))`. The exact format is in [contracts/email-confirm.md](./contracts/email-confirm.md). It is compared with `safeEqual` from `server/utils/crypto.ts`.
  - **Opening the link**: `GET /acknowledge/:token` is a client-side route in `app/routes/index.tsx`, available with or without a session. It renders a static SPA shell, so the server records nothing on a GET (US2-AS1, AS5). The page then calls `POST acknowledgements.emailInfo` to load the content and `POST acknowledgements.emailConfirm` to confirm. Link-preview bots and scanners fetch only the shell.
  - **Validity**: The server checks validity on every call. The member must exist and not be removed. The round must equal `request.round`. The request must be `open`. The user must not be suspended or deleted. The team preference must be on, the server flag on and the plan entitled. The HMAC must match. Every failure returns the same generic `AuthorizationError` with a `reason` code the page maps to friendly copy, and no policy text is included.
  - **Rate limiting**: `rateLimiter(RateLimiterStrategy.TenPerMinute)` on `emailConfirm` and `TwentyFivePerMinute` on `emailInfo`, keyed by IP (existing middleware, `Redis.ephemeralClient`).
  - **Session and CSRF**: The endpoints use no session (`auth` is not applied), so a forwarded link acts only for the original recipient. CSRF middleware isn't relevant because no cookie authenticates them.
- **Rationale**: Binding the token to round and member makes re-ask, removal and closure invalidate old links without storing token state. Using `SECRET_KEY` makes tokens unforgeable without the server secret. Splitting the read and the POST confirm protects against prefetchers, as the spec decided.
- **Alternatives considered**: (a) A per-member random secret column, like `ShareSubscription`. Rejected because it needs extra state and rotation on re-ask, and HMAC over round already does that. (b) JWT via `getJWTToken`. Rejected because it's larger, carries an expiry we don't want, and is still not revocable. (c) Server-rendered HTML page. Rejected because it duplicates the editor's read-only rendering. The SPA already renders read-only documents for shares.

## R6. Unauthenticated read-only rendering scope (FR-024, edge case "Unauthenticated policy view")

- **Decision**: `acknowledgements.emailInfo` returns only the covered documents' `id`, `title`, `icon`, `color`, ProseMirror `data` (from `DocumentHelper.toJSON`, with attachment URLs signed for a short lifetime as the share flow does), `updatedAt`, the request's `message`, `dueAt`, `requireTypedName`, the member's `name` and the existing acknowledgement summary if one exists. The page renders the content with the existing read-only `Editor` and no sidebar, search, comments, navigation or sharing. Mentions to other documents render as plain text, without links or unfurls.
- **Rationale**: This meets the scope rule and reuses the `Shared` scene's read-only editor patterns.
- **Alternatives considered**: Creating a temporary public `Share`. Rejected because it exposes the document beyond the member and outlives the round.

## R7. Who is an "owner" and who sees what (FR-006, FR-034, FR-035, G4)

- **Decision**: Add a new policy file, `server/policies/acknowledgementRequest.ts`, with cancan abilities:
  - `read`: `can(actor, "read", document)` and the request is not withdrawn. Withdrawn requests are readable only by admins.
  - `manage` (update, reask, close, withdraw, nudge): `can(actor, "update", document)` or `isTeamAdmin`, and the request is `open`.
  - `viewReport`/`export`: `can(actor, "update", document)` or `isTeamAdmin`, in any state. Withdrawn requests are admin only.
  - `confirm`: the actor is an active audience member and the request is open and enabled.
  - `recordInPerson`: the actor manages (`GroupPermission.Admin`) at least one group in the request's targets, or any group when the target is Everyone.
- **Presenter split**: `presentAcknowledgementRequest(request, { viewer })` always returns the public shape: state, dates, message, round, counts and `myStatus`. Per-person rows come only from `acknowledgementRequests.report`, which authorizes `viewReport`. The `policies` payload tells the client which actions to show.
- **Rationale**: The server enforces privacy for every path, as FR-034 requires. List endpoints reuse the public presenter, so a list can never leak per-person rows.
- **Alternatives considered**: One presenter that strips fields based on a role flag. Rejected because it's easy to regress. Separate endpoints make the boundary explicit and testable.

## R8. Live updates without leaking per-person data (FR-035, SC-006)

- **Decision**: Add two event families in `server/types.ts` (`AcknowledgementRequestEvent`, `AcknowledgementEvent`) and handle them in `WebsocketsProcessor`. **Per-person data is never carried on a socket.**
  - **Public broadcast**: `acknowledgementRequests.create|update|close|withdraw|reask` and `acknowledgements.create` emit an `entities` payload to `getDocumentEventChannels(event, document)`. The payload holds only the public request shape: `{ id, documentId, state, round, dueAt, confirmedCount, audienceCount, updatedAt }`, with no names and no `myStatus`.
  - **Confirming person**: The person who confirmed also gets their own `myStatus` on `user-${userId}`, so their other tabs and devices update.
  - **Report tab**: When an open Report tab receives that `entities` signal, it calls `acknowledgementRequests.report` again (debounced 1s, `KeyedCoalescedFetch`). That endpoint authorizes `viewReport`, so new rows appear live only for owners and admins.
- **Rationale**: `server/services/websockets.ts` joins rooms only at connection time (team, user, collection and group), and it has no authorized dynamic-join handler. Signalling plus an authorized refetch keeps every per-person byte behind the policy check (G4, SC-004). It still updates within the 5-second budget (SC-006).
- **Alternatives considered**: (a) Broadcasting full rows and hiding them on the client. Rejected because it violates G4. (b) A new authorized `join` socket handler for a per-request report room. Rejected because it adds socket protocol surface and room-revocation complexity for little gain. (c) Emitting rows to each owner's `user-` room. Rejected because computing "everyone who can edit" per confirmation is expensive and goes stale.

## R9. Audience resolution, group sync and scale (FR-003 to FR-005, FR-009, SC-008)

- **Decision**:
  - **Targets**: Targets are stored as rows in `acknowledgement_request_targets` (`type: user | group | everyone`).
  - **Resolution**: Resolution runs in a command, `acknowledgementAudienceSyncer`, using set-based SQL: direct user IDs ∪ `group_users` for target groups ∪ all active users of the team for Everyone (members, viewers and guests, excluding suspended and deleted users). It then diffs against active `acknowledgement_audience_members` and bulk-inserts or soft-removes (`removedAt`) members in batches of 1,000 inside a transaction.
  - **Size limit**: The resolved count is checked against 10,000 (and against 0) before any insert, so oversize requests create nothing (FR-005).
  - **Each member's `sources`**: stored as JSONB (`{ direct: boolean, groupIds: string[], everyone: boolean }`) and always replaced, never mutated, per AGENTS.md.
  - **Live sync**: A new `AcknowledgementAudienceProcessor` listens to `groups.add_user`, `groups.remove_user` and `groups.delete` and re-syncs every open request that targets the group. Users who leave are removed only if they have no acknowledgement in any round and no remaining source (FR-009).
  - **"Everyone"**: "Everyone" is resolved at creation, audience update and re-ask. New workspace users are **not** added live. This decision is recorded because the spec only requires live sync for groups, and adding every new hire to past requests would surprise owners. Owners re-sync by saving the audience or using Ask everyone again.
  - **Preview**: `acknowledgementRequests.preview` runs the same resolution with `COUNT` queries only. The dialog debounces calls and shows total, guest and non-guest access-grant counts (FR-004).
  - **Email fan-out**: First emails are queued after commit in batches by `AcknowledgementNotificationsTask`, with per-member jobs at low priority. This meets "10,000 queued within 5 minutes" (SC-008).
- **Rationale**: Set-based SQL keeps a 10,000-person audience in seconds. Soft removal preserves the audit trail.
- **Alternatives considered**: Resolving groups lazily at read time. Rejected because status, reminders and evidence need a stable, auditable member list with name and email snapshots.

## R10. View-access grants on the owner's behalf (FR-010 to FR-012, US6)

- **Decision**:
  - **Grant row**: A grant is a `UserMembership` with `permission: DocumentPermission.Read`, `createdById: request.createdById` and the new column `acknowledgementRequestId`.
  - **Eligibility**: A grant is made only when the target user can't already read the document and the acting owner currently passes the same checks as `documents.add_user`: `can(owner, "manageUsers", document)` and `can(owner, "read", user)`, plus the guest rules. The check is extracted from the route into a reusable helper, `DocumentPermissionHelper.canShareWith(actor, document, user)`.
  - **Packs**: Grants are evaluated per covered document, parent first, because document memberships cascade to children through `sourceId`.
  - **People who can't be granted access**: They are stored on the member (`accessBlockedDocumentIds`) and reported in the request response and the report as "Can't open the policy" (US6-AS4).
  - **Owner without edit access**: When a later group join happens but the requesting owner can no longer edit or share, no grant is made. Current owners get an in-app notification (US6-AS6).
  - **Revocation**: Grants are revoked by deleting only memberships whose `acknowledgementRequestId` matches. This happens on removal without confirmation and on withdrawal. Memberships from other sources are untouched (FR-012).
  - **Sharing panel**: The panel shows the label "Added for acknowledgement request by {owner}" by reading `acknowledgementRequestId` on the membership presenter.
- **Rationale**: Grants reuse existing permission machinery, so `can(user, "read", document)`, websockets and collaboration authorization work unchanged. The column lets grants be revoked precisely.
- **Alternatives considered**: A special "acknowledgement read" bypass in the document policy. Rejected because it spreads special cases across every read path and the collaboration server.

## R11. Reminders, nudges and the one-email-per-day cap (FR-019 to FR-021, FR-037, SC-007)

- **Decision**:
  - **Scheduler**: A new hourly `CronTask`, `AcknowledgementRemindersTask` (`TaskInterval.Hour`, partitioned with `getPartitionWhereClause()` on `acknowledgement_requests.id`). It finds open, enabled requests with outstanding members whose slot boundary has passed. Slots are `due-3d`, `due` and `week-N`, computed in the recipient's `user.timezone`, falling back to the request's `timezone` (the creator's timezone captured at creation), then UTC. The repository has no workspace timezone, so this resolves the spec's "workspace default time zone" assumption.
  - **Delivery ledger**: `acknowledgement_deliveries` has unique indexes `(audienceMemberId, round, slot)` and `(audienceMemberId, deliveredOn)` where `deliveredOn` is the recipient's local calendar date. Each send first inserts the ledger row with `ON CONFLICT DO NOTHING` in a short transaction and enqueues the email only when the insert succeeded. A slot that collides with the daily cap is recorded with `suppressed = true` so it's never retried.
  - **Nudges**: Nudges use slot `nudge-<localDate>`, so repeated presses on the same day send nothing (US3-AS6).
  - **Emails**: `AcknowledgementRequestedEmail` and `AcknowledgementReminderEmail` (new `BaseEmail` templates in `server/emails/templates/`). In `beforeSend`, each one reloads the member and request and returns `false` if the member is no longer outstanding, the request isn't open, the feature is off or the user is suspended or deleted. This follows the AGENTS.md pattern for checks at send time. The emails deliberately **ignore notification preferences** (FR-021), so the template sets no unsubscribe category.
  - **In-app notification**: A new `NotificationEventType.RequestAcknowledgement` creates a `Notification` for the app and chat channels through the existing `NotificationsProcessor`. Its email channel is disabled by default and hidden in settings, so the dedicated email isn't duplicated.
- **Rationale**: Unique constraints make exactly-once per slot and per day safe under concurrent cron partitions and retries.
- **Alternatives considered**: Redis counters for the daily cap. Rejected because the cap must survive Redis flushes and also serves as delivery evidence.

## R12. Auto-close and lifecycle closures (FR-007, FR-008, edge cases)

- **Decision**:
  - **Auto-close**: The same hourly task closes open requests where `now > dueAt + 30 days` (`closedReason: "expired"`).
  - **Document lifecycle**: A processor closes the open request (`closedReason: "document_archived" | "document_deleted" | "document_moved"`) on `documents.archive`, `documents.delete`, `documents.move` (when moved to a different collection) and `documents.permanent_delete`.
  - **Withdrawal**: Withdrawing sets `state = withdrawn` and `withdrawnAt`. It revokes request-granted access and hides the request from non-admins. When the request has zero acknowledgements, it's hard-deleted along with its members, targets, deliveries and covered documents, after its audit event is written.
- **Rationale**: Closure is centralised in model methods (`AcknowledgementRequest.close()` and `withdraw()`), with commands handling side effects that span models.
- **Alternatives considered**: Keeping withdrawn requests with zero acknowledgements. That is allowed ("MAY be deleted"), but deleting them keeps tables clean and is what the PRD intended.

## R13. In-person recording and CSV import (FR-026 to FR-029, US4)

- **Decision**:
  - **Individual records**: `acknowledgementRequests.recordInPerson` takes `{ id, userIds[], briefingDate? }`. Eligibility per person: the person is an active audience member, is outstanding in the current round and is currently in a group the actor manages (`group_users.permission = admin` for the actor; the group is a target, or any group for Everyone).
  - **CSV import**: `acknowledgementRequests.importSignInSheet` takes `{ id, attachmentId }`. The `Attachment` must belong to the actor's team and the actor must be its owner (`authorize(actor, "read", attachment)`). The file is streamed through `@fast-csv/parse` (already a dependency) with a row cap enforced while reading. Reading stops at row 2,001 and the import is rejected with nothing recorded (FR-029). Header validation requires `email` and optionally `date` in ISO `YYYY-MM-DD`.
  - **Row processing**: Rows are processed synchronously for up to 2,000 rows in one transaction, and the endpoint returns the per-row result (`recorded | already_confirmed | unknown_email | not_in_audience | not_in_your_group | invalid_date`). Email matching uses `lower(email) = lower(:email)` within the team.
  - **Version**: In-person records store the version current at recording time (a snapshot like R4, without the displayed-version check).
- **Rationale**: 2,000 rows is small enough for a request-path transaction, and it gives the manager immediate feedback. Streaming with a cap follows the AGENTS.md rule to enforce limits while reading.
- **Alternatives considered**: A background task with an emailed result. Rejected as unnecessary latency at this size.

## R14. Evidence export (FR-038, SC-003, SC-008)

- **Decision**:
  - **File operation**: Reuse `FileOperation` with a new `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"`. `documentId` is set and `options.acknowledgementRequestId` is stored. A new `ExportAcknowledgementEvidenceTask` runs on the existing `FileOperationCreatedProcessor` path and produces a ZIP with `yazl`:
    - `evidence.csv`: header comment rows (document title, request start, due and close dates, export time), then one row per audience member per round per covered document. CSV cells are escaped against formula injection by prefixing `= + - @` with `'`.
    - `versions/<versionId>-<timestamp>.pdf` and `.html` for each distinct acknowledged version plus the version current at export.
  - **Delivery**: Completion reuses `ExportSuccessEmail` and the download link mechanism of `fileOperations.redirect`. That link is authorized to the export's `userId` and to admins through the existing `fileOperation` policy (FR-038).
  - **PDF rendering**: The community edition has no PDF export (`IncorrectEditionError` in `documents.export`). Each version is therefore rendered to self-contained HTML with `DocumentHelper.toHTML`, which is full fidelity. A PDF is produced from the same version by a new `server/utils/EvidencePdfRenderer.ts` that uses `pdfkit`, a pure-JS dependency with no headless browser. It walks the ProseMirror JSON (headings, paragraphs, lists, tables as text grids, code, quotes) and stamps the version identifier and timestamp on every page. If an edition registers a richer HTML-to-PDF renderer, the task prefers it.
  - **Scale**: The CSV streams rows from a cursor in batches of 1,000 to keep memory bounded for 10,000 people (SC-008).
- **Rationale**: The spec requires PDFs in every self-hosted edition, so a dependency-light renderer is needed. The HTML copy keeps exact fidelity for auditors.
- **Alternatives considered**: (a) Puppeteer/Chromium. Rejected because it's too heavy for self-hosted images. (b) HTML only. Rejected because it doesn't meet FR-038's PDF requirement.

## R15. Feature switches and plan entitlement (FR-041, FR-042)

- **Decision**:
  - **Workspace switch**: New `TeamPreference.PolicyAcknowledgements` (boolean, default `true`) in `shared/types/team.ts`, editable by admins in `app/scenes/Settings/Preferences.tsx` with the existing preference UI.
  - **Server switch**: New `env.POLICY_ACKNOWLEDGEMENTS_ENABLED` (`@IsBoolean`, default `true`) in `server/env.ts`, exposed to the client through `presentEnv` for staged rollout.
  - **Plan**: New `PlanFeature.PolicyAcknowledgements`, automatically included in Business and Enterprise through `Object.values(PlanFeature)`. Availability is `env.POLICY_ACKNOWLEDGEMENTS_ENABLED && (!isCloudHosted() || teamHasEntitlement(team, PlanFeature.PolicyAcknowledgements))`.
  - **Helper**: One helper, `AcknowledgementHelper.isAvailable(team)`, and a separate `isEnabled(team)` (available and preference on) gate every path.
  - **When disabled**: Creation, confirmation, emails, banners and To confirm all require `isEnabled`. Reports and exports require only `isAvailable` plus admin, so data stays reachable when the preference is off (FR-041).
- **Rationale**: These follow existing patterns for team preferences, env flags and entitlements.

## R16. Audit events (FR-040)

- **Decision**: Write `Event` rows through the model hook context (`createContext` / `saveWithCtx`) for `acknowledgementRequests.create|update|reask|close|withdraw|export`, `acknowledgements.create` (`data.method`) and `acknowledgements.record_in_person`. Access grants and revocations reuse `documents.add_user` and `documents.remove_user` events with `data.acknowledgementRequestId`. These names go in the audit-visible event list used by `events.list` with `auditLog: true`.
- **Rationale**: This reuses the existing audit log, which admins can already see when `PlanFeature.AuditLog` is enabled.

## R17. API versus assistant confirmation (FR-017, FR-043, US8)

- **Decision**:
  - **API restriction**: `acknowledgements.create` uses `auth({ type: AuthenticationType.APP })` (session only, the same approach as the passkey and email routes). API keys and OAuth/MCP tokens get `AuthorizationError`.
  - **MCP tools**: New tools in `server/mcp/tools/acknowledgements.ts`: `list_acknowledgement_requests` (To confirm, or by document) and `get_acknowledgement_request` (public shape, plus report rows when `viewReport`). They are scoped with `AuthenticationHelper.canAccess("acknowledgementRequests.list" | ".info" | ".report", scopes)`. No confirm tool is offered.
  - **Scopes**: The new methods are added to the read and write scope maps in `shared/helpers/AuthenticationHelper.ts`.
- **Rationale**: An attestation that a person read a policy has to come from that person.

## R18. Client architecture (app/)

- **Decision**:
  - **Models and stores**: New MobX models `AcknowledgementRequest` and `Acknowledgement` in `app/models/`, and stores `AcknowledgementRequestsStore` and `AcknowledgementsStore` in `app/stores/` registered in `RootStore`. The stores use `KeyedCoalescedFetch` for `fetchForDocument(documentId)` and `fetchToConfirm()`.
  - **UI**: A `DocumentNotice`-style banner in `app/scenes/Document/components/AcknowledgementBanner.tsx` rendered through `Notices.tsx`, with a pack counter and a next-document link. The request dialog (`app/components/AcknowledgementRequestDialog/`) reuses the existing user and group pickers from sharing. A Report tab sits beside History (`/doc/:slug/acknowledgements`, lazy loaded), with filters and virtualised rows. There is a To confirm list in Home (`homePath()/:tab` with a new `to-confirm` tab). The in-person dialog has a picker and CSV upload through the existing attachment upload helper. The public confirm scene is `app/scenes/AcknowledgeConfirm/`, routed in `app/routes/index.tsx` for both signed-in and anonymous users.
  - **Actions**: New entries in `app/actions/definitions/documents.tsx` (Request acknowledgement, View report).
  - **Rendering**: `useComputed` keeps the banner's `isOutstanding` narrow, and components get stable props, per AGENTS.md.
- **Rationale**: This matches existing patterns for document notices, history routes, the home tabs and the share scene.

## R19. Concurrency and idempotency (FR-015, edge case "Concurrent confirmations")

- **Decision**:
  - **Uniqueness**: Unique index `acknowledgements (audienceMemberId, documentId, round)`. Confirm inserts with `ON CONFLICT DO NOTHING RETURNING *`. When nothing is returned, it selects and returns the existing row with HTTP 200, so the result is identical for app, email and double taps.
  - **One open request per document**: A partial unique index `acknowledgement_requests (documentId) WHERE state = 'open'` (FR-002). A conflict maps to `ValidationError("This document already has an open acknowledgement request")` with the open request's ID.
  - **Locking**: Re-ask, audience update, close and withdraw lock the request row with `LOCK.NO_KEY_UPDATE` (`lock.of: AcknowledgementRequest`) so they serialise with confirmations, which read the request under `LOCK.KEY_SHARE`.
- **Rationale**: Database constraints are the only reliable guard across app instances.

## R20. Testing approach

- **Decision**: Vitest throughout, with collocated `*.test.ts`:
  - **Models**: hooks, immutability and the trigger.
  - **Commands**: audience sync, grants and revocation.
  - **Routes**: `server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts` and `server/routes/api/acknowledgements/acknowledgements.test.ts`, covering privacy for each endpoint and role, token tampering, round and closure invalidation, rate-limit wiring, and APP-only confirm.
  - **Tasks**: reminder slots and the daily cap with fake timers, and auto-close.
  - **Export**: CSV content, versions included and formula escaping.
  - **Processors**: group sync and lifecycle closure.
  - **Websockets**: room authorization.
  - **MCP**: tool tests.
  - **Client**: store and banner logic tests in `app/`.
  - **Server test hygiene**: Files that use `vi.mock` start with `// @vitest-isolate true`.
  - **End-to-end**: Validation uses the `verify-outline` skill (see [quickstart.md](./quickstart.md)).
- **Rationale**: These are the repository's testing conventions from AGENTS.md.
