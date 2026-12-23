# Research: Access Requests

## Backend service boundary

**Decision**: Implement the feature as a domain service in `pkg/services/accessrequests`, with storage, policy evaluation, request decisions, grants, notifications, and a small API adapter separated by responsibility. Wire it into the existing core service graph and route registration.

**Rationale**: Grafana keeps business logic in `pkg/services/<domain>` and HTTP route adapters near their service or under `pkg/api`. For example, `pkg/services/ssosettings/api/api.go` registers routes and delegates to a service, while core routes are registered through `pkg/api/api.go`. This feature needs one policy and decision service shared by browser requests, administrator decisions, Slack callbacks, and background grant processing.

**Alternatives considered**: Put the entire feature in `pkg/api` handlers; rejected because authorization, cross-organization policy resolution, concurrency, and grant cleanup would be coupled to HTTP. Add a standalone Grafana app; rejected for this plan because the feature must integrate deeply with core identity, access control, teams, organizations, notification, and resource services.

## Durable storage and decision concurrency

**Decision**: Use Grafana SQLStore with an append-only migration containing feature-owned tables. Use database transactions and row locking or conditional state updates for decisions, approval-count evaluation, grant application, and grant lifecycle state. Record each applied grant's attributable mutation so reversion can remove only that grant's effects.

**Rationale**: Request/decision/grant history must survive restarts, and two approvers can decide concurrently. Grafana's SQLStore migration registry is in `pkg/services/sqlstore/migrations/migrations.go`; its guide warns that migrations are permanent and should be used sparingly. No existing resource API provides an aggregate that stores this feature's lifecycle and atomically serializes decisions. Applying membership, role, folder, and datasource changes must go through their Grafana services, never direct permission-table writes. For scalar role restoration, compare the current value with the value applied by the grant before restoring the prior value; if another actor has changed it, preserve the independent change. For additive permissions, record whether the grant created the assignment and confirm no independent effective source remains before removing it.

**Alternatives considered**: Store only JSON in organization settings; rejected because it cannot safely support concurrent writes, indexed expiry scans, durable event history, or transactional decision updates. Create a new app-platform resource kind; not selected because decision and mutation coordination across multiple resource services still requires a transactional lifecycle store, while the repository's SQL migration guidance calls for limiting schema addition to cases with a concrete need.

## Authorization, resource context, and policies

**Decision**: Resolve a canonical home on the server from target kind, target UID, and active organization context. Evaluate policies and permissions only in the backend. Resolve folder policy by walking the folder ancestry and selecting the nearest defined policy. Use existing access-control evaluators and domain services for administration and grant mutations. The target-context endpoint returns a deliberately redacted summary only when the target exists and request access is allowed.

**Rationale**: `pkg/services/accesscontrol` provides Grafana's authorization model, while folder, datasource, team, and org services own their data and access changes. Frontend permission checks are only for presentation and cannot protect API or Slack actions. Returning target context from a dedicated endpoint lets a signed-in requester use a shared resource link without granting access to the resource's contents.

**Alternatives considered**: Trust a client-supplied home or approver list; rejected because callers could route requests to a weaker policy. Reuse a folder policy for all requests; rejected because the spec assigns team, datasource, and organization homes distinct policy scopes.

## Notifications, Slack, and in-app status

**Decision**: Add a feature-owned notification/event outbox and inbox API. Use `pkg/services/notifications.Service` for email delivery and its template mechanism for request/decision/reminder emails. Use the selected Alerting contact-point UID for outbound Slack messages, but implement a separate Slack interactive callback that verifies Slack request signatures and timestamps, binds the action to the stored request and originating channel/message, maps the Slack actor to an eligible Grafana user, and invokes the same transactional decision service. Make callback decision handling idempotent.

**Rationale**: `pkg/services/notifications/notifications.go` provides email and webhook sending but no general in-app notification feed was found in core. Request status/history and an outbox therefore provide a reliable feature inbox and retryable notification delivery. Alerting's receiver service resolves existing contact points and protects secret settings, but the local code does not provide Slack interactive decision callbacks; an outbound contact point alone cannot authenticate an approver's action.

**Alternatives considered**: Treat the Slack contact point as the full interactive integration; rejected because it only sends notifications and does not verify interactive actors/actions. Put approval links in email; use secure links into Grafana for decisions, per the feature assumptions, and do not decide directly from email.

## On-call integrations

**Decision**: Define a feature-owned `OnCallResolver` interface with provider adapters for Grafana IRM, PagerDuty, Opsgenie, and a configured custom endpoint. Only an affirmative, current assignment for the canonical home can produce an automatic approval. Any timeout, invalid response, provider error, or unknown identity falls back to human review and creates a visible policy-health event. Use bounded HTTP timeouts, disable redirects, and validate configured custom endpoint destinations; keep provider credentials in Grafana secure settings and never return them to the UI.

**Rationale**: Local code exposes OnCall/IRM through plugin and frontend bridges, but no shared core Go API for confirming a user's current on-call assignment was found. Alerting contact point types for PagerDuty/Opsgenie are notification integrations, not on-call verification APIs. An adapter boundary keeps provider protocols out of request logic and makes fail-closed fallback explicit.

**Alternatives considered**: Infer on-call status from alert contact-point configuration; rejected because delivery routing does not establish a user's current schedule assignment. Approve when the provider is unavailable; rejected because it would turn an integration failure into an authorization grant.

## Expiry, reminders, and multi-node execution

**Decision**: Implement a Grafana `registry.BackgroundService` that processes due reminders, pending notification retries, and expired grants in bounded batches. Use `ServerLockService` around each scan/mutation batch so only one node performs duplicate work at a time. Persist a sent marker and grant state transition transactionally; retries must be safe. Run the worker frequently enough to support the two-minute removal objective and 15-minute reminder.

**Rationale**: Grafana background services use `Run(ctx)` and periodic tickers; examples include `pkg/services/loginattempt/loginattemptimpl/login_attempt.go` and `pkg/services/cleanup/cleanup.go`. The login-attempt cleaner uses the shared server lock to prevent duplicate cleanup across nodes. A database-due-time scan plus idempotent state transitions is simpler to recover after a process restart than in-memory timers.

**Alternatives considered**: Per-grant in-memory timers; rejected because they are lost on restart and duplicated across nodes. Run expiry only when a grant is read; rejected because removal must happen without a later request.

## Frontend integration

**Decision**: Add request submission, inbox/review, and policy screens under `public/app/features/access-requests/`, register routes in `public/app/routes/routes.tsx`, and use typed feature API hooks. Add resource-specific request actions to denied dashboard, folder, and datasource views. Add team request/policy entry points in the existing team pages and folder policy controls in the folder UI.

**Rationale**: Grafana centralizes application route descriptors in `public/app/routes/routes.tsx`; feature APIs commonly use RTK Query or existing API-client hooks. Team page tabs are in `public/app/features/teams/TeamPages.tsx`, folder browsing is in `public/app/features/browse-dashboards/`, and dashboard loading/error state is managed by `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts`. The denied dashboard flow currently renders generic load errors, so the implementation must add an explicit request action there while keeping backend target-context validation authoritative.

**Alternatives considered**: Build policy management into a single global settings page only; rejected because folder, team, and datasource administrators need a contextual route into their home policy. Enforce permissions only through route guards; rejected because resource access failure is discovered after route entry, and users without resource access must still reach request submission.

## Configuration defaults

**Decision**: Add organization settings for request enablement, role-elevation enablement, and default policy. Add instance configuration for cross-organization request enablement and the maximum grant duration (8h default, configurable up to a hard-coded 24h ceiling). A duration is valid only when positive, permitted by the home policy, and no greater than the instance maximum.

**Rationale**: This directly implements FR-025 and FR-017 while keeping tenant-level controls in the organization and instance-wide controls with the operator. The Slack callback signing secret must also be provisioned as an instance secure setting; it is never returned by APIs.

**Alternatives considered**: Allow organization policies to enable cross-organization requests or set their own instance ceiling; rejected because FR-025 assigns both controls to instance operators and policy values must never exceed the instance maximum.
