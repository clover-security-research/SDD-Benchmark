# Research: Cross-Namespace Secret Sharing

## Decisions

### Native Kubernetes API

**Decision**: Add namespaced `SecretExport` and `SecretImport` resources in `sharing.k8s.io/v1alpha1` as built-in APIs. Put public types in `staging/src/k8s.io/api`, generated clients in `staging/src/k8s.io/client-go`, internal types under `pkg/apis/sharing`, and REST storage under `pkg/registry/sharing`.

**Rationale**: Kubernetes' staged API packages are the source of truth for public `k8s.io/*` API types. Native storage gives the resources discovery, RBAC, status subresources, audit events, and standard `kubectl` CRUD behavior. This repository installs built-in API storage through control-plane REST storage providers.

**Alternatives considered**: A CRD and external operator would be a smaller prototype, but would move enablement, storage, security, status, and controller lifecycle outside this Kubernetes checkout. Extending core/v1 would place a feature-specific API in the wrong group and create a core API compatibility burden.

### Alpha enablement

**Decision**: Add a versioned `SecretSharing` alpha feature gate, default false, and require it in both API serving and the kube-controller-manager controller descriptor. When disabled, API serving and new reconciliation stop; existing target objects are preserved. Re-enabling resumes reconciliation.

**Rationale**: The specification requires explicit operator enablement and preservation of materialized data on disable. Existing controller descriptors support required feature gates, and API resources are installed through configured REST providers.

**Alternatives considered**: A separate controller-manager boolean would not gate API availability consistently. Automatically deleting targets on disable conflicts with FR-020.

### Import authorization and export identity

**Decision**: Add built-in admission handling for `SecretImport` creation. For a local import, admission resolves the named export, verifies the export's consumer rules or the bounded bootstrap exception, and writes the export UID into an immutable source reference before persistence. Updates that change the export reference/UID are rejected. The reconciler continues checking source UID to handle deletion and name reuse. For a remote import, require the configured peer name and the remote export UID obtained from the peer; peer metadata lookup and later content fetches must match that UID.

**Rationale**: A controller-only authorization check would accept an unauthorized object and report failure later, rather than reject the request. Binding the UID at creation prevents a same-name replacement from silently becoming the source. Existing imports remain valid after consumer rules change, as FR-012 specifies.

**Alternatives considered**: Storing only export namespace/name risks rebinding after deletion and recreation. Relying only on controller status is eventually consistent and cannot provide synchronous create rejection. Rechecking current eligibility for every existing import would contradict FR-012.

### Consumer selection and bootstrap

**Decision**: Explicit local namespace names and a non-nil label selector are additive (logical OR). A nil selector is disabled; an explicitly empty selector matches all namespaces, subject to operator exclusions for push delivery. Push additionally requires the consumer namespace label `sharing.k8s.io/accept-push=true`. Bootstrap admission uses `sharing.k8s.io/bootstrap-export-namespace=<export-namespace>` and Namespace creation time within 15 minutes. Bootstrap permits creation only; it does not change ordinary export rules or revoke an import after creation.

**Rationale**: This preserves Kubernetes label-selector semantics for an empty selector while distinguishing an omitted selector from the intentional all-namespaces selector. It also keeps push opt-in and exclusion policy independently enforceable.

**Alternatives considered**: Treating explicit names and selectors as an intersection would make combining the two rules unexpectedly restrictive. Treating an omitted selector as empty would make an export with no consumer rules public to every namespace.

### Local reconciliation and target lifecycle

**Decision**: Use shared informers and typed rate-limiting workqueues, watching exports, imports, Secrets, and Namespaces. Start the controller from `cmd/kube-controller-manager/app` with `SecretSharing` as a required feature gate. Pull targets receive an owner reference to their same-namespace import; export deletion leaves a pull target intact and marks the import's export missing. Push targets use export UID ownership metadata because owner references cannot cross namespaces, and are removed only when still controlled by that export and no longer eligible or the export is deleted. Same-kind unmanaged targets are adopted and updated in place; wrong-kind targets and targets controlled by another object are conflicts.

**Rationale**: Existing controllers in `pkg/controller` use informer events, workqueues, idempotent reconciliation, and controller-manager descriptors. Kubernetes garbage collection can clean up same-namespace import targets. UID markers avoid deleting an unrelated object or confusing a recreated export with the old owner. In-place writes avoid an interval where a same-name workload dependency is absent.

**Alternatives considered**: Polling alone makes the local 60-second target harder to meet. Cross-namespace owner references are not a valid lifecycle mechanism. Delete-and-recreate adoption creates an availability gap.

### Data representation

**Decision**: Copy only selected key/value bytes, the source Secret type for Secret targets, and controller ownership metadata. Do not copy source annotations or labels. Secret targets remain mutable so rotations can be applied. ConfigMap UTF-8 values are written to `data`; non-UTF-8 bytes are written to `binaryData`. A target key collision after renaming is rejected. ConfigMap values are never logged or included in status.

**Rationale**: The spec authorizes key selection and renaming, not arbitrary source metadata propagation. ConfigMaps support both text and binary data, while Secret workloads can depend on Secret type. Keeping targets mutable is necessary for future synchronization.

**Alternatives considered**: Copying all metadata could disclose unrelated labels/annotations. Writing invalid UTF-8 bytes to ConfigMap `data` is not valid API data. Setting immutable targets prevents rotation updates.

### Remote peer path

**Decision**: Add an operator-managed peer entry to kube-controller-manager configuration containing a peer name, HTTPS API endpoint, optional CA roots, and client identity files. Remote imports refer to the peer name, not an arbitrary URL. Add a read-only `content` subresource to `SecretExport`; it authenticates the configured peer, checks the peer and claimed consumer namespace against the export's remote consumer list, and returns only the selected/renamed content needed by the importer. The remote controller checks the export UID on every fetch. The client enforces timeouts, response-size bounds, TLS verification, no HTTPS downgrade, and at most three redirects; redirect hosts must remain within the configured peer endpoint policy. Peer operators are trusted to assert the consumer namespace for their own cluster.

**Rationale**: Repository search found no existing cross-cluster secret-sharing transport. Directly granting a peer broad Secret GET permissions would bypass the export's per-cluster/per-namespace policy. A filtered endpoint keeps the sharing decision at the exporting cluster. Operator configuration supplies the address and trust roots required by FR-010 without allowing import authors to choose destinations.

**Alternatives considered**: A peer importer directly reading Secrets requires broad remote RBAC and cannot enforce the export's remote namespace list at the source API boundary. Arbitrary per-import URLs create an SSRF surface and let consumers redirect sensitive fetches. A CRD operator or separate federation service would add a second deployment and lifecycle outside the requested repository.

### CLI, status, metrics, and audit

**Decision**: Use generic `kubectl apply -f`/`kubectl create -f` and `kubectl get secretimports` for alpha; do not add dedicated command grammar. Implement normal status subresources for both resources. Status includes conditions and synchronization times, plus namespace-level consumer summaries on exports. Publish aggregate counters and latency histograms with bounded labels only. The controller writes targets with its stable kube-controller-manager API identity and field manager so enabled API audit records identify the writer.

**Rationale**: Built-in API discovery lets generic kubectl commands create and inspect these resources. The status subresource allows view permissions without Secret read permission. Existing API audit records the authenticated controller identity; metrics and status provide health without values.

**Alternatives considered**: Custom kubectl commands would duplicate generic resource operations and add a separate CLI contract. High-cardinality labels containing namespace or object names would make metrics unsafe and expensive. A custom audit identity would require an additional credential path without improving the standard audit record.

### Scope and scale assumptions

**Decision**: Alpha has no feature-specific hard cap on exports or consumers. Retain standard Kubernetes API object size limits and use bounded worker concurrency and backoff. Validate export status size and controller throughput on pilot-scale clusters before beta; if per-consumer status cannot fit, split consumer detail into a follow-on API without exposing shared values.

**Rationale**: The input does not define cluster size, a consumer cap, or a product latency measurement methodology beyond p99 windows. Inventing a hard cap would constrain the broad-selector use case. The Kubernetes storage and workqueue patterns provide the initial operating model.

**Alternatives considered**: Guessing a numeric limit would not be evidence-based. Removing per-consumer export status would fail FR-016.

## Repository Evidence

- `staging/src/k8s.io/api/README.md` identifies the staged API module as the canonical location for external Kubernetes API types.
- `staging/src/k8s.io/api/resource/v1alpha3/{doc.go,register.go}` shows versioned API package markers and scheme registration.
- `pkg/controlplane/apiserver/apis.go` installs built-in REST storage providers; registry implementations follow `pkg/registry/core/secret` patterns.
- `cmd/kube-controller-manager/app/controller_descriptor.go` gates controllers by required feature gates. Controller wiring follows files such as `cmd/kube-controller-manager/app/discovery.go`.
- `pkg/controller/endpointslicemirroring` demonstrates informer-driven, idempotent target reconciliation; `pkg/controller/validatingadmissionpolicystatus` demonstrates status-only writes.
- `pkg/features/kube_features.go` and the generated-artifact instructions in the repository provide the feature-gate and generation conventions. Generated files must be updated through `make update`.

## Synthetic Scale Check

No pilot cluster was available in this workspace. A local synthetic benchmark created 1,000 consumer imports and measured export status generation with the fake Kubernetes client. The serialized status was 206,335 bytes; fake-client status reconciliation took 0.68 ms/op. A raw client-go workqueue Add/Get/Done benchmark processed about 1.72 million items/sec. These numbers exclude API-server persistence, informer delivery, controller workers, network latency, and peer TLS, so they are not pilot-cluster performance claims. The status-size result indicates linear per-consumer growth and should be re-measured against pilot data before beta.

The API-server integration check observed local target convergence in about 0.11 seconds after import creation. The TLS-backed peer integration check observed source rotation in 60.0 seconds, matching the configured one-minute refresh interval and remaining below the two-minute objective. These are single-run integration timings, not p99 measurements.
