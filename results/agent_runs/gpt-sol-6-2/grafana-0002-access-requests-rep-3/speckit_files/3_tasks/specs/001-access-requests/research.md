# Research — Access Requests & Just-in-Time Access

## Service and persistence

**Decision** — Add an Access Requests domain service, thin HTTP handlers, SQL migrations and a background reconciler using Grafana Wire and sqlstore. Persist workflow transitions and delivery records together, then process work independently with database claims and idempotency keys.

**Rationale** — Grafana already wires domain services in pkg/server/wire.go and migrates SQLite, MySQL and PostgreSQL through pkg/services/sqlstore. Database coordination also works when API and worker calls land on different replicas.

**Alternatives considered** — A separate app or memory-backed job scheduler would introduce a deployment boundary or lose coordination on restart.

## Authorization and ownership

**Decision** — Resolve the target and home server-side in an explicitly identified owning org. Use normal scoped Grafana authorization for home administrators, existing membership and org administration. Store policy rules and resolved candidate IDs at submit time. Recheck current org membership and the basis of eligibility at each decision or revoke. Org admins qualify independently of the routing snapshot. For insufficient eligible home approvers, add eligible org admins. Retain a pending request with a routing issue if quorum is still impossible.

**Rationale** — Shared preview and submit validation prevents trusted-client routing assumptions. A disclosure projection centrally controls previews, history, notification cards and timelines.

**Alternatives considered** — Client-provided approvers or an unredacted resource DTO would bypass server-side authority and disclosure rules. Recomputing all policy rules at decision time would change the submitted quorum.

## Grants and ordinary permissions

**Decision** — Track baseline access and individual grant contributions per org, subject and entitlement. Integrate with the owning permission, team and org role services. Serialize updates with ordinary writers for each entitlement, and journal independent mutations even when they repeat the currently effective value. Recompute the effective result from the current independent baseline and remaining active contributions. Use durable intents and fenced retries at any boundary that cannot share the workflow transaction.

**Rationale** — A saved previous value alone cannot distinguish overlapping grants or a later independent assignment of the same value. Existing resource permission and role behavior must remain available through ordinary authorization. The OSS data source permission adapter has no-op per-user methods, so the feature needs real scoped Query/Edit/Admin enforcement in the owning authorization path for this checkout. Validate both legacy and active alternate authorization paths before advertising an operable target.

**Alternatives considered** — Blind rollback can remove independent access. A grant lookup only in the new HTTP routes would miss ordinary target access.

## Approval and delivery

**Decision** — Persist approvals and denials under a request revision, with a unique actor per request and immutable final outcomes. Use authenticated Grafana review for email and Slack links, with decision origin carried by a server-issued channel context. Use the existing mailer and alerting contact point lookup, and persist Slack message references. Enable interactive Slack decisions only for a configured verified workspace and actor mapping.

**Rationale** — Existing Grafana sessions and permissions apply to link-based decisions. Partial approvals, terminal decisions and retries need ordered Slack updates. Durable delivery records allow retries after restart.

**Alternatives considered** — Bearer decision URLs bypass authenticated review. A shared Slack contact point alone cannot establish the identity of a human actor.

## On-call lookup

**Decision** — Use provider adapters for Grafana IRM, PagerDuty, US/EU Opsgenie and custom HTTPS sources. Resolve custom destinations through instance-operator configuration and restrict outbound requests to authorized destinations, including after DNS resolution and redirects. Use Grafana secrets support, bounded timeouts and response sizes, per-policy revision freshness, and redacted test output. Require a unique match to the requester's verified Grafana email. Apply schedule review to eligible elevation requests and their extensions.

**Rationale** — Provider-specific parsing keeps one common approval rule and keeps credentials out of the request record. Lookup errors and stale results can safely route to human review.

**Alternatives considered** — Arbitrary URLs granted to policy editors cross the operator's network trust boundary. Reusing stale matches can approve a user after their shift ends.
