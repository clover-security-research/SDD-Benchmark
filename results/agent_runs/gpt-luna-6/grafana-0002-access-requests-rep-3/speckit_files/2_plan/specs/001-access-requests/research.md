# Research: Access Requests

## Repository and Stack

### Decision: Implement as a Grafana core Go service and React feature

**Rationale**: The repository is a Go 1.27.4 and TypeScript/React monorepo. Existing services are registered through Grafana's service/server wiring, core APIs live under `pkg/api`, and frontend features live under `public/app/features`. This feature needs durable server-side authorization and grant processing, so it belongs in core services rather than a browser-only workflow or plugin.

**Alternatives considered**: A standalone app/plugin would add a separate deployment and would not reliably own core folder/data source permissions, organization membership, and grant expiry. Adding all behavior directly to existing resource APIs would spread workflow concerns across unrelated domains.

### Decision: Use Grafana's SQL migration framework for workflow records

**Rationale**: Existing relational storage and migration support is in `pkg/services/sqlstore/migrations/`, with dialect-compatible migrations for SQLite, MySQL, and PostgreSQL. Requests and policies need transactional state transitions, queryable inboxes, indexed due grants, durable history, and idempotent delivery state. They must not be written directly into resource permission tables.

**Alternatives considered**: JSON files or in-memory state do not support HA, audit history, or transactional decisions. Embedding workflow fields in permission records conflates policy and resource authorization and makes expiry unsafe.

## Authorization and Grant Lifecycle

### Decision: Reuse Grafana's access-control and domain services; keep grant ownership in the Access Requests store

**Rationale**: `pkg/services/accesscontrol/` exposes evaluation and permission services; resource integrations exist in `pkg/services/folder/access_control.go`, `pkg/services/dashboards/accesscontrol.go`, and `pkg/services/datasources/accesscontrol.go`. Org membership mutations are exposed through `pkg/services/org/org.go`. These services preserve Grafana's ordinary authorization behavior. Access Requests must separately persist which assignment it created so expiry removes only that grant's effect.

**Alternatives considered**: Direct SQL edits to legacy ACL tables would bypass current permission backends and fail to preserve the source of independently granted access. Broadly restoring a full permission snapshot could erase changes made while a grant was active.

### Decision: Add an explicit team membership mutation service interface

**Rationale**: The public team service in `pkg/services/team/team.go` does not currently expose the add/remove membership commands needed by a grant lifecycle. Existing operations are routed through `pkg/services/team/teamapi/team_members.go` and implementation hooks. A supported service interface lets temporary membership be applied/reverted by domain code without calling HTTP handlers or private storage hooks.

**Alternatives considered**: Reusing the team API handler from another service would couple business logic to HTTP context and authorization middleware. Calling implementation hooks or private SQL would create an unsupported contract.

### Decision: Keep request decisions and request state in a single transactional service, with an append-only event/decision history

**Rationale**: A two-approval policy needs to preserve the first approval while the request remains pending, and a denial must atomically win over pending approvals. A transaction and unique/idempotency constraints prevent concurrent decisions from over-counting. The event history supports the spec's audit and visibility requirement.

**Alternatives considered**: Updating a single status column loses individual approver decisions and channels. Performing access changes before committing approval can grant access after a failed or duplicate decision.

### Decision: Run expiry and reminders as a locked, idempotent background service

**Rationale**: `pkg/services/folderreconcile/reconciler.go` demonstrates a lifecycle-bound worker, periodic scans, bounded timeouts, and `serverlock.ServerLockService` coordination across replicas. The two-minute expiry goal requires a shorter cadence and bounded batches. Conditional grant state transitions and idempotent grant adapters handle retries after partial failures.

**Alternatives considered**: Per-grant timers do not survive restarts and multiply runtime state. An unlocked every-node poller can race across Grafana replicas. A coarse ten-minute cleanup loop cannot meet the feature target.

## Notifications and External Integrations

### Decision: Use `pkg/services/notifications` for email, with feature-owned durable delivery state and request inbox data

**Rationale**: `pkg/services/notifications/notifications.go` exposes email and webhook senders, but it is not a durable request inbox. The access request store must retain delivery attempts, notification references, and history; the feature API provides durable requester/approver inboxes. Delivery records allow retry without duplicate logical notifications.

**Alternatives considered**: Treating transient UI notices as the audit source would not meet request history requirements. Creating a parallel SMTP implementation would bypass Grafana configuration and templates.

### Decision: Implement Slack decisions as a dedicated signed callback integration

**Rationale**: Grafana's built-in Slack support is outgoing alert/contact-point delivery; repository research found no core inbound Slack action callback or Grafana-user identity mapping suitable for approvals. A dedicated callback must verify Slack signatures and timestamps, associate the action to the exact request notification, map the Slack actor to an authorized Grafana user, and enforce replay-safe state transitions.

**Alternatives considered**: Treating possession of a Slack message URL or action payload as authorization is unsafe. Reusing an outgoing alert webhook alone cannot process interactive decisions. Grafana review remains the normal path when no action-capable Slack integration is configured.

### Decision: Define an `OnCallProvider` server interface and fail closed to human approval

**Rationale**: Existing on-call UI integration is plugin-proxied (`public/app/features/alerting/unified/api/onCallApi.ts` and its plugin bridge types); PagerDuty and Opsgenie notifier integrations are not reusable roster eligibility APIs. Provider adapters can isolate IRM, PagerDuty, Opsgenie, and custom rota lookup details. Only a positive identity match permits automatic approval; timeout, unavailable provider, no match, or ambiguous identity remains pending for human review.

**Alternatives considered**: Browser-side eligibility checks can be forged and cannot make a trustworthy server-side decision. Treating provider failure as approval violates four-eyes and fail-safe expectations. A single provider-specific implementation would exclude required sources and spread provider details through the domain service.

### Decision: Store external credentials with Grafana's secure secret mechanisms and constrain custom HTTPS lookups

**Rationale**: Provider tokens and Slack signing material must not appear in API responses or resource summaries. Custom rota URLs are administrator-controlled outbound requests, so validation, timeout limits, redirect handling, and private/link-local address protections are required to mitigate SSRF.

**Alternatives considered**: Storing secrets in plain policy JSON or returning them for UI editing risks credential disclosure. Allowing arbitrary callback destinations or unbounded lookups exposes server-side network access and worker capacity.

## API and Frontend

### Decision: Expose a feature-specific HTTP API and RTK Query client

**Rationale**: `pkg/api` uses explicit route registration and authorization evaluators; resource permissions already expose feature-shaped APIs in `pkg/services/accesscontrol/resourcepermissions/api.go`. Frontend feature APIs use typed endpoint modules and colocated tests; `onCallApi.ts` demonstrates plugin/API client conventions. The proposed contract is in [contracts/access-requests.openapi.yaml](contracts/access-requests.openapi.yaml).

**Alternatives considered**: Reusing resource permission endpoints cannot express request policy, approval decisions, history, or grant lifecycle. One generic untyped route would make authorization and client payload validation less clear.

### Decision: Serve a sanitized resource summary through a separate authenticated request-context API

**Rationale**: Users must be able to start a request despite lacking target read permission. A narrow endpoint can resolve resource identity and administrators without granting ordinary read access or exposing secrets. Existing target permissions remain enforced on all normal resource endpoints.

**Alternatives considered**: Removing authorization from the existing dashboard/data source endpoint leaks protected resource contents. Asking the client to supply descriptive data cannot be trusted for policy resolution and approver routing.

## Constitution and Open Questions

The checked-in `.specify/memory/constitution.md` contains only example placeholders, with no ratified principles or governance rules. Repository `AGENTS.md` is therefore used as the binding project guidance. No clarification remains: the provider adapters, team membership service interface, instance duration configuration, and cross-org setting persistence are implementation decisions recorded in `plan.md` and `data-model.md`.
