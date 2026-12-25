# Contract: Configuration, internal interfaces, metrics

## Configuration

```ini
[feature_toggles]
accessRequests = false

[access_requests]
# Both this and the accessRequests toggle must be on.
enabled = false
# Longest grant any policy may allow. Values above 24h are refused at startup.
max_duration = 8h
# How often expired grants are ended. Between 10s and 60s.
sweep_interval = 30s
# Allow requests for orgs the user isn't a member of.
allow_cross_org = true
# How long a successful on-call answer is reused. 0 turns reuse off. At most 5m.
oncall_cache_ttl = 30s
# Space-separated destinations for custom on-call endpoints, for example
# https://rota.example.com:443/oncall/. Empty means none.
oncall_allowed_destinations =
# Signing secret of the Slack app whose tokens are used by contact points without their own.
slack_app_signing_secret =
```

Invalid values stop startup with a clear message. `slack_app_signing_secret` is redacted in the settings API like other secrets.

## Internal Go interfaces

`pkg/services/accesscontrol/grants` has only types, SQL fragments, context helpers and these interfaces, so low-level packages can import it. The implementation is in `grants/grantsimpl`.

```go
// Applier changes only overlay rows. Apply is idempotent per grant UID.
type Applier interface {
	Apply(ctx context.Context, grant Grant, access Access) error
	// AddDerived ties further access to an active grant (tasks.md D1).
	AddDerived(ctx context.Context, grantUID string, access Access) error
	Extend(ctx context.Context, grantUID string, endsAt time.Time) error
	End(ctx context.Context, grantUID string, reason EndReason) error
}

// StandingEvaluator answers from permanent access only and never uses caches.
type StandingEvaluator interface {
	Evaluate(ctx context.Context, orgID, userID int64, e accesscontrol.Evaluator) (bool, error)
	IsOrgAdmin(ctx context.Context, orgID, userID int64) (bool, error)
	UsersWith(ctx context.Context, orgID int64, action string, scopes []string) ([]int64, error)
}

// Guard decides how a person may give access to others.
type Guard interface {
	// Authority returns standing, a grant to tie the change to, or an error if refused.
	Authority(ctx context.Context, actor identity.Requester, e accesscontrol.Evaluator) (Authority, error)
}

// Epochs versions an org's access for cache keys.
type Epochs interface {
	Load(ctx context.Context, orgID int64) (int64, error)
	Bump(ctx context.Context, orgID int64) error // must run in the caller's transaction
	HasUnfinished(ctx context.Context) (bool, error)
}
```

Services don't call `Guard` and `Applier` themselves. They use `grants.Delegator`, which finds the authority of a change (`Authority`, `AuthorityInOrg`, `AuthorityOf`), ties what was added to it (`Derive`), and checks that a grant is still active (`EnsureActive`).

`Guard` returns an error, never standing, when it can't evaluate. Calls with no human or token actor (provisioning, provider sync, startup) are standing.

```go
// oncall.Source; any error means unknown.
type Source interface {
	IsOnCall(ctx context.Context, req Lookup) (bool, error)
}

type AuditRecorder interface {
	Record(ctx context.Context, event AuditEvent)
}
```

## Metrics

Registered once by the service with the injected registerer, following `contribute/backend/instrumentation.md`. No org, user or resource labels.

| Name | Type | Labels |
|---|---|---|
| `grafana_access_requests_transitions_total` | counter | `kind`, `state` |
| `grafana_access_requests_pending` | gauge | `kind` |
| `grafana_access_requests_decision_duration_seconds` | histogram | `channel`, `outcome` |
| `grafana_access_grants_active` | gauge | `kind` |
| `grafana_access_grants_end_delay_seconds` | histogram | |
| `grafana_access_grants_end_failures_total` | counter | `kind` |
| `grafana_access_grants_overdue` | gauge | |
| `grafana_access_requests_oncall_lookups_total` | counter | `source`, `result` |
| `grafana_access_requests_oncall_lookup_duration_seconds` | histogram | `source` |
| `grafana_access_requests_slack_rejections_total` | counter | `reason` |
| `grafana_access_requests_delivery_failures_total` | counter | `channel` |

Gauges are set by whichever server holds the sweep lock; the others report 0, so dashboards use `max`. `grafana_access_grants_overdue > 0` for five minutes is the suggested alert.

## Frontend routes

| Path | Page |
|---|---|
| `/access-requests` | Inbox and own requests |
| `/access-requests/new?kind=&uid=&org=&dashboard=` | Request page |
| `/access-requests/r/:uid` | One request |
| `/admin/access-requests` | Org settings and default policy |

The org is `org`, not `orgId`, because Grafana switches the current org for every page with `orgId`, and a requester may not be a member. `dashboard` is the origin of an elevation request.

`accessRequests` in the frontend settings also has `available`, which is true when the instance supports and enables the feature, whatever the org has chosen. The *Administration* page and the Slack help use it.
