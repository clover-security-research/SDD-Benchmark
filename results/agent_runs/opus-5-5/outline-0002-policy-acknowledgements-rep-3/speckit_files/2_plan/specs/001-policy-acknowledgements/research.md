# Research: Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Date**: 2026-12-12

Nobody was available to answer clarification questions, so each item below is an informed decision. Each records the decision, the rationale and the alternatives considered. Every item refers to existing code in this repository.

---

## R1. Who counts as an "owner" and who may manage a request

- **Decision**: A request's owners are anyone for whom `can(user, "update", document)` holds on the request's root document, plus workspace admins (`isTeamAdmin`). The creator gets no permanent special rights; the creator's id is stored for display and audit only. The new abilities live in `server/policies/acknowledgementRequest.ts`:
  - `createAcknowledgementRequest` on Document requires all of the following:
    - `update`
    - the document is published, active, non-template and non-archived
    - the feature is enabled (R15)
  - `manage` on AcknowledgementRequest means the actor can update the root document, or is a team admin.
  - `readReport` is the same as `manage`.
  - `acknowledge` means the actor is in the audience, the request is open, the feature is on and the actor can `read` the covered document.
  - `recordInPerson` means the request is open and `isGroupAdmin` holds for at least one in-scope group. The per-person scope is checked in the command.
- **Rationale**: Matches FR-001/FR-005 and US4-6: when the original owner loses edit access, others with edit rights take over automatically. Reuses existing `update` semantics including collection permissions and memberships.
- **Alternatives**: A stored `ownerIds` list. Rejected because it drifts from real permissions. `Document.ownerIds` (the DocumentOwners feature) is not universal.

## R2. Automatic view access respects `manageUsers`

- **Decision**: Before sending, `acknowledgementAudienceSyncer` evaluates `can(member, "read", coveredDoc)` for each audience member and covered document. For those who cannot read, it checks `can(actor, "manageUsers", coveredDoc)`.
  - If the actor can manage users, a `UserMembership` with permission `DocumentPermission.Read` is created with `createdById = actor.id`. Its id is stored in `acknowledgement_audience_members.grantedMembershipIds`. An `acknowledgement_requests.access_granted` event is recorded.
  - Otherwise the `create`/`update` endpoints return `400 AcknowledgementAccessError` with `{ userId, documentId }[]`, which the dialog shows (FR-009).
  - When someone is added later through a group, the request's `createdById` user, or the most recent updater if the creator lost `manageUsers`, is the acting principal. If that user cannot manage users, the member is stored with `accessStatus = cannot_open` and no email is sent.
- **Rationale**: Follows the spec decision "automatic view access requires permission to manage access". `manageUsers` is the existing ability behind the sharing dialog.
- **Alternatives**: Granting on edit rights alone was rejected by the spec. Group memberships on the document were rejected because they would grant access to whole groups, including members outside the audience.

## R3. Withdraw revokes only request-granted access

- **Decision**: On withdraw, the command loads each audience row's `grantedMembershipIds`. It destroys each `UserMembership` that still exists with permission `Read` and `createdById` equal to the granting actor. Each destroy is individual and passes `ctx`, so `documents.remove_user` events and websocket processing still run (AGENTS.md bulk-deletion rule). Memberships that were later upgraded or replaced are left alone. Access the person gets some other way, through a collection or group, is unaffected because only the request's own row is removed.
- **Alternatives**: A `sourceId` link on `UserMembership`. Rejected because `sourceId` already means "inherited from parent membership".

## R4. Immutable confirmations and retention

- **Decision**:
  - The `acknowledgements` table is append-only. The model throws in `@BeforeUpdate`, `@BeforeDestroy`, `@BeforeBulkUpdate` and `@BeforeBulkDestroy`.
  - A migration adds a PostgreSQL trigger, `acknowledgements_immutable`, that raises on any `UPDATE`. `DELETE` is allowed only when the session setting `outline.allow_acknowledgement_purge = 'on'` is present. Only `teamPermanentDeleter` sets it, inside its transaction, and workspace deletion is out of the retention scope.
  - `documentId` and `userId` are plain UUID columns with no FK cascade. The `name` and `email` fields are snapshotted at confirmation time.
  - Confirmed text lives in `acknowledgement_versions`, which is likewise not cascaded from documents.
  - Requests are never physically deleted while confirmations exist; they use state `withdrawn` instead.
  - `documentPermanentDeleter` and `CleanupDeletedDocumentsTask` are left unchanged, because no FK points at documents.
- **Rationale**: FR-014 and SC-004 require that nothing can edit a record, including model mistakes or admin SQL through the app. The trigger is defence in depth.
- **Alternatives**: Soft-delete (paranoid) columns. Rejected because they still allow edits. A separate append-only store was rejected as over-engineering.

## R5. "Exact version presented" (FR-012, US1-8)

- **Decision**:
  - A version is identified by `contentHash = sha256(JSON.stringify(DocumentHelper.toProsemirror(document).toJSON()))`, the same canonical JSON the server persists, plus the title.
  - `acknowledgementRequests.info`, `acknowledgements.preview` (email page) and the MCP `get` tool return `versions: { [documentId]: contentHash }` along with the content they display.
  - The client keeps the hash it received when the document was opened. A `documents.update` websocket event does not change it silently; the banner switches to "This policy changed — review the latest version", and only a deliberate review refreshes the stored hash.
  - On confirm, the client sends `versionHash`. The server reads the document under `LOCK.SHARE` in the confirmation transaction and recomputes the hash. A mismatch gives `409 AcknowledgementVersionMismatch`.
  - On a match, the server upserts `acknowledgement_versions (documentId, contentHash)` with `title`, `content` (JSONB) and `text`, using `ON CONFLICT DO NOTHING`, and references that row.
- **Rationale**: This uses what the server knows was presented, deduplicates storage across thousands of confirmations of the same version, and handles revision lag.
- **Alternatives**: Linking to `Revision` rows. Rejected because revisions are created on a debounce and can be deleted with the document. `document.updatedAt` was rejected because it changes on metadata-only saves and cannot be verified against the content.

## R6. At most one confirmation per person, document and round (FR-013)

- **Decision**: A unique index on `acknowledgements(requestId, round, userId, documentId)`. `acknowledgementCreator` inserts with `ON CONFLICT DO NOTHING RETURNING *`. On conflict it selects and returns the existing row with `201 → 200` and `data.alreadyConfirmed = true`. Concurrent app and email attempts both resolve to the single row.

## R7. Email link token (FR-017, FR-019)

- **Decision**: `AcknowledgementTokenHelper`:
  - Format: `base64url(requestId) . base64url(userId) . round . base64url(HMAC-SHA256(key, "ack:v1:" + requestId + ":" + userId + ":" + round))`.
  - `key = HKDF(env.SECRET_KEY, salt = request.secret)`, where `request.secret` is 32 random bytes stored on the request.
  - Verification uses `safeEqual` (`server/utils/crypto`). It then checks that:
    - the request is `open`
    - `round === request.round`
    - the team preference and env switch are on
    - the user is active (not suspended or deleted)
    - the audience row is active
    - the user can read the document (FR-010)
  - Every failure throws the same `AuthorizationError("This link is no longer valid")` without revealing details. Failed verifications increment a Redis counter keyed by IP in `Redis.ephemeralClient`, and more than 20 failures in 10 minutes gives a 429. Both token endpoints also use `rateLimiter(RateLimiterStrategy.TenPerMinute)`.
  - The token has no time expiry; validity follows the open round (spec default).
- **Rationale**: Binding to the round means earlier-round links stop working after a re-ask. The per-request secret lets an operator invalidate all links of one request by rotating it. HMAC follows the existing `ShareSubscription` token pattern.
- **Alternatives**: A JWT signed with `user.jwtSecret`. Rejected because rotating a user's jwtSecret on sign-out would break links unexpectedly. Random tokens stored per row were rejected because they add a lookup table and give no extra security.

## R8. No recording on link open (anti-prefetch)

- **Decision**: The email links to the SPA route `/acknowledge/:token`. The page `POST`s `acknowledgements.preview` to fetch content and then `acknowledgements.confirmFromEmail` only when the person clicks Confirm. A GET to the page renders the SPA shell and records nothing. The shell carries `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex`, and the token is never logged (it is added to the logging sanitizer key list as `token`).
- **Alternatives**: A server-rendered form with a GET-then-POST flow. Rejected because the SPA already renders read-only ProseMirror content consistently, the same way shares do.

## R9. Reminders, slots and the one-per-day limit (FR-020)

- **Decision**: `AcknowledgementRemindersTask` is a `CronTask` with `{ interval: TaskInterval.Hour, partitionWindow }`.
  - Each run iterates open requests in partitions and works out which slots are due for today: `due-3`, `due-0` and `weekly-N` for N ≥ 1 after the due date.
  - Dates are computed in UTC from `dueAt`. The workspace has no time-zone setting; this is a recorded limitation.
  - For each outstanding, active member who can open the policy, it inserts into `acknowledgement_deliveries (requestId, round, userId, kind, slot, sentOn)`. A unique index on `(requestId, round, userId, slot)` guarantees once per slot, and a unique index on `(requestId, userId, sentOn)` guarantees once per day.
  - The insert uses `ON CONFLICT DO NOTHING`. The `EmailTask` is scheduled only when a row was inserted, in `afterCommit`, and scheduling failures are non-fatal.
  - A slot blocked by the daily limit is retried on the next run, the following day.
  - The same run auto-closes requests where `dueAt + 30 days < now` (FR-006).
  - Nudges use slot `nudge:<yyyy-mm-dd>`, and first emails use `initial`.
- **Rationale**: Database uniqueness makes repeated runs idempotent (US2-8).

## R10. Groups, users and document lifecycle (FR-006, FR-008, edge cases)

- **Decision**: The new `AcknowledgementsProcessor` (registered in `server/queues/processors/index.ts`) handles these events:

| Event | Action |
|---|---|
| `groups.add_user` | Add to open requests that include the group. Go through access check R2, send the first email once, and send an in-app notification. |
| `groups.remove_user` | Set `removedAt` unless the person is still included through another route or has confirmed in any round. |
| `users.create` and `users.activate` | Add to `everyone` requests. A returning person with no current-round confirmation becomes outstanding. |
| `users.suspend` and `users.delete` | No row change. Status is derived as "Left the workspace". |
| `documents.archive`, `documents.delete` and `documents.unpublish` on the root or a covered document | Close the request (`closedReason`). |
| `groups.delete` | Treated as removal of every member of the group. |

  - Audience membership is materialized in `acknowledgement_audience_members` with `sources` (an array of `user`, `group:<id>` and `everyone`).
- **Decision (Everyone)**: "Everyone" stays current, so new and reactivated workspace members join the audience. This mirrors the group behaviour and the meaning of "all active members". Guests are included, as the spec says.

## R11. Evidence export format

- **Decision**: Add `FileOperationFormat.AcknowledgementEvidence = "acknowledgement-evidence"`. `acknowledgementRequests.export` creates a `FileOperation` (type `export`, `documentId`, `options.acknowledgementRequestId`), and the existing `FileOperationCreatedProcessor` dispatches it to `ExportAcknowledgementEvidenceTask`.
  - The task writes a ZIP with `yazl` containing:
    - `evidence.csv`, with columns as in [contracts/evidence-export.md](./contracts/evidence-export.md)
    - `versions/<n>-<short-hash>.pdf`, or `.html` when PDF rendering is unavailable
    - `current-version.(pdf|html)`
    - `manifest.json` with SHA-256 checksums of every file
  - It reuses `ExportSuccessEmail` and the `fileOperations.redirect` flow.
  - `server/policies/fileOperation.ts` gets a branch for this format: only `fileOperation.userId === actor.id` or a team admin can download, and the user's current access to the source document is not re-checked.
- **PDF caveat**: In this repository, PDF export throws `IncorrectEditionError("PDF export is not available in the community edition")`. The task therefore renders each version with `DocumentHelper.toHTML(…, { includeStyles: true, centered: true })`. If the edition provides PDF rendering, the same HTML is converted to PDF; otherwise the self-contained, print-ready HTML is shipped. File names are the same apart from the extension, and the manifest records the format. This is a deviation from FR-032 in the community edition, recorded for review.
- **Formula neutralisation**: Any cell beginning with `=`, `+`, `-`, `@`, tab or CR is prefixed with `'` (US3-6).
- **Performance**: Rows are streamed from the database in batches of 1,000 and written to the CSV stream. Versions are deduplicated by `acknowledgement_versions.id`.

## R12. Privacy of responses and live updates (FR-028, FR-029)

- **Decision**: There are two presenters:
  - `presentAcknowledgementRequest(request, { viewer, canManage })` always includes aggregates (`confirmedCount`, `outstandingCount`, `audienceCount`, `overdueCount`) and `myStatus`, `myAcknowledgements` and `myProgress` (`confirmed`/`total` documents). It never includes rows, recorders, typed names, IPs or user agents unless `canManage` is true, and even then rows come only from `acknowledgementRequests.report`.
  - `presentAcknowledgementReportRow` is used only by `report` (paginated) and the export.
- **Websockets**: `WebsocketsProcessor` emits `acknowledgementRequests.progress` to `getDocumentEventChannels(document)` (readers) with aggregates only. It emits `acknowledgements.create` with the person's own record to `user-<userId>`, and `acknowledgementRequests.update` with aggregate fields to the document channels. Owners' Report panels refetch `report` (debounced 1 s) when they receive a progress event, so per-person data is authorized per request and never broadcast.
- **Notifications**: In-app notifications reference the request only, with no counts of others.

## R13. CSV sign-in sheet (FR-024)

- **Decision**: `acknowledgementRequests.importSheet` uses the existing `multipart()` middleware with `maximumFileSize = 1 MB`. The upload is streamed through `@fast-csv/parse` with `headers: true` and `maxRows: 2001`. If row 2,001 is reached, parsing stops and the request is rejected with `ValidationError` before anything is written.
  - Rows are validated:
    - email is matched case-insensitively in the team
    - scope is checked (R1, `isGroupAdmin`)
    - duplicates are caught
    - dates are parsed as ISO `yyyy-mm-dd` and must be ≤ today and ≥ `request.createdAt`
  - Valid rows are inserted in one transaction using the R6 conflict logic. The response returns `results: { row, email, outcome, reason? }[]`.
  - The sheet is not persisted. Audit events reference the count of rows and a hash of the file.
- **Alternatives**: Storing the sheet as an Attachment. Rejected because it is not needed and would create a retention burden.

## R14. Client architecture

- **Decision**:
  - Add `AcknowledgementRequestsStore` (extends `Store`) and `AcknowledgementsStore`. Fetching uses `KeyedCoalescedFetch` keyed by documentId.
  - The banner is an `observer` component in `Notices.tsx`'s area. It uses `useComputed` to derive `isOutstanding` and `progressLabel`, which avoids re-rendering on unrelated store changes.
  - The Report panel is a right-sidebar route `/doc/:slug/acknowledgements`, matched like `matchDocumentHistory`. It is reached through a "Report" tab beside History.
  - The dialog uses the existing user/group picker pattern from the sharing UI and calls `acknowledgementRequests.audienceCount` (debounced 300 ms) for the live count, the guest count and access issues.
  - The Home scene gets a **To confirm** tab backed by `acknowledgementRequests.list?filter=pending`.
  - The public page `app/scenes/Acknowledge` renders content with the read-only shared editor, as the share scene does.
  - Actions are defined in `app/actions/definitions/acknowledgements.tsx` and gated by policies from `PoliciesStore`.

## R15. Feature gating (FR-033, FR-034)

- **Decision**:
  - The server env switch is `POLICY_ACKNOWLEDGEMENTS_ENABLED` (boolean, default `true`) in `server/env.ts` and is exposed through `presentEnv` to the client.
  - The team preference is `TeamPreference.PolicyAcknowledgements` (boolean, default `true`).
  - The plan entitlement is `PlanFeature.PolicyAcknowledgements`. It is automatically part of Business and Enterprise through `Object.values(PlanFeature)`.
  - A helper, `isAcknowledgementsEnabled(team)`, returns `env && preference && (!isCloudHosted() || teamHasEntitlement(team, PolicyAcknowledgements))`. Self-hosted installations are always on Community in this repository, so they are not plan-gated.
  - Every policy, token check, cron run and email `beforeSend` calls the helper. Turning the feature off keeps the data.

## R16. Settings location

- **Decision**: No "Settings → Features" page exists (see `app/hooks/useSettingsConfig.ts`). Add a "Features" heading in Settings → General (`app/scenes/Settings/Details.tsx`) with a "Policy acknowledgements" switch, saved through `team.setPreference` as other preferences are.
- **Alternatives**: A new settings page. Rejected because it is a single toggle.

## R17. Integration method (FR-036, US7-2)

- **Decision**: `method = integration` whenever `ctx.state.auth.type` is `API`, `MCP` or `OAUTH`, and `in_app` only for `APP`. MCP tools are `list_acknowledgement_requests`, `get_acknowledgement_request` and `acknowledge_document`, registered behind a new scope `acknowledgements.*` mapped by `AuthenticationHelper` (read and write). The MCP `acknowledge_document` tool calls `acknowledgementCreator` directly and therefore keeps the same validations: audience, typed name, version hash and FR-010.

## R18. Audit events (FR-035)

- **Decision**: Events are created through the model `saveWithCtx`/`createWithCtx` path, which writes `events` rows with IP and authType. Names:
  - `acknowledgement_requests.create`, `.update`, `.reask`, `.close`, `.withdraw`, `.nudge`, `.export`, `.access_granted` and `.access_revoked`
  - `acknowledgements.create`, with `data.method`
  - `acknowledgements.record_in_person`, with the recorder, count and sheet hash

They appear in the existing audit log (`events.list` for admins, gated by `PlanFeature.AuditLog` as today). Event `data` never includes IP or user-agent beyond the standard `ip` column.
