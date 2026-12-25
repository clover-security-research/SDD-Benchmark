# Phase 0 research — Support Center

## Compatibility and authorization

**Decision** Keep the legacy routes and KV reader. Add explicit organization and instance contexts and check policy independently of fixed actions.

**Rationale** In `pkg/services/supportbundles/supportbundlesimpl`, api.go treats GET by UID as a download, models.go grants unscoped actions and store.go stores JSON including archive bytes in the global supportbundle namespace. Broader role grants alone would also broaden legacy access.

**Alternatives considered** Rewriting KV in place risks breaking old servers. Keep pre-upgrade bytes download-only because their sanitization and encryption provenance is unknown. Use a separate namespace for new records so rollback cannot expose tenant data.

## Coordination and delivery

**Decision** Use Grafana SQL transactions, versioned writes and ordered binary chunks. At scheduled completion allocate an active grant with a random digest and discard its secret. On first authorized claim atomically replace that digest with the digest of a fresh token returned once.

**Rationale** The existing process mutex cannot serialize replicas. Chunking avoids list-time archive reads and large single database packets. Claim preserves creation time, cap and deadline without storing a recoverable bearer.

**Alternatives considered** Local files fail replica reads. An external queue adds a deployment dependency. Encrypted token escrow violates the storage requirement.

## Evidence

**Decision** Reuse the health flow in `pkg/api/datasources.go` and adapt the capture pattern in `pkg/api/ds_query_diagnostics.go`. Add a bounded safe recorder for health calls. Extend SDK/plugin health metadata for out-of-process exchanges and validate returned evidence again.

**Rationale** The existing `pkg/infra/httpclient/harcapture` buffer can contain raw secrets. Query response metadata in `pkg/services/diagnostics` does not establish health capture support. Require a multi-exchange health fixture for each supported transport before rollout. Report missing telemetry explicitly for older plugins and track incomplete coverage as a release risk.

**Alternatives considered** A synthetic GET cannot reproduce a plugin verdict. Blindly truncating raw bodies can leave partial credentials. Parse and sanitize within bounds first, omitting unsafe payloads.

## Logging and trust

**Decision** Add a dynamic level overlay to both initialization and creation in `pkg/infra/log/log.go`. Target live process IDs at approval. Use Go Ed25519 verification and a reviewed RFC 8785 canonicalizer with interoperability vectors.

**Rationale** Static go-kit filters miss already-created loggers. Durable scheduled work must survive restart while logging overrides must disappear. A fixed signature suite makes pasted and uploaded JSON equivalent across clients.

**Alternatives considered** Editing configuration would persist changes. Ordinary JSON remarshal lacks canonical ordering guarantees. Treat the signature format as a proposed publisher agreement. Obtain the authenticated Labs public key and signed fixture from the publisher before enablement, never ship a test key. Configure global additions through operator-managed settings.
