# Research: Alert Response Actions

## Decisions

### Persist response-action data in unified alerting SQL storage

- **Decision**: Add a response-actions service under `pkg/services/ngalert/responseactions` and register SQL migrations in `pkg/services/sqlstore/migrations/ualert/`. Keep actions, attachments, approvals, runs, and organization settings durable in SQL.
- **Rationale**: Existing Grafana-managed rules and alerting state use SQL migrations and services. Run history requires folder-aware queries and configurable retention; approval and duplicate prevention require transactional state. A dedicated association avoids copying reusable action definitions into rule JSON.
- **Alternatives considered**: Keep attachments in rule documents (couples reusable actions to rule persistence and does not give runs an appropriate store); process memory or logs (cannot provide multi-replica uniqueness, approval transactions, queryable history, or retention).
- **Repository references**: `pkg/services/ngalert/store/rules/`, `pkg/services/sqlstore/migrations/ualert/`, `pkg/services/ngalert/cluster/evaluation_coordinator.go`.

### Make run identity and state changes durable and idempotent

- **Decision**: Create automatic runs under a database uniqueness constraint on organization, rule, alert-instance fingerprint, firing episode, attachment, and firing/resolve phase. Use a transactional claim/state transition for worker execution and quorum completion. Retry network/server failures within the same run, up to two retries with backoff.
- **Rationale**: Evaluator coordination helps in HA mode but is not a durable correctness boundary for every retry, deployment, or concurrent observation. Database uniqueness protects the product requirement across replicas and process restarts. Approval quorum must trigger at most one execution.
- **Alternatives considered**: In-memory deduplication or relying exclusively on evaluation coordinator leadership (lost on restart or insufficient for other concurrent paths); insert a new run per retry (misrepresents a single requested run and inflates history).
- **Repository references**: `pkg/services/ngalert/cluster/evaluation_coordinator.go`, `pkg/services/ngalert/store/`.

### Use the existing alerting API and generated frontend clients

- **Decision**: Define a versioned alerting HTTP API and generated API client types/hooks. Implement handlers in the unified alerting API boundary and delegate policy and persistence to the service. Use a focused API group registration where required by the generated client/API platform.
- **Rationale**: Alerting UI guidance requires generated `@grafana/api-clients` clients for new APIs, with `enhanceEndpoints` only for generator gaps. Existing unified alerting API handlers own alerting routes and can reuse authentication, organization scoping, and service wiring.
- **Alternatives considered**: Hand-written RTK Query endpoints (contrary to alerting conventions and leaves API/client schemas divergent); embedding a second generic CRUD framework in the frontend.
- **Repository references**: `public/app/features/alerting/unified/AGENTS.md`, `public/app/features/alerting/unified/api/testReceiversApi.ts`, `pkg/services/ngalert/api/`, `pkg/registry/apps/alerting/`.

### Follow Grafana secrets, feature-toggle, and authorization patterns

- **Decision**: Store secure values with Grafana's existing secrets/encryption service, return only secure-field presence in read/edit responses, register `alertingResponseActions` through the feature-toggle source and generated outputs, and define organization-level read/write/approve RBAC actions. Check rule-folder authorization for rule attachments, manual runs, and run details.
- **Rationale**: This reuses platform security and feature management and preserves the specification's split between organization-wide action permissions and folder-scoped rule access. All service operations must enforce the checks regardless of UI visibility.
- **Alternatives considered**: Application-specific encryption or client-only permission gating (duplicates platform security and can be bypassed); using one broad alerting permission (cannot express approval-only or organization-wide action access).
- **Repository references**: `pkg/services/featuremgmt/`, `pkg/services/ngalert/accesscontrol/`, `pkg/services/ngalert/api/authorization.go`, `public/app/features/alerting/unified/AGENTS.md`.

### Reuse unified alerting rule, instance, and history entry points

- **Decision**: Add action management and organization-wide run history to unified alerting, attach actions in the Grafana-managed rule editor, and link per-rule/per-instance run history from existing rule details and triage instance views. Use React Hook Form, Grafana UI components, generated RTK Query APIs, and existing access hooks.
- **Rationale**: This follows current unified alerting navigation, form, API and authorization conventions while meeting each specified entry point.
- **Alternatives considered**: A separate frontend app (duplicates alerting navigation and permissions); a new Redux data layer (the feature guidance prefers RTK Query).
- **Repository references**: `public/app/features/alerting/unified/components/rules/RuleDetails.tsx`, `public/app/features/alerting/unified/triage/`, `public/app/features/alerting/unified/api/`, `public/app/features/alerting/unified/components/rule-editor/`.

### Render notification controls through the existing template pipeline

- **Decision**: Extend the existing Grafana-managed alert notification template/control rendering and preview path. Provide safe helper data for acknowledge and parameterized silence controls across Slack, Microsoft Teams, email and webhook output. Route anonymous acknowledge/silence through a dedicated confirmation endpoint; route Run and Approve through signed-in Grafana APIs.
- **Rationale**: Grafana-managed template preview and silence creation already exist. Link GET requests must not mutate state because chat and mail software fetch links to generate previews. Anonymous operations need explicit narrow authority rather than weakening the existing authenticated silence API.
- **Alternatives considered**: Mutating on GET (vulnerable to link preview fetches); weakening general silence endpoints (widens anonymous authority); separate template engine (duplicates existing alerting semantics).
- **Repository references**: `pkg/services/ngalert/api/api_alertmanager.go`, `pkg/services/ngalert/notifier/templates.go`, `pkg/services/ngalert/api/api_alertmanager_silences.go`, `public/app/features/alerting/unified/api/templateApi.ts`, `packages/grafana-alerting/`.

### Redact credentials from run snapshots and copied requests

- **Decision**: Persist a request snapshot with secure headers replaced by redaction markers; never persist resolved credential values in the run record or logs. Copy as curl uses the redacted snapshot with a replacement marker.
- **Rationale**: Run details are available to rule readers, a broader audience than action editors. Storing or copying resolved credentials would turn run history into a credential-read API and conflict with the secure-value requirement.
- **Alternatives considered**: Store the full request (makes credentials readable from run history or requires a second secret-protected run payload); suppress all request display/copy (does not meet the useful reproduction workflow).
- **Trade-off**: The copied request accurately represents the non-secret request fields but requires the caller to provide secret values before replay.

### Validate rendered web request destinations with platform controls

- **Decision**: Use Grafana's managed HTTP client and enforce safe schemes and destination/IP rules on rendered URLs, including redirect handling, before sending a request. Do not execute scripts or shell commands.
- **Rationale**: Action URLs include alert-controlled template data and run with server network access; checking only the template supplied by an editor is insufficient. Existing platform HTTP controls should remain the policy boundary.
- **Alternatives considered**: Plain `net/http` without destination checks (creates a server-side request forgery path); support arbitrary server commands (explicitly out of scope and unsafe).

### Expire and revalidate signed response links

- **Decision**: Issue signed tokens scoped to organization, current alert instance, operation, and allowed parameters, with a 24-hour expiry and one-time confirmation record. Revalidate feature enablement, link enablement, and current rule/instance state when applying the confirmation.
- **Rationale**: Old notification links must stop working when disabled or stale, and the token must not authorize arbitrary actions. Short-lived tokens limit exposure while supporting ordinary on-call response windows.
- **Alternatives considered**: General anonymous API credentials (excessive authority); long-lived unauthenticated mutation URLs (remain usable after settings or alert state change); mutating on link open (preview clients can activate it).

## Resolved Scope Questions

- **Storage choice**: SQL-backed service and related alerting migrations.
- **Concurrency model**: Database-enforced idempotency and transactional approval/run state transitions.
- **Notification safety**: Read-only landing GET followed by a confirmation POST for anonymous acknowledge/silence.
- **Credential display**: Secrets remain protected; run snapshots and Copy as curl redact them.
- **Outbound request safety**: Use managed HTTP/network policy and validate the final rendered URL.
- **API/UI conventions**: Versioned alerting contract with generated API client; unified alerting frontend.
- **Feature state**: Global `alertingResponseActions` feature toggle plus persisted organization-level enablement and limit settings.
