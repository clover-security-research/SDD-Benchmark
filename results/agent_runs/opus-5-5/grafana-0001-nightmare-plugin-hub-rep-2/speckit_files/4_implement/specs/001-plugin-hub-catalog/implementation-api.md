# Plugin Hub — implementation contract between packages

This file records the Go API that the Plugin Hub packages expose to each other. It was written
during `/speckit-implement` so the packages could be built in parallel. If you change an exported
signature listed here, update this file and every caller.

Root import prefix: `github.com/grafana/grafana/pkg/services/pluginsintegration/pluginhub` (written
`ph/` below). Generated API types: `v0alpha1 "github.com/grafana/grafana/apps/pluginhub/pkg/apis/pluginhub/v0alpha1"`.

## Already implemented (do not rewrite; extend only if needed)

- `ph` (package `pluginhub`): `Gate` (`ProvideGate`, `Enabled(ctx)`), `Reason` constants (closed set),
  `Error{Reason, Message, AllowedSources, CollisionKind, Missing, RetryAfter, Err}`,
  `NewError`, `WrapError`, `ReasonOf`, `AsError`, `ToAPIError`, `(*Error).Status()`, collision kinds
  `CollisionCore|CollisionPublic|CollisionOtherPublisher`.
- `ph/audit`: `Recorder`, `Event`, `Action*`, `Outcome*`, `Actor{UID, Login, Type}`, `ActorUser|ActorService`,
  `NewLogRecorder`, `ProvideRecorder`, `Nop`, `Fake` (`NewFake`, `Events`, `Find`, `Reset`).
- `ph/metrics`: `Metrics` (fields `EntriesSubmitted`, `EntriesDecisions`, `Installs`, `VerificationFailures`,
  `UpdateLag`, `ApprovalToInstall`, `Installations`, `InstallSlotsInUse`), `New(reg)`, `NewNop()`,
  `ProvideMetrics`, label constants.
- `ph/hubstore`: `AccountStore`, `StackStore`, `ClientStore` (`NewClientStore(resource.ClientGenerator)`),
  `Memory` (`NewMemory`, `Put*` seeders), `DefaultHubSettings`, `DefaultStackSettings`, `Sources([]ArtifactSource) []fetch.Source`,
  `Keys([]SigningKey) []hubverify.Key`, `EntryPhase`, `ErrNotFound`, `HubSettingsName`, `StackSettingsName`.
- `setting.PluginHubSettings` on `cfg.PluginHub` (`Mode`, `HubURL`, `InstallPath`, `ReconcileInterval`,
  `FetchTimeout`, `MaxArtifactSize`, `MaxExtractedSize`, `MaxFiles`, `FetchProxy`, `ConfigError`, `Valid()`).
- Type skeletons: `ph/fetch/api.go`, `ph/archive/api.go`, `ph/hubverify/api.go`.

## ph/fetch

```go
func New(cfg Config) *Fetcher
func NewFromSettings(s setting.PluginHubSettings) *Fetcher
// Fetch streams rawURL into w. Every rule of research R5 applies. Errors are *ph.Error with
// SourceNotAllowed (AllowedSources set) | DestinationForbidden | InsecureScheme | ArtifactTooLarge |
// SourceUnavailable | ChecksumMismatch.
func (f *Fetcher) Fetch(ctx context.Context, rawURL string, opts Options, w io.Writer) (Result, error)
// FetchToFile writes to path (0600) and removes the file on any failure.
func (f *Fetcher) FetchToFile(ctx context.Context, rawURL string, opts Options, path string) (Result, error)
// Check validates scheme + allowlist only (no network). Returns the matched source.
func (a Allowlist) Check(rawURL string) (*Source, error)
// AllowedHosts lists hosts for SourceNotAllowed responses.
func (a Allowlist) AllowedHosts() []string
// NormalizeHost lowercases, IDNA-encodes and makes the port explicit (defaultPort "443").
func NormalizeHost(hostport, defaultPort string) (string, error)
// ValidateSource normalizes a registration and rejects loopback/link-local IP literal hosts,
// bad wildcards and path prefixes not starting with "/". Used by ArtifactSource admission.
func ValidateSource(s Source) (Source, error)
// IsForbiddenIP reports loopback, link-local (incl. 169.254.169.254, fd00:ec2::254), RFC1918/ULA,
// CGNAT, unspecified, multicast and IPv4-mapped forms.
func IsForbiddenIP(ip net.IP) bool
// OfficialSources is the built-in grafana.com public source (only with Allowlist.AllowOfficial).
var OfficialSources []Source
```

## ph/archive

```go
// Extract pre-scans the zip at zipPath against limits, then extracts it with storage.FS into
// parentDir/dirName (dirName e.g. ".acme-ds.staging"). On any failure the target dir is removed.
// Errors: *ph.Error ArchiveLimitExceeded | UnsafeArchivePath.
func Extract(ctx context.Context, zipPath, parentDir, dirName string, limits Limits) (*storage.ExtractedPluginArchive, error)
```

## ph/hubverify

```go
func NewKeySet(keys []Key) *KeySet
// Entity returns the OpenPGP keyring for keyID if its state is allowed in mode; never removed keys.
func (k *KeySet) KeyRing(keyID string, mode Mode) (openpgp.EntityList, error) // UnknownOrInactiveKey
// MatchRootURL checks appURL against rootUrls (R10). Empty appURL is a configuration error.
func MatchRootURL(appURL string, rootURLs []string) error // RootURLMismatch
func NewVerifier(keys KeySource, appURL string) *Verifier
// Verify applies contracts/manifest-extension.md. External asset files must already be in dir at
// their manifest path: they are exempt from "unlisted file" and checked against their sha256.
func (v *Verifier) Verify(ctx context.Context, dir string, expect Expect, opts Options) (*Result, error)
```

`pkg/plugins/manager/signature` adds `ExternalAssets []ExternalAsset` to `PluginManifest` and exports
`ParseManifest(body []byte) (*PluginManifest, *clearsign.Block, error)` and
`VerifyWithKeyRing(block *clearsign.Block, keyring openpgp.KeyRing) error`.

## ph/testdata (fixtures; importable from tests)

```go
type Key struct { Entity *openpgp.Entity; KeyID string /* lowercase hex */; PublicArmored string; PrivateArmored string }
func GenerateKey(name string) (*Key, error)
type Kind string // KindSigned, KindTampered, KindExtraFile, KindMissingFile, KindUnsigned, KindWrongKey,
                 // KindGrafanaLevel, KindPrivateGlob, KindRootURLMismatch, KindZipSlip, KindSymlinkEscape,
                 // KindZipBomb, KindOversized
type Options struct {
    PluginID, Version, Type string // defaults "acme-sample-datasource", "1.0.0", "datasource"
    Backend bool                   // adds executable gpx_sample_linux_amd64 and backend:true
    RootURLs []string              // default ["http://localhost:3000/"]
    SignedByOrg string             // default "acme"
    ExternalAssets []hubverify.ExternalAsset
    Dependencies []Dependency      // {ID, Version}
    Permissions []Permission       // {Action, Scope}
    WrongKey *Key                  // signer for KindWrongKey
}
func DefaultOptions() Options
func BuildArchive(kind Kind, key *Key, opts Options) ([]byte, error)
func BuildPluginDir(dir string, kind Kind, key *Key, opts Options) error
func SignManifest(key *Key, plaintext []byte) (string, error)
```

## ph/source

```go
type StateEntry struct { PluginID, Version, State, EntryRef, KeyID, ManifestSHA256 string } // json camelCase
type State struct { Entries []StateEntry }
func ReadState(installPath string) (*State, error) // missing file → empty state
func WriteState(installPath string, s *State) error // atomic: temp + fsync + rename
func (s *State) Get(pluginID string) (StateEntry, bool); Upsert(StateEntry); Remove(pluginID string)
func ReadKeyring(installPath string) ([]hubverify.Key, error)
func WriteKeyring(installPath string, keys []hubverify.Key) error
type KeyringFile struct{ InstallPath string } // implements hubverify.KeySource
type Verifier interface { Verify(ctx, dir string, expect hubverify.Expect, opts hubverify.Options) (*hubverify.Result, error) }
func NewSource(installPath string, verifier Verifier, isRegistered func(ctx context.Context, pluginID string) bool) *Source
func ProvideSource(cfg *setting.Cfg, reg registry.Service) *Source // nil when install_path unset or config invalid
```

`pkg/plugins` gains `SignatureVerifyingSource` (ifaces.go) and
`(*manager.PluginInstaller).AddVerified(ctx, staged *storage.ExtractedPluginArchive, verify func(context.Context, *storage.ExtractedPluginArchive) error, src plugins.PluginSource) error`.

## ph/catalog (account plane domain logic)

```go
type Deps struct {
    Store     hubstore.AccountStore
    Fetcher   *fetch.Fetcher
    Limits    archive.Limits
    TempDir   string            // where submissions are staged; always cleaned
    Verifier  func(keys hubverify.KeySource) Verifier // usually hubverify.NewVerifier(keys, "")
    Collision *CollisionChecker
    Recorder  audit.Recorder
    Metrics   *metrics.Metrics
    Timeout   time.Duration     // fetch_timeout
    Now       func() time.Time
}
type Verifier interface { Verify(ctx context.Context, dir string, expect hubverify.Expect, opts hubverify.Options) (*hubverify.Result, error) }

// EntryName returns "<pluginId>--<version>" sanitized for DNS-1123.
func EntryName(pluginID, version string) string

type SubmissionValidator struct{ ... }
func NewSubmissionValidator(d Deps) *SubmissionValidator
// Validate runs steps 2–8 (step 1 RBAC is the caller's job but audit of denial lives in RecordDenied)
// and returns the server-set status. Emits entry.submit / verification.failed audit and metrics.
func (v *SubmissionValidator) Validate(ctx context.Context, ns string, entry *v0alpha1.CatalogEntry, actor audit.Actor) (*v0alpha1.CatalogEntryStatus, error)
func (v *SubmissionValidator) RecordDenied(ctx context.Context, ns string, entry *v0alpha1.CatalogEntry, actor audit.Actor)

type PublicCatalog interface { PluginExists(ctx context.Context, pluginID string) (bool, error) }
type CollisionChecker struct{ ... }
func NewCollisionChecker(store hubstore.AccountStore, coreIDs func() []string, public PublicCatalog) *CollisionChecker
func (c *CollisionChecker) Check(ctx context.Context, ns, pluginID string, publisher v0alpha1.CatalogEntryV0alpha1StatusPublisher, airGapped bool) (v0alpha1.CatalogEntryStatusCollisionCheck, error)

// Visibility (FR-040)
type Viewer struct { UID string; CanCurate, IsAccountAdmin bool }
func CanSee(v Viewer, e *v0alpha1.CatalogEntry) bool
func FilterVisible(v Viewer, entries []v0alpha1.CatalogEntry) []v0alpha1.CatalogEntry
func ApplyInternal(e *v0alpha1.CatalogEntry, internalIDs []string)

// State machine shared with ConfigTemplate
type Phase string // submitted|approved|rejected|revoked
type Decision string // approve|reject|revoke
type Transition struct { From, To Phase; Decision Decision }
func Decide(from Phase, d Decision, submitterUID, actorUID, reason string) (Phase, error) // InvalidTransition | SelfApprovalForbidden; reject/revoke need reason
func ApplyEntryDecision(e *v0alpha1.CatalogEntry, d Decision, actor audit.Actor, reason string, now time.Time) error
func ApplyTemplateDecision(t *v0alpha1.ConfigTemplate, d Decision, actor audit.Actor, reason string, now time.Time) error

// Review (contracts § GET review)
func BuildReview(ctx context.Context, store hubstore.AccountStore, ns string, entry *v0alpha1.CatalogEntry) (*v0alpha1.GetCatalogEntryReviewBody, error)

// Install slots (account plane, kvstore-backed)
type SlotStore struct{ ... }
func NewSlotStore(kv kvstore.KVStore, m *metrics.Metrics, now func() time.Time) *SlotStore
func (s *SlotStore) Acquire(ctx context.Context, ns, stack, pluginID string, limit int64) (slotID string, expiresAt time.Time, err error) // InstallSlotsExhausted w/ RetryAfter
func (s *SlotStore) Release(ctx context.Context, ns, slotID string) (bool, error)
```

## ph/keyring

```go
func ValidateTransition(from, to v0alpha1.SigningKeySpecState) error // InvalidTransition
func ApplyTimestamps(old *v0alpha1.SigningKey, k *v0alpha1.SigningKey, now time.Time)
func RotationDue(createdAt string, now time.Time) bool // > 365 days
func ParsePublicKey(armored string) (keyID string, err error) // lowercase hex 16 chars
func GenerateKeyPair(name string) (keyID, publicArmored, privateArmored string, err error)
type Secrets interface { Encrypt(ctx context.Context, plaintext []byte) (string, error); Decrypt(ctx context.Context, ciphertext string) ([]byte, error) }
func NewSecrets(s secrets.Service) Secrets // envelope encryption via pkg/services/secrets
// Sign validates the manifest JSON (signatureType must be "private", keyId must equal the key) and clearsigns it.
func Sign(ctx context.Context, sec Secrets, key *v0alpha1.SigningKey, manifestJSON []byte) (string, error)
```

## ph/templates

```go
var secretKeyPattern // password|token|secret|apikey|privatekey (case-insensitive, substring)
func CheckJSONData(jsonData map[string]any) error // SecretInJsonData
// Redact replaces every secure value by {configured: true|false} (no create/encrypted).
func Redact(t *v0alpha1.ConfigTemplate)
func SecureFieldNames(t *v0alpha1.ConfigTemplate) []string
func SecureFieldPresence(t *v0alpha1.ConfigTemplate) map[string]bool
// EncryptOnWrite replaces secrets.values[*].create with .encrypted.
func EncryptOnWrite(ctx context.Context, sec keyring.Secrets, t *v0alpha1.ConfigTemplate) error
type Materialized struct { Name, URL, Access string; JSONData map[string]any; SecureJSONData map[string]string }
// Materialize decrypts (embedded mode, identity pluginhub-agent) and replaces {{stack}}.
func Materialize(ctx context.Context, sec keyring.Secrets, t *v0alpha1.ConfigTemplate, stack string) (*Materialized, error)
// NewestApproved returns the newest approved template for pluginID.
func NewestApproved(list []v0alpha1.ConfigTemplate, pluginID string) *v0alpha1.ConfigTemplate
type DataSources interface { AddDataSource(ctx, *datasources.AddDataSourceCommand) (*datasources.DataSource, error); UpdateDataSource(...) }
type Applier struct{...}
func NewApplier(ds datasources.DataSourceService, rec audit.Recorder) *Applier
func (a *Applier) Apply(ctx context.Context, orgID int64, m *Materialized, pluginID string, ev audit.Event) (uid string, err error)
func (a *Applier) Reapply(ctx context.Context, orgID int64, m *Materialized, pluginID string, ev audit.Event) (uid string, err error)
```

## ph/agent (stack plane)

```go
// AccountClient is the account plane as seen from a stack. Embedded wraps hubstore.AccountStore
// plus local slot store and template materialization; Remote calls hub_url.
type AccountClient interface {
    hubstore.AccountStore
    AcquireSlot(ctx context.Context, entryName, stack string) (slotID string, err error)
    ReleaseSlot(ctx context.Context, entryName, slotID string) error
    Materialize(ctx context.Context, templateName, stack string) (*templates.Materialized, error)
    PublicListings(ctx context.Context) ([]v0alpha1.GetPublicListingsPublicListing, error)
}
type Agent // registry.BackgroundService + CanBeDisabled
func ProvideAgent(...) (*Agent, error)
// Installer.Install(ctx, stackNS string, inst *v0alpha1.Installation, trigger string) error
```

## apps/pluginhub/pkg/app

Owns admission (`admission_*.go`), subresource handlers (`subresource_*.go`), `publiclistings.go`, and the
storage wrappers that filter/redact reads. Its `Config` (SpecificConfig) carries the services above.
`pkg/registry/apps/pluginhub` builds that config, registers the installer (only when the gate is on),
the authorizer and fixed roles.

## Service identities

Identity type `access`/service with these subjects (checked by UID / login):
`pluginhub-agent`, `pluginhub-signer`.

## Secrets (decision)

`apps/secret` inline secure values need the full secrets app wiring per namespace. To keep this
feature self-contained, Hub stores secrets in a top-level `secrets` field (`SigningKey.secrets.privateKey`,
`ConfigTemplate.secrets.values`) as `{create}` on write; admission encrypts `create` with Grafana's
envelope encryption (`pkg/services/secrets`) into `encrypted` and clears `create`. Every read path
returns only `{configured: bool}`. Decryption happens only in the `sign` handler (signer identity) and
in template materialization (agent identity).

The field is deliberately **not** called `secure`: unified storage (`pkg/storage/unified/apistore`,
`utils.MetaAccessor.GetSecureValues`) reserves a Go field named `Secure` for
`common.InlineSecureValue` members and rejects every create and update of a kind whose `Secure`
field has any other type. The generated Go types are therefore `SigningKeySecrets` /
`ConfigTemplateSecrets` (field `.Secrets`); the value types keep their names
(`SigningKeySecureValue`, `ConfigTemplateSecureValue`).
