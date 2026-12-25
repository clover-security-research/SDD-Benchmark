# Phase 0 research

## Compatibility and coordination

**Decision** — Keep the routes in pkg/services/supportbundles/supportbundlesimpl/api.go and adapt the org 0 supportbundle and supportbundlestats KV records in store.go. Import metadata lazily with a unique UID and a legacy storage pointer. Merge lists by UID. Use Grafana SQL for new state and ordered archive chunks.

**Rationale** — The existing mutex cannot serialize other replicas. Conditional version updates inside transactions work on SQLite and shared MySQL/PostgreSQL. Chunking avoids a single large SQL value. Keep legacy expiry and bytes intact. Disable the old cleanup loop for managed records and enable new writes only after all replicas understand the schema.

**Alternatives considered** — Local files require replica affinity. Rewriting every historical archive on upgrade increases downtime. Legacy archives lack evidence sanitation guarantees, so restrict them to existing authorized downloads and management.

## Evidence boundaries

**Decision** — Extract the CheckHealth path in pkg/api/datasources.go into a reusable service. Propagate an opaque capture ID scoped to one check into the final HTTP transport after authentication. Instrument plugin-side transports too, with a bounded per-check exchange return channel. Verify coverage with real plugin fixtures before enabling collection.

**Rationale** — RPC results alone cannot expose HTTP traffic inside separate plugin processes. Uninstrumented third-party clients require cooperation. Report missing coverage explicitly as a failed diagnostic and track it as a release gap. Never fabricate exchanges.

**Alternatives considered** — Synthetic probes change health semantics. Global interception mixes tenants. Use targeted GETs only for additional endpoints. A structured, filtered ring at the formatter in pkg/infra/log avoids reading arbitrary log files. Exclude unclassified private text.

## Trust and delivery

**Decision** — Use Go crypto/ed25519 and a reviewed RFC 8785 Go canonicalizer pinned after conformance testing. Require a provisioned official verification key verified through the release process. Bind preview to an actor, scope and envelope digest. For scheduled links use a one-time browser-generated 32-byte random secret at Apply, submitting only its SHA-256 fingerprint alongside the signed envelope. Keep the secret in the applying tab's memory until success.

**Rationale** — Any replica can activate the fingerprint without persisting a bearer credential. Display once after activation, then discard. Closing the tab loses delivery. Show metadata and allow revocation and replacement. The secret is independent of the signed sharing instruction.

**Alternatives considered** — Ordinary JSON serialization can change signature input. Durable plaintext or recoverable link queues violate fingerprint-only storage. A replica-local timer loses scheduled work on restart.

## Client and access

**Decision** — Retain the legacy Redux flow behind the disabled toggle. Use scoped RTK Query polling for new authenticated metadata and direct uncached requests for sensitive responses. Use separate server and organization authorization predicates.

**Rationale** — Existing action checks alone cannot distinguish newly granted org roles from historical server access. Explicit scope in every lookup and cache key prevents switching organizations from reusing results.

**Alternatives considered** — Filtering all-instance results in React exposes private metadata. A separate public application duplicates the file viewer.
