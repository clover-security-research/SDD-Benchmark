# Research: Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document records the technical decisions made while planning. No stakeholder was available for
questions, so every open point was decided from the specification, the PRD assumptions recorded in
[spec.md](./spec.md#assumptions), the repository's `AGENTS.md` rules and the existing code. Each entry
lists the decision, why it was made and what else was considered.

---

## R1. Where the feature lives (core vs plugin)

- **Decision**: Implement in core: models in `server/models/`, routes in `server/routes/api/acknowledgementRequests/`, `server/routes/api/acknowledgements/` and `server/routes/api/acknowledgementLinks/`, policies in `server/policies/acknowledgementRequest.ts`, tasks and processors in `server/queues/`, client stores in `app/stores/`, UI in `app/scenes/Document/components/Acknowledgements/` and `app/scenes/Acknowledge/`.
- **Rationale**: The feature touches document policies, memberships, the document scene, the notification system, exports, websockets and MCP. Plugins in `plugins/` extend integrations and settings screens and cannot hook into most of these without new extension points.
- **Alternatives considered**: A `plugins/acknowledgements` plugin. Rejected because it would need new plugin hooks for document policies, the document banner, the share notification path and the export task registry, which adds more surface than the feature itself.

## R2. Availability gating (plan, workspace setting, server switch)

- **Decision**: Availability is the conjunction of three checks, centralised in `AcknowledgementHelper.isAvailable(team)` (server) and mirrored by a `policies` ability so the client never computes it:
  1. Server switch: new env var `POLICY_ACKNOWLEDGEMENTS_ENABLED` (boolean, default `true`) in `server/env.ts` and exposed through `shared/env.ts` (FR-049 staged rollout).
  2. Plan: new `PlanFeature.PolicyAcknowledgements` in `shared/types/plans.ts`. Business and Enterprise get it automatically (`Object.values(PlanFeature)`). On self-hosted installs (`!env.isCloudHosted`) the feature is available regardless of plan because `Team.plan` always returns `Community` in this codebase.
  3. Workspace setting: new `TeamPreference.PolicyAcknowledgements` (boolean, default `true`) in `shared/types/team.ts`, editable by admins in Settings → Details (FR-048).
- **Rationale**: Reuses the existing entitlement (`teamHasEntitlement`) and preference mechanisms. Turning the preference off only gates reads and actions and never deletes data, so the data reappears when it is turned back on.
- **Alternatives considered**: Adding the feature to `Plan.Community` (that would enable it on the cloud free tier too). A per-team feature flag table (no precedent in this codebase).

## R3. Who is an owner, and permission matrix

- **Decision**: New cancan abilities on `AcknowledgementRequest` and `Document`:
  - `requestAcknowledgement` (Document): available, published (`!isDraft`), not a template, not archived/deleted, and `or(can(actor,"update",document), and(!collection.isPersonal, isTeamAdmin(actor, document)))`, plus `isTeamMutable`.
  - `manage` (AcknowledgementRequest): same owner test against the request's document; applies to update, new round, close, withdraw, nudge, export and report.
  - `read` (AcknowledgementRequest): `manage`, or `can(actor,"read",document)` while the request is not withdrawn. Read always returns the aggregate view only; per-person data is gated on `manage` in the presenter and in the report route.
  - `confirm`: the actor is an active audience member of an open request in the current round. The route also requires `AuthenticationType.APP`.
  - `recordInPerson`: the actor holds `GroupPermission.Admin` (shown in the UI as "Group admin" and called the "Manager role" in the spec) in at least one group that is part of the audience. For Everyone requests, any group counts. Per-target checks run in the command (R11).
- **Rationale**: The spec defines owners as anyone who can currently edit the document, with admins included (FR-001, FR-006). The exclusion of other users' personal collections matches the existing `manageUsers` rule. Admins never get access to personal content through this feature.
- **Alternatives considered**: A separate owner list, or reusing document owners (`PlanFeature.DocumentOwners`). The spec rejects a separate owner list.

## R4. One open request per document under concurrency (FR-002)

- **Decision**: A partial unique index `acknowledgement_requests(documentId) WHERE state = 'open'`. The create command also takes a `NO_KEY_UPDATE` lock on the document row (`lock.of: Document`) inside the transaction. A unique-constraint violation maps to `ValidationError("An acknowledgement request is already open for this document")` with the existing request id in the error payload, so the client can point the owner to it.
- **Rationale**: The database guarantees the invariant even across processes. The row lock gives a clean error instead of a raw constraint failure in the common case.
- **Alternatives considered**: An application-level check only (racy). A Redis lock (does not survive failover, and `AGENTS.md` asks for DB locks for row consistency).

## R5. Audience representation and size

- **Decision**: Store the audience *sources* on the request (`audienceEveryone boolean`, `audienceGroupIds uuid[]`, `audienceUserIds uuid[]`) and *materialise* individual people in `acknowledgement_audience_members` (one row per request and user, unique). Each row has `sources` (a JSONB set of `user`, `everyone` and `group:<id>` entries), `addedAt`, `removedAt`, `removedReason` and `linkGeneration`. Resolution SQL: active users of the team (`suspendedAt IS NULL`, `deletedAt IS NULL`, not invited-only placeholders) ∪ active `group_users` of the listed groups ∪ listed users. Each person appears once. Audiences above 10,000 people are rejected (FR-004) in both preview and create.
- **Everyone**: resolved when the request starts and again on each new round. People who join the workspace later are not added automatically (owners can add them or ask everyone again). This keeps "Everyone" from growing unbounded and matches the spec's focus on group joins (FR-007).
- **Group joins and leaves (FR-007)**: `AcknowledgementAudienceProcessor` handles `groups.add_user`, `groups.remove_user` and `groups.delete`. A join adds the member (or reactivates a removed row, bumping `linkGeneration`) and schedules the first email. A leave removes the person's source. When no source remains and the person has not confirmed every covered document in the current round, the row gets `removedAt`. People who have confirmed stay in the audience and are shown as Confirmed.
- **Rationale**: Materialised rows give an O(1) audience lookup for the banner, the To confirm list, reminders, progress and email-link validation, keep audience membership history (FR-045) and allow per-person access-grant tracking.
- **Alternatives considered**: Computing the audience on the fly from sources. Rejected because it cannot keep history, forces expensive joins in every reminder run and makes "Left the workspace" and "confirmed before leaving the group" hard to express.

## R6. Rounds and covered documents (FR-008, FR-036, US6)

- **Decision**: Table `acknowledgement_rounds(requestId, number, documentIds uuid[] ordered, startedAt, startedById)`. `acknowledgement_requests.currentRound` points to the latest round. For packs, `documentIds` is the root document followed by published, non-archived descendants in collection-structure order (from `Collection.documentStructure`, or `Document.getChildDocumentIds` for documents outside a collection's structure), fixed when the round is created. New rounds re-read descendants.
- **Rationale**: The array is immutable once written, which keeps it simple and avoids a fourth join table. The order is needed for "next unconfirmed document" and for the email page.
- **Alternatives considered**: A `acknowledgement_round_documents` join table. It adds rows without a query that needs them, because progress queries join responses on `documentId = ANY(round.documentIds)`.

## R7. "Exact version shown" (FR-014, FR-015, FR-022, FR-042)

- **Decision**:
  - **Fingerprint**: `AcknowledgementVersionHelper.fingerprint(document)` is the SHA-256 (hex) of a canonical serialisation of `{ title, content }`, where `content` is the persisted ProseMirror JSON (`document.content`, falling back to `DocumentHelper.toJSON`). Object keys are sorted for the canonical form.
  - **What the client gets**: every endpoint that shows covered documents to a confirming person (`acknowledgementRequests.info` for the viewer and `acknowledgementLinks.info`) returns `versions: [{ documentId, fingerprint }]` computed at load time.
  - **On confirm**: the client sends back the fingerprints it was shown. In the same transaction the server locks each covered document row (`NO_KEY_UPDATE`, `lock.of: Document`), recomputes the fingerprint and rejects with `AcknowledgementVersionChangedError` (HTTP 409, id `version_changed`) if any differs. Otherwise it upserts an immutable snapshot row in `acknowledgement_document_versions` (unique on `documentId, fingerprint`) holding the title, the ProseMirror JSON, a plain-text copy, `revisionId` (the latest revision if its content matches, otherwise null) and `capturedAt`. Responses reference that snapshot id.
- **Rationale**: Revisions are produced asynchronously and debounced, so the latest revision often does not match what the viewer saw. Revisions are also destroyed with the document on permanent delete (`Revision.clearData`), which breaks the 7-year retention (FR-045). A content-addressed snapshot owned by this feature is immutable, deduplicated across thousands of confirmations and directly renderable to PDF for the export (FR-042).
- **Known limitation**: The fingerprint is based on the persisted content. The collaborative editor saves within a few seconds, so for a very short window a viewer can see newer text than the persisted fingerprint. The recorded version is still exactly what the server served when the banner loaded. Once the change is persisted, a confirmation sent with the old fingerprint is rejected and the viewer reviews the new version.
- **Alternatives considered**: Storing `document.revisionCount` or `updatedAt` (not tied to content, and not retained after a permanent delete). Forcing a Revision on confirm (it is deletable, and creating one in the confirm path for 10,000 people is wasteful). Hashing Y.js state (not available outside the collaboration server).

## R8. Email Acknowledge link: token format and validation (FR-019–FR-025)

- **Decision**: Stateless HMAC token, verified against current DB state on every use:
  - Payload: `v1.<audienceMemberId>.<round>.<linkGeneration>`.
  - Signature: `HMAC-SHA256(key, payload)`, base64url, full 32 bytes. `key = HKDF-SHA256(env.SECRET_KEY, salt = "outline", info = "acknowledgement-link-v1")`, derived once at boot in `server/utils/AcknowledgementLinkHelper.ts`.
  - URL: `${team.url}/acknowledge/<base64url(payload)>.<signature>`. The page is a public SPA route.
  - Validation (`AcknowledgementLinkHelper.verify` followed by `AcknowledgementLinkHelper.load`): constant-time compare with `safeEqual`. The member exists and is not removed, and its `linkGeneration` matches. Round = `request.currentRound`. Request state is `open`. The feature is available for the team. The user is active (not suspended or deleted). No covered document is archived or deleted. **Any** failure returns the same `AcknowledgementLinkInvalidError` (HTTP 404, id `link_invalid`, generic message), with no hint of which check failed (FR-023, edge cases).
  - `linkGeneration` increments whenever a member is removed and re-added, so links sent before a removal stay dead (spec assumption "links … expire on … leaving the audience").
- **Rationale**: Unguessable (256-bit MAC), no per-link secret storage (FR-020), bound to person, request and round. A new round changes `round` and kills old links (FR-036). Reuses the existing `safeEqual` and `SECRET_KEY` patterns (cf. `NotificationSettingsHelper.unsubscribeToken`, `csrf.ts`). Key separation through HKDF avoids reusing `SECRET_KEY` directly.
- **Alternatives considered**: JWT signed with `SECRET_KEY` (bigger links, and validity still has to be checked against the DB). Random tokens stored per member (needs secret storage, which FR-020 rules out). Reusing the unsubscribe SHA-256 construction (not a MAC).

## R9. No recording on GET / prefetch (FR-021, SC-005)

- **Decision**: The email link opens the SPA route `/acknowledge/:token`. The page calls `POST acknowledgementLinks.info` (read-only) and only `POST acknowledgementLinks.confirm` (triggered by the **Confirm** button) records anything. The server never records on GET. The page sends `Referrer-Policy: no-referrer` and `<meta name="robots" content="noindex">`, and the token is not written to logs (the request logger's URL sanitiser masks the `/acknowledge/` path segment).
- **Rationale**: Scanners and previewers fetch URLs with GET and sometimes render JavaScript, but they do not click buttons. The existing unsubscribe flow uses a similar extra step (`follow=true`) to defeat prefetching.
- **Alternatives considered**: A server-rendered HTML form posting to the API. The SPA already has a public route pattern (`/s/:shareId`), and rendering the policy read-only reuses the shared editor in read-only mode.

## R10. Confirmation channels and session type (FR-016)

- **Decision**: `acknowledgements.confirm` uses `auth({ type: AuthenticationType.APP })`, which rejects API keys, OAuth and MCP. The command also rejects when `ctx.auth.user.id` is not an active audience member. Public link confirmation authenticates by the link token only and records the token's member. MCP exposes only read tools (R16).
- **Rationale**: This follows the existing pattern for sensitive routes (`auth.ts`, `oauthAuthentications`). The spec forbids non-interactive confirmation.
- **Alternatives considered**: An OAuth scope exclusion. Scopes can be wildcarded (`*`), so the authentication type is the stronger check.

## R11. Idempotent, immutable responses (FR-017, FR-044)

- **Decision**: Unique index `acknowledgement_responses(requestId, round, userId, documentId)`. Inserts use `INSERT … ON CONFLICT DO NOTHING RETURNING *` (Sequelize `bulkCreate` with `ignoreDuplicates`, followed by a re-select). If the response already exists, the existing row is returned unchanged with `created: false`. The model defines `@BeforeUpdate`, `@BeforeDestroy`, `@BeforeBulkUpdate` and `@BeforeBulkDestroy` hooks that throw. There are no update or delete routes. Foreign keys to `users` and `documents` use `ON DELETE SET NULL`, plus snapshot columns (`userName`, `userEmail`, `recordedByName`, `recordedByEmail`) and the version snapshot, so evidence survives user deletion or anonymisation and document permanent deletion. Only `teamPermanentDeleter` removes these rows, with a raw `DELETE … WHERE teamId` when an entire workspace is destroyed (the workspace owner's explicit action, outside FR-044's "user-facing function" scope).
- **Rationale**: The database guarantees "exactly one response" under concurrent tabs, email plus app, and manager recordings (edge case). Snapshots keep evidence readable (edge case "User removed from the workspace").
- **Alternatives considered**: A Postgres trigger forbidding UPDATE and DELETE. It would also block workspace deletion and test teardown, and the model guards plus the absence of any endpoint meet FR-044.

## R12. In-person recording and CSV import (FR-031–FR-034)

- **Decision**:
  - Picker endpoint `acknowledgements.recordable` returns outstanding, active audience members who share at least one group where the actor is `GroupPermission.Admin` and that group is in the audience (or any group, for Everyone requests). The actor is excluded.
  - `acknowledgements.recordInPerson({ id, userIds[≤500], briefedOn? })` re-checks each target with the same query inside the transaction. It records one response per covered document (method `in_person`, `recordedById`, `briefedOn`, the recorder's IP and user agent) and skips people who already have a response.
  - `acknowledgements.importInPerson({ id, attachmentId })`: the attachment must have `userId = actor.id`, `teamId = actor.teamId` and a CSV content type. Rows are parsed with the existing `@fast-csv/parse` dependency, streamed with a hard stop at 2,000 data rows and a byte limit, both enforced while reading (`AGENTS.md` security rule). Columns: `email` (required) and `date` (optional, `YYYY-MM-DD`). Emails are matched exactly and case-insensitively. The result lists `recorded` and `skipped[{ row, email, reason }]` with reasons `unknown_email`, `not_in_audience`, `not_managed`, `already_confirmed`, `invalid_date`, `future_date`, `before_request`, `self`, `duplicate`. A file over 2,000 rows is rejected as a whole.
  - Values from the CSV are never echoed into HTML without escaping (React escapes them).
- **Rationale**: Managers can only attest for the people they manage (spec assumption). Reusing an uploaded `Attachment` keeps the existing upload pipeline and storage limits.
- **Alternatives considered**: Multipart upload directly to the route (there is no precedent; attachments are the standard upload path).

## R13. Emails, reminders and the one-per-day rule (FR-026–FR-030)

- **Decision**:
  - New templates in `server/emails/templates/`: `AcknowledgementRequestEmail` (first email, also used for added members and new rounds), `AcknowledgementReminderEmail` (slot reminders and nudges), `AcknowledgementOwnerNoticeEmail` (owners: "people without access" for late group joins, FR-011). Request and reminder emails are transactional, which means no `unsubscribeUrl` and no settings check (FR-028). `beforeSend` reloads the member and request and returns `false` when the member was removed, the user is suspended or deleted, the request is no longer open, the round changed or the member has confirmed (covers late sends after the queue lagged).
  - Subject: `Please confirm: <title> (due <date>)`. The date is formatted in the recipient's `timezone`, or UTC. The excerpt is the first 600 characters of `DocumentHelper.toPlainText` for the root document. The message is rendered as plain text, because React escapes it and it is never parsed as Markdown.
  - Delivery ledger `acknowledgement_deliveries(requestId, round, userId, kind, slot, sentOn date)`. `kind` is one of `request`, `reminder` or `nudge`. Unique indexes: `(requestId, round, userId, slot)`, which makes each slot at-most-once, and a partial unique `(requestId, userId, sentOn) WHERE kind IN ('reminder','nudge')`, which enforces at most one reminder per request per day, nudges included (FR-027, SC-006). A row is inserted with `ON CONFLICT DO NOTHING` *before* the email is scheduled, in the same transaction, and the email is scheduled from `afterCommit` (`AGENTS.md`). A conflict means the email was already sent, so it is skipped.
  - Slots: `due-3` (dueAt − 3 days), `due` (dueAt), `overdue-<n>` (dueAt + 7·n days). `AcknowledgementRemindersTask` (CronTask, hourly, partitioned with `partitionWindow`) computes the current slot per open request. A slot already marked sent for a person is never re-sent, even when the due date moves (edge case). Moving the due date only changes which future slots exist.
  - Time zone: the `Team` model has no time-zone field, so slot days are computed in **UTC**. The spec assumption allows UTC when the workspace has no default time zone. Dates shown to people use their own `timezone`.
  - Auto-close: `CloseExpiredAcknowledgementRequestsTask` (CronTask, daily) closes open requests where `dueAt + 30 days < now` (FR-030).
  - In-app notification: new `NotificationEventType.RequestAcknowledgement = "acknowledgement_requests.create"` (default `true`). It is created by `AcknowledgementRequestNotificationsTask` through the normal `Notification` path, so app and chat delivery respect user settings (FR-029). `EmailsProcessor` gets **no** case for it, because the transactional email is sent separately and must not be duplicated.
  - Fan-out for 10,000 people: `AcknowledgementRequestNotificationsTask` processes members in batches of 500 (`findAllInBatches`), each batch in its own short transaction.
- **Rationale**: The ledger makes every guarantee DB-enforced and idempotent across worker retries.
- **Alternatives considered**: Redis-based per-day throttling (not durable, and it cannot prove "never re-sent"). Storing `lastRemindedAt` on members (cannot express per-slot at-most-once).

## R14. Access grants (FR-009–FR-012, US7)

- **Decision**:
  - Preview computes, per covered document, the audience members for whom `can(user, "read", document)` is false. The check is done in bulk: users with membership through the collection, a group, the document, or a team-wide collection permission. The bulk resolver lives in `AcknowledgementAccessHelper` and reuses `Document` scopes, `UserMembership` and `GroupMembership`.
  - If `can(requester, "manageUsers", document)` holds for every covered document needing grants, create `UserMembership { documentId, userId, permission: DocumentPermission.Read, createdById: requester.id }` for each person lacking access. Each grant is recorded in `acknowledgement_access_grants(requestId, audienceMemberId, userId, documentId, userMembershipId, grantedPermission, grantedAt)`. The `documents.add_user` events carry `data.acknowledgementRequestId`. `DocumentAddUserNotificationsTask` skips the "shared with you" notification when that field is present (the request email covers it), while the websocket and sharing panel update as usual (FR-010).
  - Otherwise creation fails with `ValidationError` listing the user ids that lack access (FR-011).
  - Late group joins: grants are made only if the request's *creator* still passes `manageUsers`. If not, the member is created with `noAccess = true` and owners are emailed and notified (FR-011, US7-3).
  - Revocation on withdraw, or on leaving before confirming: for each grant, lock the `UserMembership` (`UserMembership.findOneForUpdate`). Delete it **only if** it still exists, `permission === grantedPermission`, `updatedAt <= grantedAt` and `createdById` is unchanged. Otherwise someone changed it through normal sharing and it is kept (FR-012). Closing never revokes.
- **Rationale**: Editors cannot widen access beyond their sharing rights (spec assumption). Grants are visible and attributed like any share.
- **Alternatives considered**: Implicit read access computed from audience membership in the document policy. Rejected because it would be invisible in the sharing panel and would complicate every `read` check.

## R15. Privacy of per-person data across channels (FR-037–FR-039, SC-005)

- **Decision**:
  - `presentAcknowledgementRequest(request, { viewer, canManage })` returns `progress { confirmed, total }`, the viewer's own `myStatus` and the request metadata. It *never* includes other people's data. Per-person rows come **only** from `acknowledgementRequests.report`, which calls `authorize(user, "manage", request)`.
  - Websockets: on any change, `WebsocketsProcessor` emits `acknowledgementRequests.update` with the aggregate payload only (`id, documentId, state, currentRound, dueAt, progress`) to the document's normal channels (`getDocumentEventChannels`, the same audience that receives `documents.update`). The respondent also gets `acknowledgements.myStatus` on `user-<id>`. Owners viewing the Report refetch rows through the authorised endpoint when they receive the aggregate event (debounced 1 s), so per-person data never travels over a socket (FR-039).
  - The audit log (`events.list?auditLog=true`) is admin-only by existing policy. Events store counts and ids, not typed names.
- **Rationale**: One authorised path for per-person data is easy to test and review.
- **Alternatives considered**: Emitting per-person rows to `user-<ownerId>` channels. Every editor counts as an owner, so this would fan out to many sockets, and the set of owners changes as permissions change.

## R16. MCP tools (FR-050)

- **Decision**: New `server/mcp/tools/acknowledgements.ts` with read-only tools: `list_acknowledgement_requests` (the caller's outstanding requests, or a document's request history when the caller is an owner) and `get_acknowledgement_request` (same presenter and visibility as REST). Both are gated with `AuthenticationHelper.canAccess("acknowledgementRequests.list" | ".info", scopes)`. There is no confirm tool, and REST `acknowledgements.confirm` rejects MCP authentication anyway.
- **Alternatives considered**: None, because the spec forbids confirmation over MCP.

## R17. Evidence export (FR-040–FR-043, SC-008)

- **Decision**:
  - Reuse `FileOperation` (type `export`) with new `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"`, `documentId` set and `options.acknowledgementRequestId`. `FileOperationCreatedProcessor` schedules `ExportAcknowledgementEvidenceTask`, a subclass of `ExportTask` that reuses its lifecycle, upload, expiry and the existing success and failure emails. The download link goes to `fileOperations.redirect`, which requires sign-in.
  - Policy: extend `canAccessSource` in `server/policies/fileOperation.ts` so that, for this format, the actor must still pass `manage` on the request (owner/admin, FR-040). Evidence exports are excluded from the workspace export list for non-creators.
  - ZIP (yazl, streamed): `acknowledgements.csv`, `versions/<documentSlug>-<fingerprint[0..12]>.pdf` for every referenced version snapshot and `current/<documentSlug>.pdf` for the current version of each covered document. The CSV starts with commented header lines (`# Policy: …`, `# Exported at: …`, `# Request: …`, `# Round: …`), followed by one table that holds every round (a `round` column, current round first). The `version_file` column maps each row to its PDF. Full format in [contracts/evidence-export.md](./contracts/evidence-export.md).
  - CSV injection: every cell goes through the existing `CSVHelper.sanitizeValue` and `CSVHelper.escapeCSVField` (`shared/utils/csv.ts`). `sanitizeValue` already prefixes `'` before `=`, `+`, `-`, `@` and similar characters. It is extended to also neutralise a leading `\t` or `\r`, which it currently strips or lets through (FR-043, US3-8).
  - PDF rendering: this codebase has **no** server-side PDF renderer (`documents.export` throws `IncorrectEditionError` for PDF). Add the pure-JS dependency `pdfkit` (MIT, no headless browser) and a focused `server/utils/AcknowledgementPdfRenderer.ts` that renders a version snapshot's ProseMirror JSON. It supports headings, paragraphs with marks, lists, checklists, blockquotes, code blocks, tables, horizontal rules and notices, and renders images and embeds as labelled placeholders. Each PDF has a header with the title, `Version <fingerprint>` and capture time, plus page numbers. The CSV and PDFs together let an auditor match each person to the exact text (SC-003). The general PDF export feature stays unchanged and edition-gated.
  - Scale (SC-008): rows are streamed from a cursor in batches of 1,000. Version PDFs are deduplicated by fingerprint, so 10,000 respondents of one version produce one PDF.
- **Alternatives considered**: A headless Chromium renderer (heavy dependency, not available on self-hosted images). HTML instead of PDF (FR-042 requires PDF). A new export table (duplicates the FileOperation lifecycle).

## R18. Rate limiting (FR-025, FR-051)

- **Decision**: Per-IP: `rateLimiter(RateLimiterStrategy.TwentyFivePerMinute)` on `acknowledgementLinks.info`, `RateLimiterStrategy.TenPerMinute` on `acknowledgementLinks.confirm`, `acknowledgements.confirm`, `acknowledgements.recordInPerson` and `acknowledgements.importInPerson`, `FivePerHour` on `acknowledgementRequests.export` and `TenPerHour` on `acknowledgementRequests.nudge`. Per-link: a keyed `RateLimiterRedis` on `Redis.ephemeralClient` (`AGENTS.md`), key `ack-link:<audienceMemberId>`, at 30 requests per 10 minutes for info and confirm. Exceeding a limit returns the standard 429.
- **Alternatives considered**: Only per-IP limits (a shared tablet or a NAT would let one link be hammered from many IPs, and the spec asks for both).

## R19. Request metadata (IP, browser)

- **Decision**: Store `ipAddress` (from `ctx.request.ip`, which already respects `PROXY_HEADERS_TRUSTED`/`PROXY_MAX_IPS_COUNT`) and `userAgent` (`ctx.request.get("user-agent")`, truncated to 512 characters) on each response. They are shown in the Report to owners and admins only, and included in the export CSV as `ip_address` and `user_agent`. The spec's CSV list does not name them, but US3's "device" column does, so they are included for "it wasn't me" investigations.

## R20. Audit events (FR-047)

- **Decision**: New event names in `server/types.ts` (`AcknowledgementRequestEvent`): `acknowledgement_requests.create`, `.update`, `.new_round`, `.close`, `.withdraw`, `.nudge`, `.export`, and `acknowledgements.confirm` (with `data.method` and `data.documentCount`) and `acknowledgements.record_in_person` (with `data.count` and `data.recorderId`). They are created through `Event.createFromContext`/`createWithCtx` so `actorId`, `ip` and `teamId` are recorded, and they appear in the admin audit log. Auto-close uses `actorId = null` and `data.reason = "expired"`. Confirmations from the email link use the respondent as actor.
- **Note**: `CleanupOldEventsTask` prunes events. The evidence of record is the response table, which is not pruned. The audit trail is supplementary.

## R21. Client architecture

- **Decision**:
  - Models `app/models/AcknowledgementRequest.ts`. Stores `app/stores/AcknowledgementRequestsStore.ts` (keyed by id, with `observable.map`-based lookup `byDocumentId` per `AGENTS.md`) and an in-memory `AcknowledgementReportStore` for report rows that is not persisted in RootStore and is scoped to the Report component. Fetch deduplication uses `KeyedCoalescedFetch` keyed by document id.
  - UI: `DocumentAcknowledgementBanner` (rendered in `Document.tsx` under `Notices`), `RequestAcknowledgementDialog` (audience picker reusing the share-dialog user and group search, with a live count through debounced `acknowledgementRequests.preview`), `AcknowledgementReport` (route `/doc/:slug/acknowledgements`, tab next to History in the right sidebar), a "To confirm" section in the left sidebar or Home, `RecordInPersonDialog`, and the public scene `app/scenes/Acknowledge/` mounted at `/acknowledge/:token` outside `<Authenticated>` in `app/routes/index.tsx`.
  - Strings go through `t()`; translation strings are extracted automatically (`AGENTS.md`).
- **Rationale**: This follows existing patterns (AccessRequests, Insights panel, Share scene).

## R22. Retention (FR-045)

- **Decision**: No cleanup task touches acknowledgement tables. Document permanent delete sets `documentId` to NULL on the request and keeps the title in the version snapshot and `documentTitle` on the request. `UserDeletedProcessor` does not touch audience, response or grant rows (memberships are removed by existing code, and grants become orphaned references, which is harmless). Snapshot columns keep names and emails as they were at response time.
- **Alternatives considered**: Soft-delete (`paranoid`). Rejected because responses must not be deletable at all.
