# Contract: Collector registration (Go)

**Feature**: [../spec.md](../spec.md) (FR-010 to FR-013) | **Research**: [../research.md](../research.md) (R4)

Package `github.com/grafana/grafana/pkg/services/supportbundles`. Collectors are registered by services in this repository and by Grafana Enterprise through `supportbundles.Service.RegisterSupportItemCollector`. This interface must stay source-compatible: code that registers a collector today compiles and behaves as before.

## Types

```go
type CollectorScope string

const (
    CollectorScopeInstance CollectorScope = "instance"
    CollectorScopeOrg      CollectorScope = "org"
)

type ItemKind string // "text", "log", "json", "connectivity-record", "connectivity-summary"

type SupportItem struct {
    Filename  string
    FileBytes []byte
    Kind      ItemKind // empty is derived from the file extension: .json → json, .log → log, otherwise text
}

type OrgCollectRequest struct {
    OrgID     int64
    BundleUID string
    // Requester has permissions in OrgID only. Collectors must use it for every service call.
    Requester identity.Requester
    Options   CollectOptions
}

type CollectOptions struct {
    DatasourceUIDs []string // already verified to belong to OrgID
    Endpoints      []string // already validated; at most the configured limit
}

type CollectorFunc    func(context.Context) (*SupportItem, error)
type OrgCollectorFunc func(context.Context, OrgCollectRequest) ([]SupportItem, error)

type Collector struct {
    UID               string
    DisplayName       string
    Description       string
    IncludedByDefault bool
    Default           bool
    Fn                CollectorFunc
    EnabledFn         func() bool

    // Scope says what the output describes. Empty means instance.
    Scope CollectorScope `json:"scope"`
    // OrgFn produces the output for one org. A collector without it is never used in an org-scoped bundle.
    OrgFn OrgCollectorFunc `json:"-"`
}
```

## Rules the service applies

| Situation | Behaviour |
|-----------|-----------|
| `Scope` empty | Treated as `instance` |
| `Scope == org` and `OrgFn == nil` | Registered as `instance`; a warning is logged once at registration |
| Org-scoped bundle | Only collectors with effective scope `org` are accepted. `OrgFn` is called with the bundle's org. `Fn` is never called |
| Instance-wide bundle | `Fn` is called if set. For a collector with only `OrgFn`, it is called with the creator's current org |
| `IncludedByDefault == true` and effective scope `instance` | Included in instance-wide bundles only; left out of org-scoped bundles and recorded under `skippedCollectors` |
| Collector returns an error or panics | Logged; the bundle continues without that collector's files, as today |
| Returned `Filename` | Must be a relative path of `[A-Za-z0-9._/-]`, no `..` segment, at most 200 characters; otherwise the item is dropped and listed as omitted |

The service checks scope twice: when the bundle is requested, where a disallowed collector refuses the request, and in the build loop, where it is skipped. The second check exists so that a path that creates bundles without going through request validation (the recipe runner, future callers) cannot widen an org bundle.

## Obligations of an org-scope collector

1. Use `req.OrgID` and `req.Requester` for every read. Do not construct an identity with global permissions and do not query with org `0`.
2. Return nothing that describes another org, including counts and names.
3. Return only data an org Admin of that org may already see.
4. Do not write secrets; the service redacts every file afterwards, but that is a second line, not a licence.

Each org-scope collector needs an isolation test with two orgs asserting that the output for org A does not change when org B's data changes.

## Collectors in this release

| UID | Scope | Always | Default | Files |
|-----|-------|--------|---------|-------|
| `basic` | org | yes | yes | `basic.json` (gains `replica`) |
| `server-log` | org | yes | yes | `server.log` |
| `connectivity` | org | no | yes on the org page, no on the server admin page | `connectivity/summary.json`, `connectivity/datasource-<uid>.json`, `connectivity/endpoints.json` |
| all others | instance | no | unchanged | unchanged |
