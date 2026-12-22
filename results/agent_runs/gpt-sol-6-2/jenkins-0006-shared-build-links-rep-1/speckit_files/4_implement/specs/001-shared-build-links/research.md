# Research decisions

## Permission, policy and lifetime

**Decision** — Register Run/Share in the Run permission group. Centralize checks for explicit grants and the configurable Job/Read implication, requiring authenticated access to the parent job. Use a security-category GlobalConfiguration, JobProperty and folder adapter. Treat policy disablement as reversible for otherwise live links and explicit revocation as permanent. Lowering the maximum permanently clamps existing deadlines. Stage default-on through an explicit rollout setting and persist the install decision.

**Rationale** — Permission.impliedBy is fixed at registration. The existing InstallUtil and InstallState distinguish new installs from upgrades. FR-015 specifies restoration after policy re-enable, and Story 2 separately requires explicit revocation to remain final. The checkout revision, 2.591-SNAPSHOT, is newer than the spec’s rollout milestones.

**Alternatives considered** — Hardwired implication, revoking on disablement, and deriving the rollout state from the checkout version would each prevent a required configuration or lifecycle behavior.

## Persistence and lifecycle

**Decision** — Use versioned XmlFile records under JENKINS_HOME with atomic replacement and per-record serialized mutation. Persist an opaque job identity for participating jobs using item configuration and pair it with the build number. Maintain a locator index through ItemListener location/deletion events and RunListener deletion. Verify identity during lookup and reconcile indexes and pending work at startup.

**Rationale** — Run externalizable IDs include mutable item paths. Stable job identity preserves links across moves and supports safe detection of deletion followed by recreation at the same path. A duplicated identity from job copy must be regenerated before the copy enters the index.

**Alternatives considered** — A full-name key needs multi-record rewrites on moves. In-memory records disappear on restart. A database adds a runtime dependency.

## Holder routing and build data

**Decision** — Use an UnprotectedRootAction with only explicit Stapler routes and dedicated projections. Extend ResourceDomainFilter with a segment-exact share namespace and minimal required static assets. Render scoped Jelly pages, bounded JSON and progressive console using Run.getLogText and AnnotatedLargeText. Preserve masking and safe annotations without emitting internal navigation or active plugin markup. Use a typed optional test-result adapter with empty-state detection.

**Rationale** — Resource-domain routing currently allows only narrow resource/static routes. Existing Run, Action and Api objects expose more than a link authorizes. Core does not own JUnit’s result model.

**Alternatives considered** — Forwarding to build pages or granting a temporary job identity would couple bearer scope to unrelated Jenkins authorization and exports.

## Related build scope

**Decision** — Snapshot the stable identities of eligible, share-authorized jobs at creation. Derive edges from Cause.UpstreamCause and maintain a reverse index for direct downstream lookups. Compute cycle-safe reachable sets with current policy and existence checks, including on direct requests. Reconcile the index at startup and on build lifecycle events.

**Rationale** — Cause metadata applies across build types. AbstractBuild and DependencyGraph alone cover legacy or job-level relations. A recorded job scope allows fresh builds in authorized jobs and survives removal of the creator.

**Alternatives considered** — Freezing build IDs would hide late arrivals. Rechecking the creator’s present ACL would change the agreed scope.

## Artifact accounting

**Decision** — Stream from ArtifactManager’s VirtualFile through the guarded endpoint. Use a server-issued logical transfer identifier bound to link, path and file representation. Use a single writer per transfer, persisted range coverage, atomic allowance reservation and settlement, and inactivity expiry. A completed transfer means successful server-side streaming of the full representation across the recorded ranges.

**Rationale** — HTTP cannot confirm remote receipt or match independent anonymous Range requests to a transfer. DirectoryBrowserSupport may redirect to a location outside the request gate. Bounded streaming supports large files and the memory target.

**Alternatives considered** — Counting request starts, counting each range and redirecting to external storage would each break accounting or request-time access checks.

## Automation and rerun

**Decision** — Follow BuildCommand for CLI and expose a narrow authenticated core creation API for a plugin-side Pipeline step. Resolve Pipeline’s authorized build context explicitly. Follow ParameterizedJobMixIn.scheduleBuild2 with ParametersAction, CauseAction and a persisted request-specific QueueAction. Bind queue and build status by request and queue ID. Keep normal QueueItemAuthenticator behavior. Require a per-job opt-in, current definitions and explicit allowlists, and reject unsupported reconstruction.

**Rationale** — This shares validation across interfaces and preserves scheduling semantics. A request-specific queue action prevents coalescing with unrelated queued builds. The Pipeline plugin APIs are outside core.

**Alternatives considered** — Executing as the creator or SYSTEM would change authorization. Invoking a CLI command from Pipeline would introduce a separate credential and validation path.

## Delivery, audit and measurement

**Decision** — Use typed optional integrations for Mailer, JUnit, folders and Pipeline. Exercise them using the test reactor’s existing plugin fixtures where available. Schedule durable delivery from RunListener completion/finalization and startup reconciliation using Jenkins Timer, with network I/O outside locks. Use ProxyConfiguration for controller HTTP configuration, explicit egress checks for every destination, disabled automatic redirects, and a 30-second attempt deadline. Encrypt destination credentials with Secret. Publish typed audit events with a non-bearer record ID and opted-in weekly aggregates through Telemetry.

**Rationale** — These follow existing controller extension, secret, queue and telemetry conventions. The optional adapters need coordinated releases to meet the feature requirements. Delivery retry state can survive restart without holding a build listener open.

**Alternatives considered** — Compile-time plugin dependencies reverse the core dependency direction. In-memory timers alone lose deferred work. Raw destination logs and per-link telemetry would expose private values.
