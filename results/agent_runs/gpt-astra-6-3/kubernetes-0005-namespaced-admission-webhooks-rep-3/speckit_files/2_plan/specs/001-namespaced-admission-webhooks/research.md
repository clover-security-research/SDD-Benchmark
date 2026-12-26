# Phase 0 research

These decisions resolve the alpha design choices against this checkout. The trust contracts below are proposed operator configuration.

## Registration and limits

**Decision** — Follow the alpha policy storage pattern in `pkg/registry/admissionregistration/rest/storage_apiserver.go`, with explicit resource enablement and storage encoding for both kinds. Use one private reservation record per namespace UID in the storage backend.

**Rationale** — The group also serves stable resources. Enabling the whole alpha version would expose unrelated APIs. Independent object counts and informer checks race across replicas. Reserve a unique kind/name and attempt ID by compare-and-swap before persistence. Commit against the created UID, release after confirmed deletion, and reconcile uncertain outcomes against consistent storage reads. Fence abandoned attempts before reuse by requiring the live reservation revision in the object-create transaction. Extend the etcd storage adapter with a narrowly scoped conditional create if needed. Dry runs check capacity without reserving.

**Alternatives considered** — Per-kind ResourceQuota permits twice the cap. Process locks only serialize one server. A shared collection blob loses normal object watch semantics.

## Scope and trust

**Decision** — Require platform admission to reserve the configured team label and a matching verification annotation for trusted provisioners. Verify both on the final platform-mutated Namespace. Gate activation operationally on installing that policy. Bind Team entries to the verified source identity at registration. Use indexed candidates with consistent reads before disclosure.

**Rationale** — A user-set label gives no proof. A source transfer must not silently delegate old configurations to a new team. A target transfer must stop old deliveries before accepting new workloads. Serialize provisioning transfers by freezing writes, draining in-flight reviews and removing old source grants/configurations before reassignment. Treat final proposed Namespace membership as authoritative for that review.

**Alternatives considered** — Caller privilege shortcuts miss automation. Labels alone and stale positive cache hits violate isolation. Copying configurations leaves a gap on first use.

## Transport

**Decision** — Inject operator grants via existing AdmissionConfiguration plugin configuration, shared by both phases. Bind recipients and Secret keys explicitly as described in [the contract](contracts/interfaces.md). Reuse service resolution and egress selection from `staging/src/k8s.io/apiserver/pkg/util/webhook` with isolated TLS and authentication settings.

**Rationale** — The platform client may carry ambient credentials. A Secret reference or a redirect cannot confer permission. Read authorized keys live via the internal client. Use separate connection pools by destination and trust material.

**Alternatives considered** — Granting users Secret access prevents opaque sharing. Global Secret informers expose unnecessary data. Automatic redirects can change the method or recipient.

## Ordering and diagnostics

**Decision** — Extend the existing generic webhook source and dispatchers. Accumulate call outcomes in request context and publish at admission completion via the audit context.

**Rationale** — The plugin order in `pkg/kubeapiserver/options/plugins.go` already separates mutations and validations. One mutating dispatcher can track changes across both sets. The normal annotation setter in `staging/src/k8s.io/apiserver/pkg/admission/attributes.go` rejects long suffixes and conflicting writes.

**Alternatives considered** — A second independent mutation loop loses cross-set reinvocation. Per-call suffixes change the required audit key. Raw response logging risks disclosure. Use operator-approved fixed public reason strings and synthesized diagnostics for everything else.
