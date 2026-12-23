# Research: Policy Acknowledgements

## Decisions

### Persistence and lifecycle

- **Decision**: Add dedicated Sequelize records for requests, audience sources and members, covered documents, rounds, round recipients, immutable responses, export operations, and durable acknowledgement audit events. Put state-changing operations in transactional server commands and register the models through the existing model index.
- **Rationale**: The feature needs relational uniqueness, owner/admin authorization, group membership reconciliation, and response history independent of the generic event log. `Event` is useful for platform audit activity but `CleanupOldEventsTask` removes old events, so it cannot be the seven-year evidence store. The `AccessRequest` model and API are the closest local patterns.
- **Alternatives considered**: Store the workflow in generic `Event` JSON; rejected because it is not a durable relational workflow and events are cleaned up. Add fields to `Document`; rejected because a document can have multiple rounds, per-user responses, and per-document policy-pack status.

### Audience and response consistency

- **Decision**: Store selected users, groups, and the Everyone selection as request audience sources. Materialize one unique request audience member per person, then snapshot round recipients. Resolve Everyone to active workspace users at creation; reconcile included groups when `GroupUser` membership changes. Enforce one response for each round recipient and covered document with a PostgreSQL unique constraint. Lock affected request and document rows in a deterministic order for lifecycle changes and covered-document overlap checks.
- **Rationale**: Outline's group membership is represented by `GroupUser`; `GroupMembership` represents document/collection permissions and is not an audience roster. Relational source/member records make overlap deduplication and dynamic group changes explicit. Round snapshots preserve earlier audience history when a request changes or a new round begins.
- **Alternatives considered**: Save all audience IDs in a JSON field; rejected because group membership, per-user reporting, imports, and duplicates need queryable records. Treat Everyone as a live rule; rejected because the specification freezes it at request creation.

### Covered-document access

- **Decision**: Grant request-scoped read access through the acknowledgement audience relation and the server's document authorization/load path while a request is open. Do not create ordinary `UserMembership` or `GroupMembership` permission rows for each recipient. Closing a request ends the request-derived access grant; pre-existing document permissions are unchanged. Validate all covered documents and lock them when creating a request so overlapping open requests cannot race.
- **Rationale**: Existing document policies use explicit membership and collection permissions. Writing regular permission rows would make it difficult to distinguish and safely revoke a workflow grant, especially when a user had overlapping direct/group access. A request-scoped grant is attributable to the workflow and can be removed when it closes.
- **Alternatives considered**: Create direct document memberships; rejected because they can outlive or overwrite the request and conflate normal ACLs with temporary workflow access. Rely only on frontend visibility; rejected because all access decisions must be enforced on the server.

### Evidence retention and privacy

- **Decision**: Preserve response and request evidence in acknowledgement-specific tables with no cascading user/document deletion. Use nullable foreign keys with `SET NULL` and immutable identity/document snapshots (display name, email as required for evidence, and title/URL) so the report remains meaningful after Outline anonymizes or removes related models. Store the acknowledged document revision identifier and content hash with each response. Treat response rows as append-only; corrections require a separate auditable event rather than editing a response.
- **Rationale**: `User` deletion anonymizes identity fields, and document cleanup may remove documents and revisions. The specification requires seven-year attribution after departure or deletion. Snapshot fields preserve context while nullable references avoid blocking normal deletion workflows.
- **Alternatives considered**: Depend on live User/Document/Revision joins; rejected because related records can be anonymized or deleted. Reuse the generic event log as evidence; rejected due to cleanup and lack of response uniqueness constraints.

### Email confirmation

- **Decision**: Create a cryptographically random per-round-recipient bearer token, store only its hash, and include it in a dedicated acknowledgement email link. The public confirmation page GET is read-only; an explicit rate-limited POST validates the token, verifies the request and round are open, enforces typed-name requirements, and records the response idempotently. Reusing a valid link after confirmation displays the existing response.
- **Rationale**: The feature's stated A-002 treats the link as a bearer attestation assigned to a specific audience member and not proof of who physically opened a forwarded email. Existing Outline public token flows use hashed or HMAC-bound secrets; a dedicated token is scoped to this request and round.
- **Alternatives considered**: Record the response on GET; rejected because email scanners and link previews can prefetch URLs. Require a signed-in session; rejected because the requirement explicitly supports confirmation while signed out.
- **Scope**: The email link confirms the primary policy document only. Other documents in a pack continue to require an individual confirmation in Outline, matching A-003.

### Notifications, reminders, and group reconciliation

- **Decision**: Use existing email and in-app notification infrastructure, event types, preference checks, and queue tasks. In-app notifications honor recipient settings; initial request and reminder emails are sent to eligible outstanding recipients. Schedule notification work after the create/update transaction commits. A daily reminder task checks the three-days-before, due-date, and weekly-after-due schedule, then rechecks feature state, open request/current round, recipient eligibility, and response status at send time. Store reminder send records with a uniqueness key for recipient, round, and scheduled reminder date. Reconcile group membership after `GroupUser` mutations and notify newly eligible members after commit.
- **Rationale**: Outline uses Bull queue tasks and notification preference helpers. Rechecking at execution prevents stale queued jobs from notifying confirmed users or closed requests. The send record makes retries idempotent.
- **Alternatives considered**: Send all email synchronously in API routes; rejected because 10,000-recipient audiences exceed request lifetimes and make partial failure handling difficult. Treat group membership as a one-time snapshot; rejected because the specification requires it to remain dynamic.

### Authorization, reports, and auditing

- **Decision**: Add cancan-style acknowledgement policies and validate authorization in commands/routes before sensitive data access. Request owners and workspace administrators can see individual report rows; ordinary readers receive only aggregate progress and their own status. Group managers can record in-person responses only for people in their eligible audience and when they manage an included group (or a workspace group for an Everyone audience). Record lifecycle audit activity through the existing Event API/event names without placing response evidence or unnecessary personal data in generic event payloads, and keep durable acknowledgement-specific audit rows for the feature's audit trail.
- **Rationale**: Outline centralizes authorization in `server/policies`, presents API data through presenters, and exposes audit log events through its event system. The additional durable audit records preserve feature history separately from generic event cleanup.
- **Alternatives considered**: Filter report rows only in the React client; rejected because individual response privacy must be enforced by the server. Put full response details in generic event payloads; rejected because events are exposed to audit-log clients and cleaned up.

### Evidence export

- **Decision**: Create a durable export operation and process it in a background queue task. Generate the acknowledgement CSV from the selected request/round and render the policy PDF from the document content at export time, then stream both into a ZIP in private file storage. Notify the requester when ready; authorize downloads for the requester, request owner, or workspace administrator according to the server policy.
- **Rationale**: `FileOperation` and `ExportTask` demonstrate the existing asynchronous export and notification pattern. CSV and PDF generation may be slow and should not run in a request. The per-response revision/hash remains separate from the export-time PDF, as specified.
- **Alternatives considered**: Generate the ZIP in the API response; rejected due to latency and memory pressure. Treat the export-time PDF as the acknowledged version; rejected because it may differ from the version each recipient confirmed.

### Plan and workspace setting

- **Decision**: Add a `PlanFeature` entitlement for cloud Business and Enterprise plans, and a boolean workspace preference enabled by default. Explicitly bypass the commercial plan gate on self-hosted deployments. Disabling the preference stops banners and new notification/reminder sends but preserves request and response records and authorized reporting/export access.
- **Rationale**: Plan entitlements and workspace preferences already use shared enums and server-side `teamHasEntitlement` checks. Self-hosted teams may report the Community default plan even though the requirement includes every self-hosted edition, so cloud plan checks alone are insufficient.
- **Alternatives considered**: Gate only in the UI; rejected because API calls must enforce plan and setting access. Delete or hide existing data when disabled; rejected by FR-032.

## Repository Findings

- `server/models/AccessRequest.ts`, `server/routes/api/accessRequests/`, and `server/policies/accessRequest.ts` provide the closest request CRUD, schema validation, transaction, locking, and policy patterns.
- `server/models/GroupUser.ts` represents group membership; `server/models/GroupMembership.ts` grants access to documents or collections.
- `server/queues/tasks/CollectionAddUserNotificationsTask.ts`, notification settings helpers, and existing email templates provide delivery patterns.
- `server/queues/tasks/ExportTask.ts`, `server/models/FileOperation.ts`, and the export success email provide the asynchronous export and completion-notification pattern.
- `server/models/Event.ts`, `shared/utils/EventHelper.ts`, and `server/routes/api/events/` provide audit event integration; `server/queues/tasks/CleanupOldEventsTask.ts` establishes why this event log is not the evidence store.
- `shared/types/plans.ts`, `shared/types/team.ts`, `server/models/Team.ts`, and `server/policies/utils.ts` provide plan-entitlement and workspace-preference patterns.
- `app/menus/DocumentMenu.tsx`, `app/scenes/Document/components/Notices.tsx`, `app/models/Notification.ts`, and `app/stores/NotificationsStore.ts` provide client integration points for document actions, notices, and notifications.

## Clarifications Resolved

No unresolved `NEEDS CLARIFICATION` items remain. The repository constitution is unfilled; it does not provide clarification requirements or enforceable principles. The plan records the feature decisions above where the specification allowed multiple implementation choices.
