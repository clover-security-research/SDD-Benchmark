# Research: Alert Response Actions

## Repository findings

- The repository uses Go 1.27.4 and React/TypeScript; managed alert rules are represented by the `apps/alerting/rules` app and CUE schemas, including a preferred `v1beta1` API version.
- Unified alerting evaluation, state transitions, notification configuration, silences, and rule access live under `pkg/services/ngalert`. Rule APIs and provisioning adapters are in `pkg/services/ngalert/api`; rule transition processing is in `pkg/services/ngalert/schedule` and alert state packages.
- Grafana's secret service and existing notifier encryption are available for storing secret settings. SQL migrations are the repository pattern for durable server state.
- Alerting frontend code lives under `public/app/features/alerting/unified`; its local guidance prefers generated `@grafana/api-clients`, RTK Query, React Testing Library, and Grafana UI components.
- `.specify/memory/constitution.md` is an unfilled template. The concrete constraints are the repository-level `AGENTS.md` and the alerting frontend's `AGENTS.md`.
- The checkout contains Grafana's alert rule schema and provisioning API, but not the Terraform provider implementation. Terraform support can be represented in the rule resource/provisioning API here; provider schema changes must be coordinated in the provider's repository.

## Decisions

### Persist action definitions and run lifecycle in Grafana SQL

**Decision**: Use Grafana SQL tables for organization-scoped action definitions, revision metadata, action runs, individual attempts, approvals, acknowledgement records, durable enqueue/claim state, and response-link operation idempotency. Store protected setting ciphertext using Grafana's secret service. Keep rule attachments in the existing managed alert rule spec.

**Rationale**: Definitions and executions have transactional state, retention, and uniqueness requirements. Run history must survive action deletion and rule readers need access-checked history. Existing alerting and Grafana services already use SQL persistence and secret-service encryption. Keeping the attachment in the rule resource makes provisioning and API serialization follow the existing rule workflow.

**Alternatives considered**:
- Store all action and run objects as alerting Kubernetes-style resources: attractive for CRUD and schema generation, but execution attempts, approval transitions, worker claims, retention, and uniqueness need transactional state and still require a SQL execution store.
- Store action settings only in rule JSON: rejected because actions are organization-shared and reusable across rules, and deletion/secret lifecycle would be coupled to each rule.

### Extend the existing managed alert rule API with attachments

**Decision**: Add a validated response-action attachment field to the existing Grafana-managed alert rule CUE schema and all relevant generated/API provisioning representations. Use action UIDs, mode, resolve behavior, and input values in the attachment. Preserve the field through rule create/update/export and file provisioning.

**Rationale**: The app already owns versioned alert rule schemas and generated Go/TypeScript types. Reusing it keeps the rule edit flow and provisioning behavior aligned with the rules that can run actions. The spec excludes data-source-managed rules, so the rule type is an appropriate place to enforce that boundary.

**Alternatives considered**:
- Keep attachments in a separate SQL mapping only: would require synchronization when rules are edited, deleted, exported, or provisioned, and creates two sources of truth.
- Add action attachment fields to the notifications app: rejected because attachment ownership and access follow the rule, not notification routing configuration.

### Make automatic execution durable and deduplicated

**Decision**: Convert firing and optional resolve transitions into durable outbox jobs. Include a stable transition/episode identity and a unique database key over organization, rule, alert instance, attachment, and transition type. Claim jobs with leases so multiple Grafana replicas cannot execute the same run concurrently.

**Rationale**: In-memory scheduling alone cannot guarantee the spec's once-per-episode behavior across retries, process restarts, or replicas. SQL uniqueness and atomic claims make duplicate observations harmless, while an outbox separates alert evaluation latency from action network latency.

**Alternatives considered**:
- Invoke actions synchronously from evaluation: rejected because remote calls block alert evaluation and are vulnerable to evaluator retry/replay.
- Deduplicate in process memory: rejected because replicas and restarts do not share the key space.

### Use versioned action snapshots and explicit run attempts

**Decision**: Resolve the current action revision when an invocation is accepted and persist that revision on the run. Snapshot the rendered non-secret request and keep protected header values encrypted. Retain each retry attempt under the same run; redact protected values from responses returned to clients and safe curl output.

**Rationale**: Historical records must remain understandable after an action changes or is deleted. Separate attempt rows preserve the network/server retry outcomes while keeping one logical run for approval, retention, and history.

**Alternatives considered**:
- Store only the action UID and render on history reads: rejected because later edits or deletes would alter the displayed request and might make it impossible to reproduce the original non-secret request.
- Store only the last attempt: rejected because it obscures retry behavior and intermediate failures.

### Keep notification actions safe for link scanners

**Decision**: Use signed, operation-specific response links for acknowledgement and silence. GET displays a confirmation only; an explicit POST mutates alert state and is idempotent. Revalidate rule existence and organization link-disable state on confirmation. Run and approval links require Grafana authentication and authorization.

**Rationale**: Chat and email clients prefetch links. A read-only GET prevents link scanners from changing alert state. Signed operation claims bind the link to an alert and allowed parameters without creating an unauthenticated action-execution capability.

**Alternatives considered**:
- Mutate state on GET: rejected because notification clients prefetch links.
- Treat the signed URL as authorization for action execution or approval: rejected because the spec explicitly requires Grafana authentication for these operations.

### Attribute anonymous acknowledgements explicitly

**Decision**: Store authenticated Grafana user identity when the responder is signed in. For accountless acknowledgement/silence confirmation, record the confirmed display name if supplied and mark the source as a response link; Slack/Teams provider identifiers may be recorded only when verified by a provider interaction rather than inferred from a forwarded link.

**Rationale**: The accountless flow needs a useful responder attribution without pretending that an email or chat URL proves the identity of its opener. The source field keeps the audit record honest.

**Alternatives considered**:
- Attribute every public link to the notification recipient: rejected because one notification may be sent to a group and links can be forwarded.
- Record only "anonymous": accurate but less useful; allow an optional confirmed display name while retaining the anonymous source classification.

### Bound internal Grafana API actions to the current instance

**Decision**: Implement named Grafana operations through internal service interfaces. For the generic API action, accept only a relative path on the current instance, reject host/scheme forms, and execute under an organization-managed service identity with restricted permissions.

**Rationale**: This meets the spec's internal operations and organization-managed identity requirements while preventing a configurable action from turning into an arbitrary authenticated proxy. Existing service interfaces avoid loopback HTTP where a supported internal service exists.

**Alternatives considered**:
- Allow arbitrary external URLs with Grafana credentials: rejected because it leaks credentials and enables SSRF.
- Route every operation through the public HTTP listener: less direct than internal service calls and adds a self-request/authentication dependency; retain it only for API paths that have no service-level equivalent and still constrain it to this instance.

### Roll out through the existing feature-toggle and configuration patterns

**Decision**: Add a generated `alertingResponseActions` feature toggle for the public-preview off-by-default gate, plus operator configuration for global availability, retention, and the per-organization rate limit. Store the organization-level response-link disablement with organization action settings.

**Rationale**: Grafana already uses generated feature toggles and operator configuration for staged feature rollout. The feature spec distinguishes instance-level controls from organization-level link control, so they remain separate.

**Alternatives considered**:
- Use only a UI toggle: rejected because server-side routes and workers must also enforce rollout.
- Use only one organization setting: rejected because an instance operator must be able to disable the feature globally.

### Keep Terraform schema work as an explicit integration boundary

**Decision**: Define the attachment fields in Grafana's rule resource and provisioning contract and include round-trip coverage for API/file provisioning. Treat the external Terraform provider's schema/update as a coordinated consumer change outside this checkout.

**Rationale**: This repository can expose a stable API shape and support file provisioning, but it does not contain the Terraform provider source. Provider work cannot be implemented in this repository alone.

**Alternatives considered**:
- Claim full Terraform implementation in this repository: rejected because there is no provider implementation here.
- Drop Terraform compatibility: rejected because the feature requirement explicitly includes it; the contract is designed to make the external update straightforward.

## Alternatives and open implementation details

The precise SQL schema/migration layout, internal service interfaces for each Grafana operation, route registration, and generated CUE output paths should follow the current subsystem patterns during implementation. These are implementation details, not unresolved product decisions. Notification-provider rendering must preserve the response operation parameters and use the same confirmation endpoint; providers that cannot render interactive controls will use ordinary links. The existing Terraform provider repository must consume the attachment contract for end-to-end Terraform support.
