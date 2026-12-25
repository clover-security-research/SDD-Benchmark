# Phase 0 research and decisions

## How can a nonmember reach the correct reviewer?

**Decision** Use a signed-in instance route in pkg/api backed by a narrow target resolver. Carry an explicit owning org locator from links, validate it against canonical records and reject ambiguous bare UIDs. Recompute the home and ancestor chain on the server. Project each snapshot field through current caller permissions.

**Rationale** A normal active-org resource read can return a masked 404. Membership cannot be a prerequisite for this flow. The link permits a minimal preview only.

**Alternatives considered** Switching active organizations before review would require premature membership. Global UID guessing could route to a different tenant.

## How should policies change during review?

**Decision** Pin the submission rules and routing revision. Recheck current identities and eligibility for each action, discount departed voters and cancel if material policy or home changes require resubmission. Add independent org admins to fallback notifications when configured reviewers cannot meet quorum. Require explicit org authorization for folder elevation and separately for its schedule, bound to that policy revision and source.

**Rationale** Local edits must never expand delegated org authority. History needs to explain the original route.

**Alternatives considered** Freezing team membership retains departed approvers. Silently applying a lower quorum changes the agreement.

## How will ordinary permissions survive competing writes?

**Decision** Serialize assignment changes with grant contributions and an independently versioned baseline. Integrate ordinary writers including same-value writes. Use pkg/services/accesscontrol/resourcepermissions and pkg/services/org. Supply a feature-specific managed data source adapter using scoped RBAC actions with real readback for OSS.

**Rationale** pkg/services/accesscontrol/ossaccesscontrol/datasource.go returns nil from SetUserPermission without applying it. Its bulk method covers built-in Query only. The receivers.go cache example also shows why user-only eviction misses inherited access.

**Alternatives considered** A timer restoring an old value loses permanent changes. Per-request authorization exceptions miss other Grafana consumers.

## How should work survive restarts?

**Decision** Use sqlstore transactions, unique keys, revision checks and durable jobs. Run due work on startup and by deadline with periodic reconciliation. Use a logical clock in unit tests and exercise competing workers on the SQL matrix.

**Rationale** All replicas must agree on final decisions, deadlines and retry ownership.

**Alternatives considered** In-memory timers lose work on restart. A separate queue introduces a second write boundary.

## Which integrations can be reused?

**Decision** Use notifications.EmailSender, persistent inbox notices and a narrow org contact-point adapter around pkg/services/ngalert/notifier/receiver_svc.go. Use pkg/services/secrets and pkg/infra/httpclient with the same restricted transport for tests and runtime. Add an injected Enterprise event sink with OSS no-op alongside durable history.

**Rationale** Email links can lead to authenticated review. Slack webhook destinations may lack directory access or message editing, so use signed interactions and authenticated fallback. HTTP auditing in pkg/apiserver/auditing misses worker actions.

**Alternatives considered** Alert routing can group individual decisions. Raw provider responses and shared schedule caches risk exposing credentials or another policy's results.

## How will the browser track activation?

**Decision** Use React, RTK Query polling while waiting, and tag invalidation after mutations. Stop on terminal state or unmount. Render a shared Grafana UI card.

**Rationale** public/app/routes/routes.tsx and existing feature pages can share one server projection. Polling recovers across reloads.

**Alternatives considered** A dedicated stream adds reconnection and authorization work for a short-lived page.
