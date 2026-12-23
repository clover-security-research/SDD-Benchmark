# Research: Policy Acknowledgements

## Decisions

### Persistence and evidence history

- **Decision**: Add Sequelize models and forward-only migrations for acknowledgement requests, covered documents, rounds, audience members and source history, responses, and evidence exports. Use PostgreSQL uniqueness constraints for one open request per root document and one response per person/document/round. Keep response rows append-only and retain them for seven years with identity and document snapshots; do not cascade-delete response evidence with users or documents.
- **Rationale**: The repository uses Sequelize models and migrations, and the specification requires durable history through user/document deletion, multi-document packs, and repeat rounds. Database constraints protect the invariants under concurrent API requests.
- **Alternatives considered**: Storing a serialized report on the request was rejected because it complicates dynamic group membership, per-document response uniqueness, filtering, and concurrent writes. Reusing a document revision as response history was rejected because an acknowledgement is a separate, immutable event.

### Audience resolution and group changes

- **Decision**: Keep selected audience sources (direct users, groups, Everyone) and materialize a unique audience-member row per request/user with source-membership intervals. Resolve Everyone to active workspace users at request creation; reconcile included groups on membership join/leave events while the request is open. Recompute active eligibility from all sources so leaving one selected group does not remove someone still included directly or by another source.
- **Rationale**: This implements the specification's Everyone snapshot, dynamic groups, deduplication, and historical status with auditable provenance. Existing group membership is represented by `GroupUser`, where `GroupPermission.Admin` identifies group managers.
- **Alternatives considered**: Expanding groups only once at request start was rejected because joiners must be added and leavers must stop being outstanding. Re-querying all groups for every banner/report was rejected because it is expensive and loses source history.

### Document access

- **Decision**: Add a narrowly scoped acknowledgement read grant to server-side document authorization. Grant access to every covered document only while a person is an active audience member of an open request; revoke the grant when eligibility ends or the request closes. Preserve pre-existing document permissions independently.
- **Rationale**: The audience must be able to read all covered documents, including recipients who otherwise lack access, while removals and closure must not leave stale access behind. Outline already centralizes access decisions in `server/policies/` and document abilities.
- **Alternatives considered**: Creating ordinary `UserMembership` rows was rejected as the sole mechanism because it conflates temporary request access with a user's existing document permissions and can accidentally persist after the acknowledgement need ends.

### Response idempotency and public email confirmation

- **Decision**: Store a hash of a high-entropy per-audience email credential, never the bearer value. Scope it to the audience member/request; permit confirmation only while the request is open and the member is outstanding in the current round. The public confirmation endpoint inserts the response transactionally and returns the existing response on retries. Keep browser/IP metadata on the immutable response with an explicit unavailable/null state where not provided.
- **Rationale**: Email links are bearer credentials and may be forwarded; the specification says a forwarded link records the named audience member. A stored hash limits the impact of a database disclosure. A unique index and transaction make repeated and concurrent confirmation safe.
- **Alternatives considered**: Requiring sign-in conflicts with the frontline email scenario. Storing the raw link token or creating a new response on every click conflicts with security and idempotency requirements.

### Request and response authorization

- **Decision**: Implement authorization in `server/policies/` and enforce it in every route/command. Readers receive self-status and aggregate totals only. Request owners and workspace admins may manage requests and read individual reports. Group admins may record in-person responses only for eligible members of groups they administer. The public token route may access only the token's designated request/member and confirmation result.
- **Rationale**: This follows Outline's CanCan-style policy model and ensures UI visibility is not relied on for security.
- **Alternatives considered**: Filtering sensitive fields only in React was rejected because API and MCP callers would still be able to access them.

### Limits and transactional imports

- **Decision**: Resolve the complete audience before committing a create/expand operation, enforce the 10,000-member limit within the transactional command, and roll back if exceeded. Parse and validate at most 2,000 sign-in rows before writes; apply valid outstanding matches once and return row-level skipped reasons. Reject an oversized sheet before recording any response.
- **Rationale**: This satisfies the no-partial-create/expand and no-partial-oversized-import requirements. Existing server routes validate request shapes with Zod and put multi-model operations in commands and transactions.
- **Alternatives considered**: Chunking writes without a reservation/rollback protocol was rejected because a limit failure could leave a partially created request or import.

### Notifications, reminders, and exports

- **Decision**: Use existing `Notification`, email template, and `server/queues/tasks/` patterns. Schedule request/reminder fan-out and export jobs after commit. Add a reminder task with idempotent per-recipient/day delivery tracking and request-state rechecks. Represent evidence export as an asynchronous operation stored in private FileStorage, producing a CSV and policy PDF in a ZIP and notifying the requester when ready.
- **Rationale**: Existing Outline exports use queued tasks, `FileOperation`, private storage, and completion notifications. Queueing is appropriate for 10,000 recipients and PDF/ZIP generation.
- **Alternatives considered**: Sending 10,000 emails inline was rejected due to request latency and transaction risk. Synchronous ZIP generation was rejected because the feature must notify the owner when the file is ready.

### Feature availability and workspace setting

- **Decision**: Introduce a workspace acknowledgement preference defaulting to enabled, plus a `PlanFeature` entitlement for Business/Enterprise. Self-hosted deployments receive the feature regardless of plan. A provider-controlled staged-availability gate applies before enabling the cloud entitlement; disabling the workspace preference pauses banners/reminders without deleting records. Owners/admins retain authorized access to existing reports and exports.
- **Rationale**: Outline already models workspace preferences, plan features, entitlements, and cloud/self-hosted distinction. This separates provider rollout from workspace administration and matches the specification's default-on and pause behavior.
- **Alternatives considered**: A plan-only gate was rejected because it cannot express staged cloud availability or self-hosted access. A single mutable preference was rejected because it cannot enforce plan eligibility or provider rollout.

### Client integration and live progress

- **Decision**: Add typed client models/stores and document-scene components using MobX observer patterns. Use existing route registration for authenticated views and add a public token landing route. Publish response/audience changes through the existing server event/WebSocket path so open banners and reports update without independent polling.
- **Rationale**: The repository has centralized stores in `app/stores/RootStore.ts`, authenticated/public route separation, document header/banner patterns, and WebSocket model event handling.
- **Alternatives considered**: Fetching progress on a timer from every open document was rejected due to unnecessary load and delayed updates. Sharing the token page with authenticated document routes was rejected because it would couple a public bearer flow to login state.

## Repository Findings

- Backend models are Sequelize classes under `server/models/`, exported from `server/models/index.ts`; migrations are in `server/migrations/`.
- Business operations belong in `server/commands/`; named API actions use Koa route modules with schema validation, usually under `server/routes/api/<resource>/`.
- Authorization is centralized in `server/policies/`; `server/policies/document.ts` and `server/policies/group.ts` provide relevant document and group patterns.
- Background work uses `server/queues/tasks/` and `server/queues/processors/`. `ExportTask`/`FileOperation` provide the closest pattern for asynchronous ZIP export.
- React route registration is under `app/routes/`; client models/stores are under `app/models/` and `app/stores/`; document UI lives under `app/scenes/Document/`.
- The current constitution file contains template placeholders only. No clarification questions were asked; the decisions above resolve the implementation choices from the provided feature requirements and local patterns.
