# Contract: Collector interface (Go)

**Feature**: `001-support-center` | Package: `github.com/grafana/grafana/pkg/services/supportbundles`

Other services register collectors through `supportbundles.Service.RegisterSupportItemCollector`. These include userimpl, folderimpl, ldap, social, usagestats and Grafana Enterprise. This contract is **additive**: existing registrations compile and behave unchanged, and are treated as instance-scoped.

```go
type CollectorScope string

const (
    CollectorScopeOrg      CollectorScope = "org"
    CollectorScopeInstance CollectorScope = "instance"
)

// CollectorParams describes the bundle a collector is running for.
type CollectorParams struct {
    BundleUID   string
    Scope       CollectorScope // scope of the *bundle*, not the collector
    OrgID       int64          // 0 when Scope == CollectorScopeInstance
    Datasources []string       // connectivity: selected data source UIDs (empty = all in OrgID)
    Endpoints   []string       // connectivity: additional endpoints
    Requester   identity.Requester // creator (or recipe applier); may be nil for legacy paths
}

type SupportFile struct {
    Filename  string // path relative to /bundle/, forward slashes, no ".."
    FileBytes []byte
}

type SupportItem struct {
    Filename  string        // existing (single-file collectors)
    FileBytes []byte        // existing
    Files     []SupportFile // NEW: multi-file collectors; takes precedence when non-empty
}

type Collector struct {
    UID               string         `json:"uid"`
    DisplayName       string         `json:"displayName"`
    Description       string         `json:"description"`
    Scope             CollectorScope `json:"scope"` // NEW; "" ⇒ instance
    IncludedByDefault bool           `json:"includedByDefault"`
    Default           bool           `json:"default"`
    Fn                CollectorFunc  `json:"-"` // existing
    ScopedFn          func(context.Context, CollectorParams) (*SupportItem, error) `json:"-"` // NEW; preferred
    EnabledFn         func() bool    `json:"-"`
}

func (c Collector) EffectiveScope() CollectorScope // "" ⇒ CollectorScopeInstance
```

## Obligations

1. **Org-scoped collectors** (`Scope == org`) MUST implement `ScopedFn`. When `params.Scope == org` they MUST return only data belonging to `params.OrgID`. When `params.Scope == instance` their output MUST equal what `Fn` produced before this feature (FR-006).
2. **Always-included instance collectors** (`basic`, `server-log`) run in org bundles too. They MUST NOT return per-org data for other orgs when `params.Scope == org` (FR-007, FR-018).
3. Collectors MUST NOT perform redaction-sensitive shortcuts. The bundler applies the redaction pipeline to every file, but collectors producing HAR MUST use `harcapture`, so header-level redaction happens with full context, including the data source's secure header names.
4. A returned error or a panic is caught. The bundler writes `errors/<uid>.txt` and continues.
5. Collectors MUST respect `ctx` cancellation. The bundle deadline is 20 min overall, and the connectivity collector has its own 40 s budget.

## Registry additions (`bundleregistry.Service`)

```go
func (s *Service) Collectors() map[string]supportbundles.Collector                  // existing
func (s *Service) CollectorsForScope(scope supportbundles.CollectorScope) []supportbundles.Collector // NEW: org ⇒ org-scoped + IncludedByDefault; instance ⇒ all; sorted by UID
```

## Service-level validation (used by UI, API and recipes)

```go
// ValidateCollectors returns ErrCollectorNotAllowed (wrapped with the offending UID)
// if scope == org and any requested UID resolves to an instance-scoped, non-always-included collector.
func ValidateCollectors(reg *bundleregistry.Service, scope CollectorScope, uids []string) error
```
