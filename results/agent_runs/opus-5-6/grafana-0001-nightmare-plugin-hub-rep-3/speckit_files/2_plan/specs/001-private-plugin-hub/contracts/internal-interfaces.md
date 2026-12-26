# Contract: Internal Go Interfaces

These are the points where Hub meets existing code. Names may change slightly during implementation; responsibilities should not.

## In `pkg/plugins` (separate Go module, must not import Hub)

```go
type InstallOperation string // install, update, remove
type InstallInitiator string // user, auto-update, preinstall, migration

type InstallRequest struct {
	PluginID  string
	Operation InstallOperation
	Initiator InstallInitiator
}

// InstallGuard decides whether a plugin may be changed outside Plugin Hub.
type InstallGuard interface {
	Check(ctx context.Context, req InstallRequest) error
}
```

- `manager.PluginInstaller` calls `Check` at the start of `Add`, including for dependencies, and of `Remove`.
- `AddOpts` gains an initiator. An unset value means `user`, the most restrictive.
- `NoopInstallGuard` is provided for tests and the CLI.
- If the guard cannot read its state, it returns an error and the change is refused.

`manager/signature` exports what the Hub verifier reuses: manifest parsing, signature verification against a **given** key, and root URL matching. The behaviour of `Calculate` does not change.

## In `pluginhub`

```go
// AccountResolver returns the account from server-side context.
type AccountResolver interface {
	Account(ctx context.Context) (AccountID, error)
}

// Availability combines the feature toggle and the license.
type Availability interface {
	Enabled(ctx context.Context) bool
}

// HubClient is how a stack reaches its hub: in process, or over the stack API.
type HubClient interface {
	Sync(ctx context.Context, req SyncRequest) (SyncResponse, error)
	Catalog(ctx context.Context, q CatalogQuery) (CatalogPage, error)
	Entry(ctx context.Context, uid string) (ApprovedEntry, error)
	Artifact(ctx context.Context, req ArtifactRequest) (io.ReadCloser, error)
	Asset(ctx context.Context, entryUID, sha256 string) (io.ReadCloser, error)
	TemplateCredentials(ctx context.Context, entryUID, installID string) (TemplateCredentials, error)
	ReportResult(ctx context.Context, r InstallResult) error
}

// Verifier is the only implementation of FR-018 to FR-024.
type Verifier interface {
	Verify(ctx context.Context, fs plugins.FS, expect Expectation) (VerifiedPlugin, error)
}
```

- `AccountID` is a distinct type and the first argument of every hub store method after `ctx`.
- `TemplateCredentials` implements `String`, `GoString`, `LogValue` and `MarshalJSON` so that printing or encoding it never reveals a value. The stack API encodes it through one explicit wire type.
- `Expectation` holds origin, ID, version, approval time, keyring and, except at submission, the stack's root URL.

## Changes to existing wiring

| Location | Change |
|---|---|
| `pluginsources.Service.List` | Returns `HubSource` after core and before external sources, so an adopted plugin wins over the older copy |
| `pluginsintegration.WireSet` | `plugins.SignatureCalculator` binds to the dispatching calculator; adds the guard, agent and services |
| `manager.ProvideInstaller` | Takes `plugins.InstallGuard` |
| `pluginchecker.Service.IsUpdatable` | `false` for Hub-managed plugins |
| `updatemanager.PluginsService` | Leaves Hub-managed plugins out of the version check |
| `plugininstaller.Service` | Skips plugins that the guard refuses |
| Advisor plugin checks | Leave Hub-managed private plugins out of grafana.com lookups |
| `backgroundsvcs` | Runs the stack agent |
| `secrets/migrator` | Rotates `plugin_hub_template` and `plugin_hub_source` |
| Enterprise wire sets | Separate repository. Must compile with the changed `ProvideInstaller` and register the `pluginhub` license feature |
