# Research: Alert Response Actions

The feature spec and repository conventions resolve the planning questions below. No clarification remains open.

## Decisions

### Domain placement and persistence

- **Decision**: Implement the action domain inside `pkg/services/ngalert/actions`, wire it through ngalert initialization, and store its shared state in Grafana's SQL store with migrations under `pkg/services/sqlstore/migrations/ualert`.
- **Rationale**: The supported rules, alert instances, provisioning, and API already belong to unified alerting. A shared SQL store supports HA coordination, durable run history, uniqueness constraints, and cross-node worker leases.
- **Alternatives considered**: A separate microservice would introduce a new deployment and compatibility boundary; an in-memory queue or per-node store cannot guarantee the required HA deduplication or durable outcomes.

### Automatic trigger and duplicate prevention

- **Decision**: Derive a firing episode from organization, rule UID, alert fingerprint, and the alert episode's `StartsAt`; derive a resolution trigger from that same episode. Insert each automatic trigger/run through a shared-store transaction with a unique key including attachment UID and trigger kind. Persist pending/queued work before a worker executes it, claim work with expiring leases, and use bounded retry state.
- **Rationale**: Grafana-managed alert state already exposes stable rule and instance identity and episode timestamps. A database uniqueness constraint arbitrates concurrent evaluations across nodes. Durable queued state allows recovery after worker restarts.
- **Alternatives considered**: A process-local lock or evaluation counter does not coordinate HA nodes; a scheduled poll without a transition identity can repeat work or miss the episode boundary. The implementation must integrate the unique insert with the authoritative firing/resolution transition path, or use a durable reconciliation path if that path cannot share a transaction.

### Action execution

- **Decision**: Use a bounded worker pool for execution, persist each run before dispatch, and keep evaluation and API request paths independent of outbound HTTP latency. Use Go's standard HTTP client with configured timeout, accepted statuses, a 4 KiB response-body capture limit, and at most two backoff retries for automatic network failures or 5xx responses. Send a stable run identifier as an idempotency header on retries.
- **Rationale**: This satisfies required timeout, retry, history, and availability behavior without adding dependencies. External receivers can deduplicate retries when they honor the idempotency header; action authors should still make retryable endpoints idempotent.
- **Alternatives considered**: Synchronous execution would delay alert evaluation and responder requests; unbounded response buffering or goroutines creates memory and load risks; retries for every status can repeat permanent failures.

### Outbound request safety

- **Decision**: Allow configured `http` and `https` URLs, but reject URL user-info, loopback/private/link-local/multicast/unspecified and metadata-service destinations. Resolve and validate destination IPs at dial time; validate every redirect target and cap redirects. Do not forward protected credentials across an origin change. Surface policy rejection in run/test outcomes.
- **Rationale**: The feature requires configurable HTTP integrations while Grafana is often deployed inside privileged networks. Destination validation bounds server-side request forgery risk without removing ordinary public integrations.
- **Alternatives considered**: Unrestricted URL access exposes server-local and cloud metadata services; HTTPS-only is unnecessarily restrictive for explicitly configured internal HTTP integrations; disabling redirects would break some ordinary APIs.

### Protected credentials

- **Decision**: Store protected header values through Grafana Secrets Manager (GSM), using an org/action/header-scoped secret reference. API projections return a presence marker only; updates replace a value without reading it back. Redact protected values and standard sensitive headers from logs, request/response history, exports, errors, and command output. Keep generated reproduction commands placeholder-based.
- **Rationale**: `pkg/services/secrets/secrets.go` explicitly directs multi-tenant APIs to GSM rather than the legacy secrets service. Centralized secret handling supports encrypted storage and key management.
- **Alternatives considered**: Plaintext columns violate FR-005; encryption in a feature-specific scheme duplicates rotation and key-management behavior; returning masked-but-recoverable values still reveals credential material.

### Grafana operations and execution identity

- **Decision**: Model supported Grafana operations as a closed, typed operation set and execute them through existing alerting/resource services under an organization-scoped system principal. Author and requester identity are audit fields, not execution credentials. Reject operations not represented by the supported schema.
- **Rationale**: This avoids arbitrary command/script execution and keeps execution independent of an author's employment or account state while preserving organization boundaries.
- **Alternatives considered**: Using the action author's session breaks when that user leaves and risks privilege drift; accepting arbitrary API paths or scripts expands the feature into an unsafe general-purpose executor.

### Approval, run state, and rate limits

- **Decision**: Store approval decisions separately with a unique `(run UID, approver UID)` key. A pending run expires at a persisted deadline two hours after request; all approval and execution transitions check the deadline atomically. Only eligible, distinct non-requesters count; any eligible rejection ends the run. Enforce organization rate limits in shared storage so all HA nodes share the configured default of 60 admissions/minute.
- **Rationale**: Shared transactional checks make quorum, expiry, and limits consistent under concurrent requests and multi-node operation.
- **Alternatives considered**: In-memory approval counts or per-node limiters allow duplicate approvals and over-admission; client-side approval validation cannot be trusted.

### Response links

- **Decision**: Render operation-specific links carrying an opaque signed capability whose claims bind org, rule, alert fingerprint/episode, operation, scope, duration, matchers, and comment. Keep a server-side nonce/hash record for single-use consumption and invalidation. Link GET renders a confirmation page only; a same-origin POST with explicit confirmation atomically consumes the nonce and performs acknowledge/silence. Validate current rule/alert and organization settings at confirmation. Acknowledge/silence do not require login; run/approval links lead to normal authenticated Grafana flows.
- **Rationale**: Messaging clients commonly fetch URLs for previews. Separating read-only GET from a confirmed POST prevents preview side effects. Immutable claims and single-use state prevent URL edits, replay, and parameter broadening. Persistent link validity follows the feature assumption that links remain usable while their referenced rule exists unless disabled.
- **Alternatives considered**: Mutating on GET is unsafe; unsigned query parameters can be edited; stateless long-lived links cannot be revoked individually or made single-use.

### Frontend, APIs, provisioning, and feature control

- **Decision**: Define HTTP API shapes in OpenAPI, follow Grafana's ngalert route and access-control patterns, generate the API client, and have the unified-alerting UI use that generated client (with `enhanceEndpoints` only for documented generator gaps). Extend supported rule provisioning with typed action references and inputs and add file-based action definitions. Gate UI, API, notification rendering/confirmation, and worker admission with one response-actions feature flag, default off for public preview and on at general availability.
- **Rationale**: The alerting squad guidance prefers generated clients and existing rule APIs. One gate prevents a disabled preview from leaving callable surfaces enabled. Typed provisioning keeps file-managed rules consistent with API-managed rules.
- **Alternatives considered**: Hand-maintained duplicate clients drift from the backend contract; accepting action definitions only in UI makes provisioned environments inconsistent; independently gated surfaces can bypass rollout controls.

### Retention and history

- **Decision**: Persist immutable action revision snapshots and redacted request/response details with each run. Default to 30 days of history and run cleanup through a background maintenance task; make retention organization-configurable. Store no more than the first 4 KiB of response body.
- **Rationale**: Historical runs remain interpretable after an action is edited and comply with the retention and bounded payload requirements.
- **Alternatives considered**: Referencing only the current action loses historical context; unbounded history/body storage creates uncontrolled growth; deleting records on action edits breaks auditability.

## Repository patterns reviewed

- `pkg/services/ngalert/api` registers alerting endpoints and contains rule, alertmanager, testing, and provisioning APIs.
- `pkg/services/ngalert/models` carries alert-instance identity and episode state; `pkg/services/ngalert/state` observes evaluation state transitions.
- `pkg/services/sqlstore/migrations/ualert` owns unified alerting schema migrations.
- `pkg/services/featuremgmt/toggles_gen.csv` is the source for generated feature-toggle declarations.
- `pkg/services/secrets/secrets.go` marks the legacy service deprecated for multi-tenant features and points to GSM.
- `public/app/features/alerting/unified/AGENTS.md` calls for generated API clients, RTK Query, `react-hook-form`, and the alerting test/mocking conventions.

