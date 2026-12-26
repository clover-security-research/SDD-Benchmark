# Phase 0 research

## Live transitions and persistence

**Decision.** Observe full ProcessEvalResults output in pkg/services/ngalert/schedule/alert_rule.go on live evaluations. Feed current observations into a durable cursor, including repeated firing observations so another replica can recover a missed write. Retry transient persistence failures in evaluation order.

**Rationale.** state/manager.go also serves backtests and filters notification callbacks by resend timing. Replica-local start times can disagree. Shared SQL can serialize a single episode generation and admission across replicas.

**Alternatives considered.** Notification triggers miss suppressed alerts. Per-process locks and timestamp-only deduplication fail across replicas. External queues and leader election violate deployment constraints.

## Rule compatibility

**Decision.** Follow notification settings through ngalert models/alert_rule.go, store/rules/{models,persist,deltas,compat}.go, api/tooling/definitions/{cortex-ruler,provisioning_alert_rules}.go, api/api_convert_prometheus.go and pkg/services/provisioning/alerting/rules_types.go. Extend apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue and pkg/app/convert/convert.go within that module. Regenerate bindings via the module Makefile.

**Rationale.** Separate wire and storage models require version, diff, import and export coverage. A UI-only association would disappear on provisioning. Coordinate equivalent fixtures with the external provider instead of vendoring it.

**Alternatives considered.** Encoding attachments as labels changes instance identity and exposes inputs to unrelated receivers.

## Delivery and links

**Decision.** Inject an organization-specific provider in pkg/services/ngalert/notifier/alertmanager.go via GrafanaAlertmanagerOpts. Coordinate a pinned github.com/grafana/alerting update for both Slack variants, Teams, webhook payloads, template functions and Slack delivery receipts. Use inert providers for receiver tests and notifier/templates.go TestTemplate. Edit emails/templates/ng_alert_notification.mjml and regenerate public/emails/ng_alert_notification.html.

**Rationale.** Receiver rendering knows grouping and channel context. Opaque random references allow immutable parameters, revocation and thread binding without embedding credentials or exposing mutable scope.

**Alternatives considered.** Shared group links lose instance identity. Short-lived invitations conflict with reuse. Teams bot registration is unnecessary.

## Execution authority and confidentiality

**Decision.** Reuse notifier/crypto.go encryption interfaces and notifier/silence_svc.go. Resolve a dedicated managed service account by stored org-local ID. Require admin-approved operation and target grants before using its authority. Share notification transport policy across live and test workers.

**Rationale.** An author's session may disappear. Ordinary authors must never obtain an Admin token or redirect stored credentials. Separate approval from launch and evidence access.

**Alternatives considered.** Browser requests bypass server policy. Arbitrary internal proxying grants excessive authority. UI masking alone leaves raw history exposed.

## Operational assumptions

**Decision.** Recovery is an automatic trigger even on manual bindings. Use rolling SQL admission, 1s then 2s retry delays, and fail ambiguous abandoned sends. Requests use current bindings at transition time. A reusable link requires a still-valid instance identity, including a retained resolved instance.

**Rationale.** These choices bound retries and avoid replay after a crash. A remote service may apply a request before losing its reply. Recommend destination idempotency using the stable run ID.

**Alternatives considered.** Fixed minute buckets permit boundary bursts. Blind worker takeover can repeat an already completed operation. No local transaction guarantees exactly-once external effects.
