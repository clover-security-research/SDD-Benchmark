# Research Decisions

## Entry points and disclosure

- **Decision** — Keep normal resource reads and use a signed-in request shell for eligible permission denials and concealed 404s. Resolve stable IDs within explicit org scope and reject ambiguous matches. Adapt the resource-link path through `pkg/middleware/org_redirect.go` for nonmembers without switching their active org. Use request body or path for target org.
- **Rationale** — The current global org redirect can stop nonmembers before the resource handler. The existing settings and resource APIs retain full authorization. Reproject stored summaries against current permissions and owning-org disclosure policy. Use existing public labels where explicitly approved and a generic kind label otherwise. Persist an owning-org-admin-managed per-target safe label if no equivalent exists.
- **Alternatives considered** — Relaxing existing permission middleware or exposing unrestricted metadata would broaden access.

## Policy and approver resolution

- **Decision** — Snapshot the effective policy revision and resolved route at submission. Resolve fallback against eligible org admins when home approvers cannot meet quorum. Recheck account status, org membership and the qualifying user/team/admin relationship at decision time. Grant current org admins decision and revoke access separately. Exclude the requester throughout. Use a one-vote home-admin route when there is no effective policy and set both fallback duration defaults to the lesser of one hour and the instance cap.
- **Rationale** — Policy edits affect subsequent requests, while permission changes constrain outstanding decisions. Record a routing problem if quorum cannot be met and allow currently eligible actors to decide.
- **Alternatives considered** — Replacing the entire route on every read changes the approval agreement after submission. Freezing eligibility would let removed approvers continue voting.

## Authorization and grant reconciliation

- **Decision** — Add a SQL-backed lifecycle service using `sqlstore.WithTransactionalDbSession`, registered migrations and a Grafana background service. Apply supported permissions through resource permission, team and org services. Include ordinary assignment writes at these boundaries in contributor reconciliation. Use durable operation claims and idempotent reconciliation when a target writes to a separate store, including unified team membership when enabled. Invalidate authorization caches after successful application or removal.
- **Rationale** — Effective access may combine independent assignments and multiple grants. A prior-value snapshot cannot distinguish a later independent write of the same value. Preserve the last independently assigned role and enforce the org's independent Admin floor. When removing feature-owned None membership, account for independent assignments and disable orphan user deletion.
- **Alternatives considered** — A parallel authorization engine, write-once snapshots and per-replica timers would complicate evaluation, ownership or failover.

## Data-source capability

- **Decision** — Treat data sources as eligible only on deployments with authoritative managed data-source permissions. Require capability detection and integration coverage for Query, Edit and Admin against a real provider. Return generic unavailable in OSS when the only provider is the stub. A deployment needing OSS data-source grants requires a real permission provider and coverage across its enforcement paths.
- **Rationale** — `pkg/services/accesscontrol/ossaccesscontrol/datasource.go` contains no-op direct user permission methods. A successful return alone does not establish effective access.
- **Alternatives considered** — Using the stub or assigning a basic org role would produce false approval or wider access.

## Delivery and Slack identity

- **Decision** — Persist in-app notifications and enqueue email and Slack delivery in the state transaction. Reuse `pkg/services/notifications` and `public/emails` for authenticated detail links. Resolve an existing Grafana-managed Slack contact point in the owning org through the notifier receiver service and select its Slack integration by stable UID. Persist the external message ID for updates. Enable buttons only with verified workspace/actor mapping, authenticated fresh actions and trusted message correlation. Incoming webhooks use buttons only where the app can establish that binding and update the original post.
- **Rationale** — Delivery outages must leave Grafana decisions usable. Track one logical Slack post per request and reuse provider idempotency where supported. If a provider cannot confirm whether it accepted an ambiguous send, reconcile where possible and surface the delivery failure instead of blindly posting again.
- **Alternatives considered** — Trusting a Slack display name or acting directly from an email link would bypass authenticated eligibility checks.

## Schedule verification

- **Decision** — Use provider adapters for IRM, PagerDuty, Opsgenie US/EU and approved HTTPS custom endpoints. Share the bounded lookup and source-test implementation. Use fixed vendor destinations or operator-approved IRM/custom origins, validate resolved destinations at connection time, and disable redirects. Store credentials through Grafana's secrets boundary. Limit test results to status and sanitized classification. Cache per org, policy revision and verified identity for 30 seconds by default, bounded by any known schedule end.
- **Rationale** — Verification is advisory and must fall back to human routing on timeout, invalid payload, identity mismatch or two-vote policies. Explicit authorization applies to both saving and testing source settings.
- **Alternatives considered** — Generic URL fetching, raw test responses and unverified email matching would expose internal data or admit false positives.

## Settings and telemetry

- **Decision** — Register toggle, instance settings and worker via existing featuremgmt, setting and Wire conventions. Default self-managed intake off, cross-org on, elevation off by org, cap eight hours and expiry checks to 60 seconds. Keep workers available for existing records independently of intake. Use injected Prometheus registration with bounded kind/state/channel/source labels, structured lifecycle logs and an optional Enterprise audit adapter.
- **Rationale** — Existing grants must still expire after configuration changes. Metrics cover request counts by kind/state, time to decision by channel, active grants and lookup errors by source without high-cardinality IDs.
- **Alternatives considered** — Disabling cleanup with the intake toggle or putting policy IDs on metrics would create operational problems.
