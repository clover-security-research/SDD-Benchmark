# Research — Alert Response Actions

## Durable orchestration and HA

- **Decision** — Use the existing Grafana SQL database for canonical episode state, durable run creation, worker claims, idempotency receipts and attempt admission. Integrate through the Grafana-managed evaluation state path and require a committed episode transition before scheduling work. Use database uniqueness and compare-and-set transitions.
- **Rationale** — The evaluator can observe the same alert on multiple replicas. Local state timestamps and notifier delivery deduplication cannot provide a common identity or persist approval decisions across restarts. The shared database is already an HA dependency.
- **Alternatives considered** — In-memory queues, a new broker, and deduplication using notification timestamps.

## Operation snapshots and authority

- **Decision** — Freeze rendered parameters, approval policy, retry policy and secret versions at request time. Store secret-bearing fields encrypted. Revalidate current action, rule and relevant grants before deciding and before dispatch. Use an org-owned service account with scoped grants and invoke Grafana operations through existing authorization-aware services or an explicitly registered internal API operation.
- **Rationale** — Approvals apply to the operation reviewers saw. Rechecking live authority prevents a snapshot from carrying revoked privileges forward. Direct service dispatch avoids a general HTTP loopback proxy. Sources include `pkg/services/ngalert/accesscontrol`, `pkg/services/ngalert/notifier/silence_svc.go`, `pkg/services/serviceaccounts` and `pkg/services/secrets`.
- **Alternatives considered** — Rerender on approval, run as the requesting user or inherit Admin privileges.

## HTTP execution and evidence

- **Decision** — Use a dedicated Go HTTP client with Grafana outbound policy integration. Validate normalized scheme, host, port and resolved addresses at every hop, enforce the selected address at dial time, and check separate credential grants before forwarding secure headers. Apply an overall attempt deadline, including redirects and body capture.
- **Rationale** — Authors need approved internal destinations with enforcement at dispatch. Capture a public redacted evidence projection before persistence or logging, including echoed secrets in headers, bodies, URLs and errors. Bound response handling and use one redaction path for result, history and export. Suppress evidence fields when safe rendering cannot be established.
- **Alternatives considered** — A generic unrestricted client, an Internet-only destination policy, and redacting only the original secure header slots.

## Rule configuration and clients

- **Decision** — Store attachment configuration with the Grafana-managed rule and preserve it through legacy rule stores, the AlertRule resource APIs and file provisioning. Expose a versioned service API with OpenAPI-backed client generation for the library and run operations. Let the Terraform provider consume the same public management API and round-trip attachment fields through its managed rule resource.
- **Rationale** — The rule is the attachment's authority and lifecycle owner. One write model prevents export and edit paths from dropping bindings. The AlertRule versions in `apps/alerting/rules/kinds` and the generated client conventions in `public/app/features/alerting/unified/AGENTS.md` establish the integration points.
- **Alternatives considered** — Separate mutable attachments managed only through custom screens, and manually maintained RTK Query endpoint definitions.

## Confirmation and channel behavior

- **Decision** — Sign opaque, high-entropy references to immutable server-side operation records with an HA-shared, purpose-specific signing key. Use a two-hour validity default for live alert links, capped at pending-run expiry for approval links. Check the live org link policy on GET and POST. Provide a read-only confirmation page, same-origin POST and per-issued-link receipts. Require login for Run and decisions, binding decision receipts to the authenticated user.
- **Rationale** — A single record binds all operation inputs without putting names, matchers or secrets in the URL. A bounded lifetime limits bearer exposure. Per-user decisions allow several people to use one approval notice. Sample links open a preview-only view.
- **Alternatives considered** — State-changing GETs, indefinitely valid tokens and per-channel authority rules.

## Notification delivery ownership

- **Decision** — Extend the per-alert notification data and default renderers in the pinned `github.com/grafana/alerting` dependency, then update the pin and wire the resolver in `pkg/services/ngalert/notifier/alertmanager.go`. Update local MJML email templates and regenerate HTML. Use a separate inert resolver in `notifier/templates.go`.
- **Rationale** — The receiver dependency owns Slack, Teams and webhook serialization. Grafana owns validation, issuance and execution. Grouped notifications need per-instance links even when they share one message.
- **Alternatives considered** — Post-process rendered messages or embed one group-wide set of links.

## Failure recovery and release dependencies

- **Decision** — Use the alerting SQL transaction helper and worker leases. Persist an attempt before I/O and treat loss of its outcome as ambiguous. Reconcile silence writes by stable operation identity. Require idempotent create/reconciliation support at the silence boundary before enabling anonymous silence. Coordinate preview delivery of receiver changes and Terraform resource/update support with their owning releases.
- **Rationale** — A SQL claim can guarantee a single logical run while an external side effect has its own commit boundary. An ambiguous acknowledgement of a write cannot prove the external operation failed.
- **Alternatives considered** — Blindly replay a lost worker claim, require new infrastructure or ship Terraform support through an unrelated endpoint.
