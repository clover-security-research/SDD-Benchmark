# Research: Access Requests

## Repository findings

### Authorization and grant application

- `pkg/services/accesscontrol/resourcepermissions/Service.SetPermissions` is the existing service boundary for direct resource permissions. `pkg/api/dashboard_permission.go` demonstrates how permission APIs call it. Its direct ACL assignments do not carry temporary-grant ownership, so deleting an ACL on expiry would risk deleting access assigned by another source.
- Team changes belong behind `team.Service` (`pkg/services/team/team.go`, implementations in `pkg/services/team/teamimpl/`); team implementation can route to either legacy SQL or Kubernetes-backed storage. Organization membership and roles belong behind `org.Service` and existing organization APIs. Writing membership tables directly would bypass supported backends and validation.
- Decision: introduce grant adapters that operate through these domain services and store the source of each grant contribution. Resource authorization must aggregate grant-owned access without replacing direct ACLs. Expiry/revocation removes only the request-owned contribution and re-evaluates other independent sources. This is needed for FR-015–FR-017 and SC-003.
- Alternatives considered: write existing permission or membership tables directly, or remove the effective permission when the grant expires. Rejected because these approaches bypass storage adapters and cannot preserve overlapping independent access.

### Durable storage and concurrency

- Grafana has an app platform API and resource storage in `pkg/registry/apis/` and `pkg/storage/unified/`. Resource updates carry resource versions and support conditional updates. `pkg/services/sqlstore/migrations/migrations.go` explicitly says new legacy SQL migrations are a last resort because those schemas are a dead end as resources move to the app platform; each new migration also updates a committed ID golden file.
- Decision: represent requests, policies, grants, and delivery work as namespaced app platform resources, scoped to the owning organization. Use resource-version conditional state transitions and idempotent grant operations to serialize decisions and retries. Do not add a legacy SQL migration or modify the unified storage protobuf contract. Keep changes additive and preserve client/server compatibility for separately deployed unified storage.
- Alternatives considered: add SQL tables for requests and policy. Rejected for this plan because the migration guidance favors app platform resources; SQL transactions across access-control and membership services would not make the cross-service grant atomic in any case.
- Background scheduling precedent: `pkg/services/folderreconcile/reconciler.go` implements `registry.BackgroundService`, uses `serverlock.LockAndExecute`, applies a bounded timeout, and logs failed passes. Reuse this coordination pattern for reminders and expiry; persist progress so retried passes are safe.

### Notifications, Slack, and on-call

- `pkg/services/notifications/notifications.go` exposes Grafana's email service. Grafana alerting contact points support outbound Slack messages, but repository search found no Access Requests interactive Slack action callback.
- Decision: use the core email service. Deliver approval notifications to the configured organization contact point and implement signed Slack action callbacks only as an additive flow. Callback actions are authenticated, checked against current request eligibility, and routed through the same decision operation as the Grafana UI. Store notification delivery state and make callbacks idempotent.
- Alternatives considered: add SMTP code in the new service or make Slack decisions mutate request storage directly. Rejected because Grafana already owns email transport, and an alternate decision path could bypass authorization and state-transition rules.
- Repository search found no core service that resolves current on-call users for an approval home. Existing on-call references are app/contact-point integration surfaces, not a suitable resolver contract.
- Decision: define an injected `OnCallResolver` interface and adapter for the supported on-call source. Resolve with a strict timeout and validate the returned user/email against Grafana identity. Any unavailable, timed-out, or unusable result falls back to human review. Do not fetch arbitrary configured URLs. Bind the concrete provider in the implementation phase to an existing supported integration; the adapter remains unavailable when that provider is not configured.
- Alternatives considered: approve from stale cached lookup results or interpret arbitrary webhooks as on-call proof. Rejected because they could grant access without confirming current on-call status.

### API and frontend integration

- HTTP handlers are registered centrally in `pkg/api/api.go`. Existing resource handlers distinguish missing resources from forbidden requests (for example `pkg/api/dashboard.go` and `pkg/api/datasources.go`). A request-context resolver must return only safe metadata for valid targets without granting the requester the protected read permission.
- Decision: expose request/policy operations through an additive Grafana HTTP API and centralize authorization and policy checks in the service. Keep integrated workflow requests on the same service and require their intended approval home to be validated.
- The frontend has established React and RTK Query patterns. Relevant areas include `public/app/features/dashboard/`, `public/app/features/datasources/`, `public/app/features/teams/`, and the notification pages under `public/app/features/notifications/`.
- Decision: add a dedicated `public/app/features/accessRequests/` feature for request creation, status/timeline, review, and policy management. Add small request entry points to the relevant resource error states and team UI; do not duplicate workflow state in those areas.

## Decisions and assumptions

1. The policy revision and configured approver subjects are snapshotted on submission. A policy edit affects later submissions, not an already-pending request. User and team eligibility is rechecked when a decision arrives; requester exclusion and organization administrator override are always enforced server-side.
2. On-call lookup runs during submission so successful lookup and grant are not delayed by the periodic worker. The worker handles reminders, expiry, and retry of persisted grant operations.
3. A grant application is a durable state machine. Persist the approved decision first, then apply the grant through an idempotent adapter. Temporary grants do not overwrite independent permissions or memberships; explicit source attribution is part of the adapter contract.
4. Access Request configuration is controlled both by an instance-wide operator setting and organization-level settings. Cross-organization request creation is checked against the instance setting and routed into the owning organization's namespace.
5. Request list APIs are paginated and organization-scoped. No throughput or fleet-size target is given; use indexed resource selectors and bounded worker pages, then validate limits with representative deployment data.

## Clarifications

No unresolved clarification remains. The constitution file has not been ratified and still contains template placeholders; the plan follows the repository's AGENTS.md guidance instead of inventing additional constitution gates.
