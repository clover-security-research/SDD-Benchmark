# Phase 0 research

## Evaluation and coordination

**Decision** Observe managed instance results in `pkg/services/ngalert/state/manager.go` at ProcessEvalResults before notification filtering. Feed equivalent results from alternate evaluation paths through the same observer. Use transactional SQL uniqueness and conditional updates for episodes, votes, dispatch and admission.

**Rationale** All replicas can observe the same tick. A persisted cursor survives restarts and notification suppression. The run row doubles as durable work.

**Alternatives considered** Notification callbacks miss muted instances. Local caches and replica-local token buckets multiply work. A broker or elected scheduler adds infrastructure.

## Rule representation

**Decision** Follow NotificationSettings through ngalert models, version snapshots, store, ruler and provisioning DTOs, file conversions and both rules app CUE versions. Use an optional list with presence tracking.

**Rationale** Older clients omit unknown fields. Keeping attachments with each rule version supports export and rollback.

**Alternatives considered** A separate mutable mapping drifts from rule history. Encoding settings in labels changes instance identity.

## Delivery and consent

**Decision** Extend the pinned github.com/grafana/alerting module through a coordinated release. Inject an organization-bound link builder through GrafanaAlertmanagerOpts in `notifier/alertmanager.go`. Reuse contact point encryption in `notifier/crypto.go` and notification HTTP client policies. Use a dedicated service account and server-side scoped dispatch for built-ins.

**Rationale** Channel renderers and template functions must agree on instance context. The sender client talks to Alertmanager itself. Signed opaque references allow revocation and hide instructions from logs.

**Alternatives considered** Client-built links cannot authorize anonymous confirmations. Broadly forwarding Admin credentials to arbitrary paths or redirects would expose privileged access. Author tokens break when authors leave.

## Product defaults and dependencies

**Decision** Use string, boolean and finite number inputs, zero for unprotected actions, UTC database time for deadlines and sliding windows, and configured organization contact points selected for approval notices. Require an approval destination for protected policies. Send authenticated review links to the configured audience and check eligibility on access. Keep retained records independent of deleted targets.

**Rationale** These choices resolve unspecified types, routing and clock ownership. Contact points can reach groups without storing chat identities as voters.

**Alternatives considered** Counting chat identities duplicates voters. A fixed minute bucket permits bursts across boundaries. Provider and notification module releases require separate upstream changes, with local contract fixtures before rollout.
