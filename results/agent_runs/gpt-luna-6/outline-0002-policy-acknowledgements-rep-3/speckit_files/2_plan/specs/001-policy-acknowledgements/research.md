# Research: Policy Acknowledgements

## Decisions

### Backend domain and API

- **Decision**: Add an acknowledgement API domain under `server/routes/api/acknowledgements/`, using Outline's POST RPC endpoint names, Zod schemas, thin routes, presenters, policies, commands, and colocated tests.
- **Rationale**: This matches existing areas such as `server/routes/api/subscriptions/` and the API registration in `server/routes/api/index.ts`; it preserves established validation, auth, transaction, and response conventions.
- **Alternatives considered**: A new REST service or a parallel deployable service. Both duplicate existing routing and deployment architecture without a feature requirement.

### Persistence and race handling

- **Decision**: Use PostgreSQL Sequelize models and migrations for request, coverage, round, audience recipient, source, and acknowledgement data. Add unique constraints for active document coverage and per-round responses; serialize compound mutations in transactions with row locks.
- **Rationale**: Requests and evidence need relational reporting, referential consistency, and reliable idempotency. PostgreSQL is the repository's system of record.
- **Alternatives considered**: JSONB embedded request state or Redis as the authoritative store. These make reports, retention, uniqueness, and auditability harder and weaken durability.

### Authorization grants

- **Decision**: Resolve audience members to users and grant only missing per-user read permissions to each covered document, inside the request transaction. Reconcile later group additions and removals.
- **Rationale**: Existing document access uses `UserMembership` and `GroupMembership`; user-level grants are scoped to this request and do not grant unrelated group members access. Existing membership helpers serialize concurrent grants.
- **Alternatives considered**: Granting a group's read access or making all request-covered documents generally readable. Both overshare beyond the selected audience.

### Group audience changes

- **Decision**: Store source selections separately from deduplicated resolved recipients. Reconcile open requests after group membership changes, preserve responses for people who leave, and exclude unconfirmed former members from current eligibility.
- **Rationale**: A source/recipient projection supports overlapping explicit, group, and everyone selection while allowing current eligibility and historical evidence to be represented separately.
- **Alternatives considered**: Recalculate a request's entire audience on every report read. This is expensive for 10,000 members and can make past rounds unstable. Snapshotting recipients permanently cannot satisfy live group membership behavior.

### Email confirmation and reminders

- **Decision**: Use a dedicated random capability token per recipient, store only its digest, and require an explicit POST to confirm. Treat GET as a preview only. Recheck open request, current recipient eligibility, and current round at submission; enforce uniqueness in PostgreSQL. Use a scheduled `CronTask` for bounded reminder and automatic closure scans, and recheck response/request state before sending each message.
- **Rationale**: Existing sign-in links authenticate users and are short-lived; acknowledgement links must not create sessions, must support the current round, and must tolerate email scanners opening URLs. A database uniqueness key and worker recheck prevent duplicate evidence and stale reminders.
- **Alternatives considered**: Reusing login tokens, recording on GET, or scheduling one independent delayed job per recipient. Login tokens have different semantics; GET is unsafe under link prefetch; large delayed queues complicate edits, round changes, closure, and recipient eligibility.

### Notifications, audit, and realtime

- **Decision**: Persist lifecycle audit entries through `Event.createFromContext`, extend `EventHelper.AUDIT_EVENTS`, create preference-aware in-app notifications, and emit entity updates through the existing websocket event processor.
- **Rationale**: These are Outline's existing audit, notification, and live update systems. Persisted events are necessary for audit history; `Event.schedule` alone is explicitly non-persistent.
- **Alternatives considered**: A feature-specific audit log or polling-only progress UI. Those split audit history and add unnecessary client latency/load.

### Feature eligibility and workspace setting

- **Decision**: Store workspace enablement with team preferences and enforce Business/Enterprise eligibility in hosted mode; allow every self-hosted edition as required by the spec.
- **Rationale**: `TeamPreference` is the established workspace setting mechanism and plan entitlements are centralized in `PlanHelper`/`Team`. The self-hosted exception must be explicit rather than accidentally hidden behind hosted entitlement checks.
- **Alternatives considered**: A cloud-only plan flag with no self-hosted bypass, or a deployment-wide environment variable. The former violates FR-031; the latter cannot be managed per workspace.

### Evidence export

- **Decision**: Create a `FileOperation` and process it asynchronously through a Bull task. Generate a CSV from the current audience/current-round statuses and a PDF of each covered policy as rendered at export time, then upload the ZIP to private storage and notify the owner. Use `pdfmake` 0.3 in a small Node worker adapter that converts Outline document content to a PDF document definition.
- **Rationale**: `FileOperation`, `ExportTask`, and file-operation redirect already provide private storage, state, failure handling, and downloads. No usable server PDF renderer is present; the existing PDF export route rejects Community edition and does not provide the required export behavior, so acknowledgements need a self-hostable renderer path. The official [pdfmake server-side documentation](https://pdfmake.github.io/docs/0.3/getting-started/server-side/) describes Node generation, and its [supported Node.js versions](https://pdfmake.github.io/docs/0.3/getting-started/server-side/supported-nodejs-versions/) include Node 22, 24, and 26, matching the repository runtime lines.
- **Alternatives considered**: A cloud rendering service or browser binary managed outside the application impose external service/runtime requirements on self-hosted customers. PDFKit is Node-stream capable but would require lower-level manual layout code. Markdown or HTML in the ZIP does not meet the PDF requirement. Keep `pdfmake` behind the renderer adapter and do not gate feature access by edition.
- **Download lifetime assumption**: Keep closed reports and the ability to generate another export available for the request lifetime. A generated file follows the existing FileOperation expiry policy and may be regenerated after expiry.

### Audit evidence retention

- **Decision**: Keep acknowledgement revision IDs and confirmation timestamps as immutable scalar values that do not cascade with `Revision` deletion; keep user display/email snapshots so departed or deleted users remain attributable. Preserve rows for seven years except explicit withdrawal.
- **Rationale**: Existing documents and revisions can be archived or permanently deleted, while the specification requires response evidence to remain. Report status can resolve live users where available and fall back to snapshots.
- **Alternatives considered**: Cascading foreign keys to revisions or users. This would erase or invalidate required historical evidence when the source model is deleted.

## Repository Patterns Consulted

- Architecture: `docs/ARCHITECTURE.md`.
- RPC API: `server/routes/api/subscriptions/`, `server/routes/api/index.ts`.
- Models and document permissions: `server/models/Document.ts`, `server/models/Revision.ts`, `server/models/UserMembership.ts`, `server/models/GroupMembership.ts`, `server/policies/document.ts`.
- Jobs and transaction scheduling: `server/queues/tasks/base/BaseTask.ts`, `server/queues/tasks/base/CronTask.ts`, `server/services/cron.ts`, `server/storage/transaction.ts`.
- Export delivery: `server/models/FileOperation.ts`, `server/queues/tasks/ExportTask.ts`, `server/routes/api/fileOperations/`, and official [pdfmake Node support documentation](https://pdfmake.github.io/docs/0.3/getting-started/server-side/supported-nodejs-versions/).
- Notifications, audit, websocket events: `server/models/Notification.ts`, `server/models/Event.ts`, `shared/types/notifications.ts`, `shared/utils/EventHelper.ts`, `server/queues/processors/WebsocketsProcessor.ts`.
- Client: `app/models/`, `app/stores/`, `app/routes/authenticated.tsx`, `app/routes/settings.tsx`, `app/scenes/Document/components/Notices.tsx`.
