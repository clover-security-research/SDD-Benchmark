# Contract: Go interfaces for other services

These are the in-process contracts that other Grafana services (and Grafana Enterprise) depend on.

## `pkg/services/supportbundles` (collector registration)

```go
type CollectorScope string

const (
    CollectorScopeInstance CollectorScope = "instance" // zero value "" is treated as instance
    CollectorScopeOrg      CollectorScope = "org"
)

type Collector struct {
    UID, DisplayName, Description string
    IncludedByDefault bool          // always included
    Default           bool          // preselected
    Scope             CollectorScope // NEW
    OrgSafe           bool           // NEW: always-included instance collector with an org-safe branch
    Fn                CollectorFunc  // unchanged: func(context.Context) (*SupportItem, error)
    EnabledFn         func() bool
}

type SupportItem struct {
    Filename  string
    FileBytes []byte
    Files     []SupportFile // NEW, optional: several files from one collector
}

type Collection struct {          // NEW
    BundleUID    string
    Scope        CollectorScope
    OrgID        int64            // 0 for instance
    Connectivity *ConnectivityRequest
}

func CollectionFromContext(ctx context.Context) Collection // NEW
```

Compatibility guarantees:

- Existing `RegisterSupportItemCollector` calls compile and behave unchanged.
- Collectors that do not set `Scope` are instance-only.
- `Fn` always receives a context that carries a `Collection`. Org-scoped collectors **must** filter by `OrgID` when
  `Scope == org`.

## `pkg/infra/log` (separate Go module)

```go
// EnableRecentLinesBuffer turns on the in-memory recent-lines sink with the given capacity.
// Calling it again resizes the buffer (keeping the newest lines).
func EnableRecentLinesBuffer(capacity int)

// RecentLines returns a copy of the buffered records, oldest first.
func RecentLines() []Record

type Record struct {
    Time    time.Time
    Level   string
    Logger  string
    KeyVals []KeyVal // values already formatted as strings
}

// SetLevelOverrides replaces the set of runtime per-logger level overrides.
// Precedence: override > [log] filters > mode level. Passing an empty map restores the configured levels.
func SetLevelOverrides(overrides map[string]string) error

// LevelOverrides returns the overrides currently applied in this process.
func LevelOverrides() map[string]string
```

Both functions are safe for concurrent use. Neither changes behaviour when it is not called (toggle off).

## `pkg/infra/httpclient/httpclientprovider`

```go
// SupportRecorderMiddleware records outgoing exchanges into the recorder found in the request context
// (connectivity.RecorderFromContext). Without a recorder it passes requests through unchanged.
func SupportRecorderMiddleware() sdkhttpclient.Middleware
```

It is appended **last** to the middleware list in `NewForConfig`, after authentication and SigV4, so it sees the final
request.
