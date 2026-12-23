# Change Events Research

This research resolves the design choices left open by the feature specification and the current repository patterns. The repository constitution is an unfilled template, so the choices below use Grafana's existing service, annotation, alerting, provisioning, and frontend conventions.

## Decisions

### Structured change-event storage and annotation compatibility

**Decision**: Persist sources and normalized change events as structured records behind a `pkg/services/changeevents` domain service. Provide an annotation-compatible read adapter for dashboard markers and annotation permission checks. The event search API reads structured fields directly for kind, service, environment, time, and free text. Event retention uses the configured annotation retention policy.

**Rationale**: Grafana's annotation repository already provides organization scoping, time-range and tag query patterns, cleanup, and existing marker integrations (`pkg/services/annotations`, `pkg/registry/apps/annotation`, and `public/app/features/annotations`). However, the typed `annotation.grafana.app` `AnnotationSpec` exposes text, time, dashboard, panel, tags, and scopes but no structured provider payload, enrichment, source identity, or delivery body; its search interface also does not express the complete Changes drawer filters. A change-event record preserves those fields without overloading annotation text/tags. A read adapter retains annotation rendering and annotation-read authorization behavior.

**Alternatives considered**: Store every field in legacy annotation `Data` and encode filter values as tags; rejected because the newer annotation resource does not model `Data` and tags cannot safely serve as the authoritative structured event schema. Make change events plain annotation resources only; rejected for the same schema/search mismatch. Build a separate marker renderer; rejected because Grafana already supports annotation query results in dashboards and Explore.

### Webhook ingress and provider normalization

**Decision**: Add a public versioned delivery endpoint and provider-specific adapters behind the domain service. Detect provider format from headers/body, validate the raw request before parsing, normalize supported events to the common event model, and acknowledge recognized-but-unsupported event types without persistence. GitHub uses `X-Hub-Signature-256` HMAC-SHA256; GitLab accepts its signing-token signature when configured and the shared `X-Gitlab-Token` mechanism for existing senders; Generic uses a documented HMAC-SHA256 header. Argo CD uses its unique source URL token as the credential. Enforce body-size limits, constant-time credential comparison, bounded request time, and idempotency where sender delivery IDs are present.

**Rationale**: A single delivery route lets any configured source receive several formats, as required. Keeping parsers independent from HTTP transport makes retries, limits, sample delivery, and format testing consistent. GitHub documents HMAC verification through `X-Hub-Signature-256`; GitLab documents both the signing-token HMAC headers and legacy plain-text token; Argo CD's webhook configuration documents secret-based authentication. See [GitHub webhook signature validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries), [GitLab webhooks](https://docs.gitlab.com/user/project/integrations/webhooks/), and [Argo CD webhook configuration](https://argo-cd.readthedocs.io/en/latest/operator-manual/webhook/).

**Alternatives considered**: One endpoint and parser per provider; rejected because a single source is explicitly reusable across formats and would multiply source setup. Infer the sender only from source configuration; rejected because the delivery format determines its parser. Treat unsupported events as errors; rejected because the spec requires acknowledgement and drop.

### Source API, ownership, secrets, and lifecycle

**Decision**: Expose a versioned authenticated source-management API under `/api/change-events/v1/sources` and an unauthenticated webhook ingress route under the same API prefix. Use the active Grafana organization as the owning organization. Check source-specific reader/writer access for management; map reads of events to existing annotation-read authorization. Store source ownership and destination organizations on the source, never on the creating user. Return new delivery credentials only at creation/rotation, store verifiers for shared secrets and protected secret material for provider enrichment credentials, and mask secrets in all reads. During rotation accept the previous verifier for 24 hours. Model deletion as a recoverable state that continues deliveries for 30 days; disablement rejects immediately. Restore returns the source to its pre-deletion enabled/disabled state. A background cleanup permanently removes expired deleted sources and their source credentials; event cleanup follows annotation retention.

**Rationale**: Grafana separates the annotation authorization model from management permissions, and the feature spec explicitly grants event readers access without granting source management. The versioned API contract can be consumed by the UI, file provisioning, and an external Terraform provider. Durable organization ownership satisfies creator independence. The explicit lifecycle distinction resolves the spec's different disabled/deleted delivery behaviors.

**Alternatives considered**: Reuse annotation write permission to manage sources; rejected because event readers and source managers have different privilege. Use the creator's identity for destinations; rejected because delivery must survive user departure. Persist credentials as plaintext; rejected because FR-021 requires credential protection. Delete immediately and rely on backups; rejected because the recovery period must continue processing and preserve history.

### Cross-organization fan-out

**Decision**: Resolve and validate destination organization membership during source management. At delivery time, persist/dispatch the normalized event separately to the owning organization and each additional configured organization using an internal trusted service identity with explicit destination scope. Handle a destination failure independently, record bounded failure status, and continue other destinations; retry transient failures idempotently using the source UID and sender delivery ID (or a generated delivery UUID).

**Rationale**: Existing silence and organization-scoped APIs use explicit organization context. Fan-out must not rely on the source creator's current membership. Independent destination processing follows the edge case that a missing organization must not prevent other destinations from receiving the event.

**Alternatives considered**: Use the active request organization for every write; rejected because the webhook has no interactive user context and sources span organizations. Abort all fan-out on the first destination error; rejected because the spec requires other configured destinations to continue.

### Quiet periods

**Decision**: Implement quiet periods as Alertmanager silences through Grafana's existing `SilenceService`/silence storage path. Each suppression is identified by source, destination organization, and deployment ID; event labels become silence matchers after removing internal change metadata. Repeated starts update the existing silence expiration to now plus the configured window. A matching finish/failure ends it immediately. Persist a correlation record to link silence, source, deployment, and triggering event; put a concise source/deployment/event link in silence metadata for the silences view.

**Rationale**: Grafana already validates and stores silences through `pkg/services/ngalert/notifier/silence_svc.go`; using this service keeps source-created suppression visible and interoperable with the silences UI and Alertmanager semantics. A service identity is required because ingress is unauthenticated apart from the source credential and may target other organizations.

**Alternatives considered**: Add a separate scheduler that suppresses notifications; rejected because it would bypass the established silence lifecycle and silences list. Store quiet periods only in change-event records; rejected because alert evaluation would not honor them.

### Frontend integration

**Decision**: Put source management and shared event search/detail components in `public/app/features/changeEvents/`. Reuse annotation query/marker machinery for dashboard markers and opt-in Explore overlays. Add a shared Changes drawer/timeline to dashboards and Explore, query the structured event API for advanced filters and full details, and add a six-hour service-label lookup to unified alert rule details. Enable the Changes annotation by default only for newly created dashboards that have a service variable; do not mutate existing dashboard annotation settings.

**Rationale**: Existing touchpoints are `DashboardModel.ts`, `public/app/features/annotations/{api.ts,executeAnnotationQuery.ts,standardAnnotationSupport.ts}`, `public/app/features/explore/Explore.tsx`, and `public/app/features/alerting/unified/components/rules/RuleDetails.tsx`. Explore graph overlays are explicitly opt-in in the spec.

**Alternatives considered**: Replace the annotation query system; rejected because the standard path already drives dashboard/Explore markers. Put management UI in annotation components; rejected because source lifecycle and annotation reading have distinct access controls and responsibilities.

### Provisioning, Terraform, audit, metrics, and feature toggle

**Decision**: Add file provisioning through `pkg/services/provisioning/changeevents` with provenance-aware ownership and server-admin-controlled cross-organization configuration. Use the source management contract as the integration boundary for the Terraform provider; the provider implementation is outside this Grafana checkout. Emit structured lifecycle audit events through `pkg/apiserver/auditing.Logger` (`auditing.FromContext(ctx).Log(auditing.Event{...})`) with actor UID, organization namespace, source UID, action, and outcome; never include credential values or raw deliveries. Register bounded Prometheus counters/histograms/gauges through injected registries for delivery outcome, processing delay, enrichment outcome, and current open quiet periods. Add the `changeEvents` toggle in `pkg/services/featuremgmt/registry.go`, with the public-preview default off and GA default on, then regenerate toggle artifacts.

**Rationale**: Existing alerting file provisioning separates provisioner from service logic and tracks provenance. Grafana's apiserver audit package provides a logger and structured `Event` with namespace, subject, verb, object, outcome, and safe extra fields, so audit requirements do not depend on a bespoke audit table. The Terraform provider is not in this checkout, so the backend must provide a stable contract rather than pretending provider code can be changed here. The repository instrumentation guidance requires bounded metric labels; IDs, source names, repositories, event kinds from arbitrary input, and secrets are excluded from labels. `AGENTS.md` requires generated feature toggle artifacts after registry changes.

**Alternatives considered**: Add Terraform code here; rejected because no provider project exists in this repository. Store audit history in the event/source tables; rejected because Grafana already provides structured audit sinks and a separate audit table duplicates their retention and delivery responsibilities. Treat generic request access logs as sufficient audit; rejected because FR-026 requires named lifecycle actions and actor. Use source/event identifiers as metric labels; rejected due unbounded cardinality.

## Resolved Specification Questions

- GitHub support covers deployment, deployment status, push to the default branch, and release; `workflow_run` remains unsupported as stated in the spec assumptions.
- GitLab supports the provider signing-token signature and shared-token compatibility. Argo CD uses a source-specific credential URL. Other request shapes can use Generic.
- Source deletion continues processing only during the configured recovery period; disablement returns a permanent-gone response. Restore recovers the pre-delete enabled/disabled state.
- Cross-organization delivery is best-effort per destination with independent continuation and idempotent transient retry.
- Event records and source records are distinct. A read adapter is the compatibility boundary for annotations; the event service owns structured filtering, raw delivery, enrichment, and event retention.
- Management endpoints and schemas are specified in [contracts/http-api.md](contracts/http-api.md). Terraform provider work consumes this contract from its separate provider repository.
