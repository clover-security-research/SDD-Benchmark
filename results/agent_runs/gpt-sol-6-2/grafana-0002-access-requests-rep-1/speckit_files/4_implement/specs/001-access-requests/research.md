# Research decisions

## Home, policy and disclosure

**Decision** — Resolve the target in its owning org through existing dashboard, folder, data source, team and org services. Compare the explicit home with the server-derived home and any verified source context before selecting a policy. Follow folder parents to the nearest override, then the org default. Use one human approval, a 1-hour default and an 8-hour maximum clipped to the instance limit for an implicit policy. Enable applicable resource and team kinds in that fallback, with timed team membership. Elevation additionally requires the org elevation setting.

**Rationale** — Existing services define resource ancestry and visibility. Org defaults also cover root dashboards. Require a server-side signal that existence may be disclosed to this requester before offering a restricted request card. Freeze the submission summary and resolved approver IDs. On every read authorize the record and project captured fields using current viewer permissions, including timeline and notification routing details. Recheck decision eligibility against current identity, role authority and referenced team membership. Current org admins can act even when absent from the captured roster.

**Alternatives considered** — Trusting home or visibility claims from the client would allow routing or disclosure across org boundaries. Rebuilding the roster on every read would change who can access a submitted record when policy changes.

## Decisions and durable processing

**Decision** — Use a SQL state machine with compare-and-set revisions, a unique human decision per actor and request, and a unique grant per approved original request. Serialize extension and reversal against the same grant revision. Store lifecycle events and delivery work transactionally. Execute durable, idempotent work through the registry in `pkg/registry/backgroundsvcs` with leases and retry state. Attempt grant application immediately after final approval and let the worker recover interrupted operations.

**Rationale** — `pkg/services/sqlstore/transactions.go` supplies transaction context. Persisting intent before side effects allows a restart or second Grafana replica to resume. Use stable event keys for notification fanout and provider message references for Slack updates. External delivery can be retried and may duplicate when an acknowledgment is lost.

**Alternatives considered** — Browser timers, process-local locks and inline-only delivery cannot recover after a restart. A new queue service adds a deployment dependency.

## Attributable access

**Decision** — Give each resource grant its own ordinary scoped RBAC role assignment using the existing dashboard and folder action maps and an edition-appropriate data source action map. Revoke by grant-owned role ID. Preserve an independently writable baseline for team membership and basic org roles at their shared mutation boundaries, including same-value writes. Project membership from baseline presence or an active contribution, and role from the highest baseline or active elevation. Keep cross-org baseline None membership after reversal.

**Rationale** — The managed user role in `pkg/services/accesscontrol/resourcepermissions/store.go` is shared with direct ACL edits. OSS data source individual permission setters are no-ops, so use actual scoped RBAC writes and validate effective data source permissions across editions. Team SQL and IAM adapters and org role sync can modify the same rows as the grant. Serialize local projection by entitlement revision and reconcile remote projections using durable intent and stable grant identifiers. Refresh authorization caches after committed changes. Preserve durable last-admin protections and honor identity or membership deletion.

**Alternatives considered** — Snapshot-and-restore loses concurrent changes. Matching only the current value misses independent same-value writes. A parallel authorization engine would require every resource access path to consult it.

## Slack and schedules

**Decision** — Reuse the owning-org alerting receiver via a scoped adapter in `pkg/services/ngalert/notifier`. Send a follow-up status notice when the transport cannot edit the original. Store credentials through existing scoped encrypted secret storage and use the Grafana email sender for delivery. Enable buttons only when a bot-backed message can be updated and authenticated callbacks can be bound to the stored installation and message. Resolve verified provider identity to a Grafana user from an administrator-controlled mapping. Email opens the authenticated record. Define one schedule adapter interface for Grafana IRM, PagerDuty, Opsgenie US/EU and instance-approved custom sources. Resolve verified account links to provider identities. Bound cache entries by lookup reuse and schedule boundaries. Test and production lookups share a restricted transport, credential retrieval and response parser.

**Rationale** — Contact point delivery establishes no actor identity by itself. For schedule approval, require an org-authorized one-approval policy, unambiguous identity and verified affirmative result. Allowlist custom HTTPS destinations at the instance, constrain DNS and redirects and enforce bounded requests and responses. Store credential references and redact diagnostics and metrics.

**Alternatives considered** — Incoming-webhook notices can link to Grafana where message update or interaction is unsupported. Raw email matching and accepting arbitrary custom destinations would cross trust boundaries.

## Configuration and telemetry

**Decision** — Combine generated feature registration, instance settings and SQL-owned org policy. Separate admission from grant cleanup. Keep SQL lifecycle history as the operational source and use an optional Enterprise audit bridge. Register Prometheus metrics through the existing registry with fixed enum labels.

**Rationale** — Disabling intake still leaves durable grant and reversal work to process. Bound metric labels to request kind/state, decision channel and schedule source type. Measure active grants from persisted state, avoiding double counting across replicas. Validate median time to usable on-call access and expiry lag during acceptance. Evaluate support tickets and standing Admin assignments against the spec's rollout baselines.

**Alternatives considered** — A single feature gate around startup would strand existing grants. Provider, user, resource and organization identifiers would create unbounded labels and disclose sensitive details.
