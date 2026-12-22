# Change Events Research

## Durable ingress and fan-out

**Decision.** Use Grafana SQLStore migrations and a transactional inbox with per-org work records. Snapshot destination IDs at acceptance and check org existence at execution. Lease work with conditional updates, retry independently, and use a unique event/target key for annotation projection. Use a shared per-source SQL rate bucket across instances. Serialize source acceptance with lifecycle and credential changes, checking the current source version before committing.

**Rationale.** Grafana already supports SQL-backed deployments and background services. An in-memory queue cannot uphold a durable acknowledgment. Project changes before scheduling enrichment and keep provider and Alertmanager calls outside the request path. Process independent orgs concurrently with bounded worker pools and reclaim expired leases.

**Alternatives considered.** An external broker adds a deployment dependency. Synchronous fan-out makes acceptance depend on every destination and upstream provider.

## Visibility and retention

**Decision.** Project one org-wide annotation per target using existing annotation storage and retention. Keep normalized label maps and structured context in a linked projection, and use the annotation as the authority for visibility, permission, and retention. Keep exact bytes encrypted in a separate owner-only record. Use the latest surviving projection to determine raw-data retention and include pending work in that decision.

**Rationale.** Existing Explore annotation queries can discover changes. A dedicated change reader can filter normalized fields without changing legacy annotation semantics. Source deletion and event retention have independent clocks.

**Alternatives considered.** A separate timeline store would require reproducing annotation permissions and retention. Putting the original payload in annotation data would expose it to ordinary readers.

## Provisioning and management

**Decision.** Use a shared Go service for admin UI, authenticated REST, file reconciliation, and Terraform. Provision sources by stable UID, interpolate secrets through the existing provisioning values mechanism, and preserve credentials when omitted on update. Terraform uses Grafana provider integration via the REST contract and write-only inputs where supported. Keep runtime credentials out of regular read responses and Terraform readback. Make disable and restore explicit management operations, including an explicit desired-state transition for declarative clients.

**Rationale.** Centralizing validation and permissions guarantees the same lifecycle semantics across clients. The provider is distributed separately and needs a matching release and compatibility test.

**Alternatives considered.** A second provisioning store would bypass lifecycle rules and source quotas. Import and refresh stay read-only.

## Enrichment and delivery trust

**Decision.** Use existing Grafana encryption for credential material. Configure approved provider origins through server configuration, validate the exact scheme, host, and port, and reject redirects. Validate resolved addresses at connection time against the configured origin's network policy, permitting an explicitly approved private destination. Fetch only provider API routes constructed from validated repository and commit identifiers. Cache using provider, origin, repository, commit, target org, and credential scope/version for 24 hours. Use a bounded worker pool, a ten-second request timeout, and a ceiling of 20 commit references per event.

**Rationale.** Repository references are untrusted. Immutable credential scope and target isolation prevent private results from crossing orgs. Public lookups can run without credentials. Authenticated lookups require a credential scoped to the exact authorized provider and destination.

**Alternatives considered.** Arbitrary repository URLs and cross-origin redirects can disclose credentials. An event-global cache would expose data across authorization boundaries.

## Deployment windows

**Decision.** Use Grafana-managed Alertmanager per org and persist a unique window row per target org, source UID, and deployment ID. Process that key serially by durable acceptance order. Record desired silence changes before calling Alertmanager, with a stable operation identifier and reconciliation after ambiguous outcomes. Keep terminal progress across retries so a stale start cannot reopen a finished window. A later genuine start may open a new window.

**Rationale.** Alertmanager owns notification suppression and native expiry. Persisted desired state supports crash recovery and repeat-start semantics even when the external write succeeds before SQL records the result.

**Alternatives considered.** Stateless silence creation risks duplicate windows. A globally shared window cannot represent independent org operations.

## UI defaults and release

**Decision.** A dashboard's persisted Changes preference takes precedence. For unset preferences, source dashboard/folder links enable Changes for covered dashboards, and creation initializes it on new dashboards with a service variable. Existing unlinked dashboards can opt in. Use the active time range, support multiselect variables, treat All as unfiltered, and treat missing event service as matching within source coverage. Explore overlays are opt-in. Use the org-scoped reader for drawers and the alert rule panel. Keep the preview flag off and schedule the GA default change with the 14.0 release.

**Rationale.** These defaults preserve existing dashboard behavior and let editors override automatic enablement.

**Alternatives considered.** Globally enabling overlays would alter existing dashboards and Explore sessions.
