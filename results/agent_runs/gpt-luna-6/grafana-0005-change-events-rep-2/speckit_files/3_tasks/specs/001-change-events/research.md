# Research: Change Events

## Decisions

### Use a Grafana app-platform app for sources and canonical change records

- **Decision**: Add a `changeevents` app under `apps/changeevents/`, with CUE-defined `ChangeSource`, `ChangeEvent`, `ChangeEventProjection`, and `DeploymentWindow` kinds, versioned Go types, generated API clients, selectable fields, and custom routes for webhook ingestion and filtered search. Use app-platform resource storage for durable state. Keep one `ChangeEvent` as the canonical record in the source organization and create one `ChangeEventProjection` per destination organization; link each projection to an annotation-compatible organization marker for dashboard, Explore, and alert-rule surfaces.
- **Rationale**: Grafana is moving new resources to the app platform; the SQL migration guide warns that new legacy migrations create a long-lived compatibility burden. The current annotation app already uses namespaced resources and custom search routes. A destination-local event projection lets readers in each configured organization open event details under that organization's annotation permissions while keeping source credentials and lifecycle state out of the legacy annotation record.
- **Alternatives considered**: Store the complete event in `annotation.Data` (does not model lifecycle, secrets, retention, or rich search cleanly); add new tables to the legacy SQL store (simple query control, but creates another legacy migration); use only annotations (cannot represent sources, credentials, deployment windows, and exact deliveries safely).

### Keep source settings, events, and alert quieting in a domain service

- **Decision**: Put provider parsing, credential validation, default-label merging, source lifecycle, retention, fan-out, enrichment, and deployment-window orchestration behind the `apps/changeevents` service layer. Keep webhook handling thin: authenticate, classify, validate, persist the accepted event, and return success. A controller reconciles persisted processing state and uses idempotent destination projections so work survives restarts and retries.
- **Rationale**: This creates one normalization path for provider deliveries and sample-event submissions and isolates provider differences from REST/resource APIs and UI code. Persisted resource state is the durable work queue, supporting retries and the five-second visibility target without an additional queue dependency.
- **Alternatives considered**: Process enrichment and silencing inline (makes webhook latency depend on third-party APIs and Alertmanager); duplicate provider logic across handlers (risks inconsistent validation and event normalization).

### Reuse existing annotation visibility and add dedicated event detail APIs

- **Decision**: Project event UID, timestamp, summary, and searchable labels into an organization-wide annotation record tagged `change`; omit dashboard UID so the marker is organization-wide. Extend annotation search only as needed to include the projected record. Fetch rich event details through Change Events endpoints after existing annotation-read permission checks.
- **Rationale**: `pkg/services/annotations` and `apps/annotation` already provide organization markers, time/tag search, and annotation access-control behavior. This also feeds dashboard annotation layers and Explore's annotation query path without making the event API a second general-purpose annotation system.
- **Alternatives considered**: Replace annotations with a new Changes-only marker system (would split established dashboard and Explore behavior); return the raw delivery inside annotation payloads (would expand sensitive data exposure and payload size).

### Use supported alerting silence operations through a trusted internal boundary

- **Decision**: Add a narrowly scoped internal operation to create, extend, find, and expire quieting silences per destination organization. It must use the existing `pkg/services/ngalert/notifier` silence store/Alertmanager operations, with Change Events-owned identity and idempotency metadata, rather than invoking the user-facing silence API or impersonating a human.
- **Rationale**: `SilenceService` authorizes operations against a user identity, while webhook deliveries intentionally do not require a Grafana user. Alertmanager is the existing source of silence behavior. A trusted internal boundary avoids granting webhook callers general silence permissions.
- **Alternatives considered**: Call the public silence endpoint with a service-account token (creates a long-lived user credential and user-owned silences); write directly to Alertmanager storage (bypasses validation and can diverge from the current implementation).

### Use current provider libraries where available and standard HTTP for the rest

- **Decision**: Use the already-declared `github.com/google/go-github/v82` dependency where it covers GitHub enrichment; use Go's `net/http` and JSON decoding for GitLab, Argo CD, Generic, and self-managed API base URLs. Add no dependency in this plan.
- **Rationale**: Existing Grafana dependencies cover GitHub API access; `net/http` supports custom hosts and avoids coupling the core feature to extra SDK versions. Provider payloads remain behind adapters.
- **Alternatives considered**: Add vendor-specific SDKs (larger dependency and version surface); implement GitHub calls manually (duplicates functionality already in the module).

### Persist only delivery material needed for event inspection and replay

- **Decision**: Retain the exact request body and allowlisted non-secret delivery metadata with the event, subject to a request-size limit and at-rest protection from the app platform's storage/security facilities. Never retain authentication headers or credentials in the replay command. The command uses the ingest URL and an environment-variable placeholder for the signing secret.
- **Rationale**: The specification requires readable received bodies and safe replay guidance; provider headers commonly contain credentials or signatures and must not be exposed as part of the saved request.
- **Alternatives considered**: Persist all request headers (unnecessary secret exposure); redact the body at ingest (would violate exact-delivery inspection); omit the body (would remove a required troubleshooting path).

### Keep the Terraform provider as an API-contract consumer

- **Decision**: Define stable source resource fields and REST/resource API semantics in this repository; implement the actual Terraform provider resource in the provider's repository, which is outside this Grafana checkout. File provisioning and the API contract remain in this implementation plan's Grafana scope.
- **Rationale**: The Terraform provider is maintained outside this checkout. A versioned source API gives that provider and this UI a common management surface without placing provider code in the Grafana monorepo.
- **Alternatives considered**: Add Terraform provider code here (no provider project/module exists in this checkout); make Terraform call internal implementation details (would tightly couple separate release cycles).

### Model source deletion as recoverable retention, separate from disabling

- **Decision**: Represent `active`, `disabled`, and `deleted` as distinct source states. A disabled source rejects deliveries. A deleted source remains ingest-enabled during its 30-day recovery window, is hidden from ordinary source listings, and is purged at retention expiry. Restoring it returns it to active state with the same UID and event history.
- **Rationale**: This follows FR-019 and avoids treating deletion as immediate credential revocation. It also makes the otherwise surprising delivery behavior explicit and testable.
- **Alternatives considered**: Make deleted sources reject deliveries (contradicts the feature specification); treat delete as disable (cannot distinguish user intent or recovery retention).

## Repository Findings

- Go module version is 1.27.4; Grafana's frontend is TypeScript/React.
- Annotation backends and APIs exist in `pkg/services/annotations/` and `apps/annotation/`. The app-platform Annotation kind has selectable time and dashboard fields, and its app registers custom search routes.
- The dashboard Scene annotation data layer is implemented in `public/app/features/dashboard-scene/scene/DashboardAnnotationsDataLayer.ts` and related serialization code. The shared frontend annotation reader is `public/app/features/annotations/api.ts`.
- Alert-rule details are in `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx`; current alert annotation helpers read state history and are not service-label change searches.
- Alert silences are handled by `pkg/services/ngalert/notifier/SilenceService` and a `SilenceStore` backed by the multi-org Alertmanager integration.
- Feature toggles are registered in `pkg/services/featuremgmt/registry.go` and generated for Go and frontend consumers. The feature's preview default is off; the GA default is on.
- File provisioning has established service boundaries under `pkg/services/provisioning/`; source provisioning should register with that orchestration rather than the frontend repository-sync feature.
- The Terraform provider is not present in this repository; its integration is through the source management contract.

## Resolved Constraints

- Delivery processing is asynchronous after durable acceptance. A successful webhook response means the event is persisted; enrichment, annotation projection, fan-out, and quieting may continue in workers.
- Deduplicate provider retries by source UID plus provider delivery ID when available. Generic requests may supply an idempotency key; absent one, they are accepted as distinct submissions.
- The per-source limit defaults to 600 deliveries per minute. Rate limiting occurs before durable acceptance and returns a retryable throttling response.
- Worker and enrichment metrics use provider/result/status labels only; never use source UID, source name, repository, service, or organization as metric labels.
- New kinds use namespace as the owning organization and do not record the creating user as ownership. Credential rotation stores active and previous signing-key references; previous-key validity ends 24 hours after rotation.
- Logical source deletion is an explicit state change, not physical resource deletion, while recovery is available. Purging source configuration and credentials after 30 days does not cascade-delete event history or annotation records, which follow annotation retention.

