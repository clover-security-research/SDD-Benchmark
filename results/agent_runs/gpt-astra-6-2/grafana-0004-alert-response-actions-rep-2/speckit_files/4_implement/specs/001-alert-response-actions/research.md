# Research decisions for alert response actions

## Rule round trips

**Decision.** Represent attachments as an optional ordered array in the domain rule, legacy ruler and provisioning DTOs, file import/export and both App SDK AlertRule versions. Follow notification settings through the current and historical rule records in `pkg/services/ngalert/store/rules/models.go`, the API adapters in `pkg/registry/apps/alerting/rules/conversion.go`, and `pkg/services/provisioning/alerting/rules_types.go`. Change the CUE sources in `apps/alerting/rules/kinds/{v0alpha1,v1beta1}` and regenerate their bindings. Coordinate provider schema and read-after-apply checks with its maintainers.

**Rationale.** Version diffing, optimistic updates, rule revision rollback and provisioning export all depend on complete conversions. Empty attachments have the existing behavior. Verify round trips with empty, automatic and manual attachments, typed bindings and an explicit resolve trigger.

**Alternatives considered.** Storing action references only in UI state loses them on provisioning. Encoding the references as alert labels changes instance identity.

## HA execution and scheduling

**Decision.** Consume the complete successful result of `ProcessEvalResults` at its live caller in `pkg/services/ngalert/schedule/alert_rule.go`. The manager returns all changes including missing series after state persistence and historian processing. Map the evaluation to the effective firing lifecycle, including keep-firing intervals. Ignore non-live uses such as backtests. For attached rules, serialize updates of a durable per-instance episode cursor using a unique index, compare-and-set and transaction retries. Use the scheduled evaluation time to discard older or repeated observations. Open the episode on first observed firing, close it on recovery, and reserve all applicable run keys in the same transaction.

**Rationale.** A lagging replica can observe a local transition after another replica has advanced. The shared cursor and unique run key preserve one episode identity across replicas, restarts and repeated evaluations. Keep the open cursor even when its original run ages out. Persist a closed watermark long enough to reject stale observations. Use the shared Grafana database in HA and SQLite for single-instance operation.

**Alternatives considered.** The Alertmanager sender receives a subset filtered by resend timing. A historian query can race with a concurrent writer. Per-process locks and replica-local start timestamps cannot arbitrate concurrent evaluators.

## Attempts, quotas and approvals

**Decision.** Reserve each outbound attempt with a transaction that checks the run state, consumes an org-wide execution slot for the preceding minute, and records a unique attempt number. Dispatch after commit. Keep scheduled retries durable and drive bounded batches of due work from existing Grafana alerting scheduling, independently of further transitions for that instance. Only automatic attempts retry on network failure or an unaccepted 5xx, with at most two retries and increasing delays. Return a stable run identifier to destinations for correlation. Record an interrupted in-flight attempt as indeterminate delivery and apply the same retry limits. For manual and approval-triggered dispatch, do not reclaim an ambiguous send as a fresh launch.

**Rationale.** SQL orders approvals, expiry, rejection and final dispatch claims. A unique voter row and a conditional pending-to-approved transition serialize the final votes. A recorded vote remains queryable after execution. A remote service may perform work before its response is lost. The attempt record preserves that ambiguity.

**Alternatives considered.** Holding a database transaction open through HTTP would consume connections without making the external operation atomic. Independent replica counters multiply the org limit. A dedicated queue or elected worker adds infrastructure excluded by the spec.

## Notifications, credentials and identity

**Decision.** Use the org notifier's contact-point secrets and transport integration (`pkg/services/ngalert/notifier`) and the pinned `github.com/grafana/alerting` receiver/template library. Extend the library where its payload builders own channel formatting, then pin the compatible release. Validate every rendered destination and redirect with the configured transport policies. Separate the protected wire request from its diagnostic projection. Scrub known secure values throughout request and response fields, including echoes, before retaining or logging any evidence. Share that projection across test, run detail, export and curl. Provision the org automation identity through Grafana's service-account service and constrain its privileged dispatch to the operation authorized for the run.

**Rationale.** Redirects and templated hostnames require validation at dispatch time. Redacting only the header field on reads would leave response echoes in storage. Notification templates run in multiple contexts, including grouped messages and preview, so construct instance-specific capabilities behind a shared helper with an inert preview mode.

**Alternatives considered.** A general-purpose HTTP client would diverge from existing notification policies. Author API tokens stop working when the author leaves. Executable GET links allow mail and chat previews to mutate live alerts.

## Access, UI and operations

**Decision.** Enforce org and current folder permissions in the service shared by API, previews, tests and authenticated confirmation. Apply folder-read filtering before run pagination and aggregations. Use the existing React/RTK Query alerting feature and its MSW testing patterns for library, rule editor, run detail and confirmation. Bind the implementation to the preview toggle, operator setting and per-org button setting; recheck gates on confirmation. Report bounded state, trigger, action type, decision and operation labels. Keep individual run, org and rule identifiers in structured log fields. Use existing cleanup scheduling for retention and expiry and enforce expiry synchronously on every decision.

**Rationale.** UI visibility cannot establish authority. The same actor may arrive from multiple channels and must map to one Grafana identity for voting. One stored diagnostic projection gives the timeline, rule and org lists consistent evidence. Existing scheduler and cleanup lifecycles support multiple replicas without adding a service.

**Alternatives considered.** Channel-local votes cannot enforce distinct approvers. Per-instance metric labels grow with alert cardinality. Letting cleanup timing alone determine expiry permits late votes.
