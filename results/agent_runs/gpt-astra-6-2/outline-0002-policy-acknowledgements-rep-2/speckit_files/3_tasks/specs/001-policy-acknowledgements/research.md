# Research decisions for Policy Acknowledgements

### Ordinary sharing and audience changes

**Decision.** Calculate effective read permissions using recipient-scoped document/collection memberships. Freeze the root and eligible canonical descendant UUIDs at launch and reissue, using Document.findAllChildDocumentIds and a stable display order. Recompute preview counts, the 10,000-person cap and missing grants at commit. Extract the membership creation path from documents.add_user to grant explicit Read with request context, actor manageUsers authority on each affected document and actor read authority on the target user. Keep stronger or inherited access intact. Use a single launch transaction for grants, audience, chapters and pending invitations. New members go through the same checks under the current request owner's authority.

**Rationale.** server/policies/document.ts distinguishes read, update, share and manageUsers. server/routes/api/documents/documents.ts stores visible UserMemberships with an ordering index, defaults permission to the recipient's preference, and can overwrite an existing permission. server/models/Document.ts has the subtree CTE. Grant only when genuinely missing and explicitly specify Read. Set-based expansion and chunked writes in the same transaction keep duplicate sources from multiplying grants or invitations.

**Alternatives considered.** Public share links cannot express private per-person access. Invoking the HTTP membership endpoint per person can partially commit a launch. Group-wide grants could admit future members before request eligibility checks.

### Exact text and durable evidence

**Decision.** Present a read-only, server-issued snapshot for review across app, email and MCP. Capture canonical ProseMirror JSON, title, source document ID, source modification time and stable evidence ID from one persisted version. Bind the view and confirm commands to that same snapshot, retain first-write identity/device/time separately and reuse snapshots across attestations for the same version. Preserve the final reference text for every covered document before archive/hard deletion. Store workspace-scoped identity copies and evidence independently of cascading live records. Use a unique round/person/document constraint and return the committed winner after a competing insert.

**Rationale.** server/queues/processors/RevisionsProcessor.ts builds ordinary revisions from debounced events and skips some updates. server/commands/documentPermanentDeleter.ts cascades into revisions and schedules attachment deletion. An ordinary revision pointer alone cannot establish what was displayed or support seven-year offline exports. Capture any policy-bearing inline media needed for faithful offline rendering in private retained storage.

**Alternatives considered.** Confirming the latest revision at submission could acknowledge unseen text. Computing historical reports from current users and memberships loses names, departed staff and prior group rosters.

### Briefing authority

**Decision.** For each submission intersect current active round membership, current membership in the named group, the actor's explicit GroupUser permission Admin for that group, and the round's selected group IDs or Everyone. Use one eligibility query for picker, CSV and write-side checks. Reject briefing records where personal typed name is required.

**Rationale.** server/models/GroupUser.ts stores the group role. server/policies/utils.ts isGroupAdmin also accepts workspace administrators. Exact group-manager membership satisfies the narrower briefing rule without broadening attendance authority through generic report or group management rights.

**Alternatives considered.** Applying group update ability alone admits administrators lacking that manager assignment. Checking a client-supplied group against only the attendee roster allows unrelated groups.
### RPC, MCP and live disclosure

**Decision.** Place a validated Koa RPC router beside `server/routes/api/documents/`, scope every lookup to the workspace and pass current abilities and actor identity to shared commands. Use separate reader, manager-picker and named-report presenters. Register three OAuth-scope-filtered tools following `server/mcp/tools/notifications.ts` and `server/mcp/util.ts`. Treat aggregate WebSocket updates as invalidations that cause an authorized, coalesced refetch from the document scene.

**Rationale.** The existing server already applies authenticated pagination and policy checks. Shared schemas and commands give MCP the same cross-field checks as the app. A neutral invalidation conveys no attendee identity even if an editor and reader share a document channel.

**Alternatives considered.** Client-side redaction would send named evidence to every reader. A second MCP write implementation could accept a different revision or identity.

### Passwordless email

**Decision.** Use a dedicated scoped flow with an inert landing page, explicit review and submission. On an unrecognized or shared device, prove access with an expiring, single-use code delivered only to the original active mailbox. A matching active Outline session may supply identity on a recognized personal device. Do not remember shared-device identity. Keep scoped review sessions short-lived and guard write requests against CSRF. Reuse mail presentation and rate limiting from `server/emails/templates/` and `server/middlewares/rateLimiter.ts`.

**Rationale.** The sign-in machinery in `plugins/email/server/auth/email.ts` is designed for account login. A passwordless reviewer needs access only to the relevant chapter, round and receipt, even with workspace email sign-in disabled.

**Alternatives considered.** A bearer link serving full text on GET fails the forwarded-link scenario. A mandatory workspace login excludes shared-tablet users.
### Durable delivery and calendar
- **Decision.** Use PostgreSQL delivery intents and Bull tasks through `server/queues/tasks/base/CronTask.ts` and `BaseTask.ts`. After commit enqueue IDs and periodically drain pending intents. Unique first-invite key per round/person and separate unique reminder key per request/person/workspace-local date cover manual and scheduled reminders together. Use a workspace IANA timezone preference with UTC fallback. On the current local date, schedule on due−3, due and due+7n for positive n, closing first at due+30. Re-enable skips missed dates. Use one outstanding chapter per email.
- **Rationale.** Queue dedup alone cannot enforce a calendar quota across rounds/retries. Reload recipient, current round, deadline, assignment, chapter access, feature and outstanding state immediately at send, using a serialized dispatch claim shared with closure/completion. Create transactional email subclasses under `server/emails/templates/` independently of opt-outs. Route optional inbox/chat through existing `server/queues/processors/NotificationsProcessor.ts` and delivery preferences. Share one delivery key with provider where supported. Track ambiguous SMTP handoffs for reconciliation rather than blindly resending.
- **Alternatives considered.** Scheduling all future messages at launch leaves obsolete deadlines and messages after withdrawal. The invite reminder task and subscription-only notification pipeline do not cover these rules.

### Portable evidence
- **Decision.** Scope a private ZIP operation to requester, workspace, request and round. Reuse temp-file/stream upload and state handling from `server/queues/tasks/ExportTask.ts`, plus cleanup, but implement round-specific loading and authorization at queue, render and download. Email an application link. Scope generic file-operation list/info/redirect paths too. Pin an export-time read view before rendering, select last retained content for deleted documents, and keep input evidence separate from short-lived generated ZIPs.
- **Rationale.** The community route in `server/routes/api/documents/documents.ts` rejects PDF export and `server/converters/PdfConverter.ts` is an input converter. Provide a server-side, edition-independent policy PDF renderer (proposed PDFKit with embedded licensed Unicode fonts), walking retained structured content in reading order, including lists, tables and text alternatives. Validate representative scripts, multi-page chapters and exact text against offline attested source copies. Include stable IDs, manifest, per-document evidence and CSV escaping/formula neutralization.
- **Alternatives considered.** Calling the current document export or browser print would lose deleted content, require a client and fail on community installations. Permanent object links would bypass current authority.

### Entitlement, audit and outcome measures
- **Decision.** Extend `shared/types/plans.ts`, `shared/utils/PlanHelper.ts` and server team preferences. Self-hosted defaults on regardless of plan. On cloud combine Business/Enterprise entitlement, staged workspace cohort and default-on admin preference. The community `server/models/Team.ts` exposes a default plan getter, so exercise the host-provided plan at that boundary in cloud tests. Keep history authorization independent of active-use gating. Add an admin Features settings entry to this checkout.
- **Rationale.** A single server capability covers workers, email, client, RPC and MCP consistently. Emit typed `server/models/Event.ts` lifecycle events transactionally with immutable IDs and method, restricting named audit views to authorized admins. Do not put device/name evidence in broadcast payloads. Evidence outlives ordinary event cleanup.
- **Alternatives considered.** UI-only switches leave delivery active. Operational StatsD counters (`server/logging/Metrics.ts`) alone lose cohort/median denominators. Calculate requests per distinct active workspace in the reporting window (include zeros), round elapsed time to first observed 90% active completion, method counts among immutable confirmations, delivered reminders/confirmations and exports/closed requests. Record the threshold once per round as membership changes, distinguish repeated downloads from export operations, and handle zero denominators explicitly. Expose low-cardinality aggregate metrics without email, IP, user or request IDs.
