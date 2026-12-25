# Phase 0 decisions

## Serving and binding

**Decision** Use built-in sharing.k8s.io/v1alpha1 resources. Follow pkg/registry/storagemigration for storage and status strategies. Resolve local references in the REST write path after mutation, including dry-run, with fresh namespace and export reads. Store server-set UIDs and freeze the import spec.

**Rationale** A cached admission decision can miss immediate grants. Name-only resolution can follow replacements. Metadata updates remain available to editors.

**Alternatives considered** CRDs need separate installation and admission infrastructure. Continuous membership checks would break existing local grants.

## Trust and consent

**Decision** Require operator-controlled namespace metadata through namespace RBAC and admission policy covering creation and updates, including selector keys. Use the bootstrap annotation and push label. Treat explicit names as grants by name for fresh requests. Require source read authority for publication and destination write authority for pull, including update for adoption.

**Rationale** Controller privileges must not turn resource creation into a way to read arbitrary Secrets. Namespace creators cannot self-issue grants.

**Alternatives considered** Trusting all self-service labels or checking bootstrap only on initial namespace creation leaves unauthorized paths.

## Ownership and throughput

**Decision** Use optimistic object updates, durable claims and an import finalizer. Index by source, export and destination. Watch Secret metadata and fetch payloads on demand once per fan-out batch.

**Rationale** Garbage collection alone cannot distinguish adoption from creation. Two 4,100-copy rotations in 120 seconds require over 68 destination writes/s before reads, status and retries.

**Alternatives considered** Per-import source polling multiplies reads. A cluster-wide Secret payload cache retains unrelated credentials.

## Peer boundary

**Decision** Model a nonpersistent POST after pkg/registry/core/serviceaccount/storage/token.go. Use operator-configured mutual TLS identities, dedicated RBAC and client-go transport with explicit redirect handling. Trust the connected controller to assert its own import namespace. Report completed deliveries separately.

**Rationale** API authentication provides caller attribution. A successful fetch alone cannot prove destination persistence.

**Alternatives considered** Generic peer proxy routing lacks destination grants. User-supplied endpoints alone cannot safely select credentials. Raw response snippets cannot be proven safe.

All design choices are resolved for planning. Performance and operator policy assumptions require validation in the pilot.
