# Research: Cross-Namespace Secret Sharing

This research resolves the implementation choices left open by the feature specification and the repository structure.

## Built-in API or CRD

**Decision**: Add namespace-scoped `SecretExport` and `SecretImport` resources to a built-in `sharing.k8s.io/v1alpha1` API group, with staged public types and native REST storage.

**Rationale**: Kubernetes built-in APIs are introduced through staged API types, internal API registration, API group storage, strategies, and generated client artifacts. The control plane already supports a default-off feature gate and API resource registration checks. A built-in group can use normal Kubernetes authentication, authorization, API discovery, status subresources, and `kubectl` generic resource commands.

**Alternatives considered**: A CRD and standalone controller would be smaller and has patterns in `staging/src/k8s.io/sample-controller`, but kube-controller-manager does not install the CRD or host a generic CRD controller. It also does not make the feature gate control whether the API is served. A custom kubectl command is unnecessary because generic resource commands cover create, inspection, and status.

**Repository evidence**: Public APIs are staged under `staging/src/k8s.io/api`; API providers and per-resource storage use `pkg/registry/`; feature gate registration uses `pkg/features/kube_features.go`; API resource exposure is checked through `APIResourceConfigSource`, including in `pkg/registry/scheduling/rest/storage_scheduling.go` and `pkg/registry/core/rest/storage_core_generic.go`.

## API server and feature gate behavior

**Decision**: Introduce one `SecretSharing` alpha feature gate with default `false`. Require it when registering the API group and when constructing admission/controller behavior. Keep the `APIResourceConfigSource` check as a separate condition. When disabled, do not serve the new resources or run reconciliation; do not delete or mutate already-materialized Secrets and ConfigMaps.

**Rationale**: A kube-controller-manager gate alone does not disable API discovery or storage. Existing Kubernetes storage providers independently check feature gates and API resource configuration. Existing materialized objects are ordinary core API resources and remain available when the sharing control plane is disabled.

**Alternatives considered**: Hiding only the controller would leave users able to create API objects that never reconcile. Hiding only API storage would not stop an already-running controller. Deleting payloads on gate-off contradicts FR-019.

**Repository evidence**: Controller descriptors support `requiredFeatureGates` in `cmd/kube-controller-manager/app/controller_descriptor.go`. Resource storage checks `ResourceEnabled` in the registry providers. Alpha feature entries are versioned in `pkg/features/kube_features.go`.

## Authorization at import creation

**Decision**: Use a feature-gated API-server admission plugin to synchronously resolve the referenced export and destination namespace, check the explicit namespace and selector rules, and apply the bootstrap exception. Bind the import to the export UID during admission. Recheck authorization during reconciliation, but do not stop a previously admitted pull import from syncing when it later falls outside the current consumer rules.

**Rationale**: FR-004 requires the unauthorized create request to be rejected with a reason. A controller-only design can report failure in status only after the resource has already been created. Controller revalidation handles cache races and protects the data path. The UID binding prevents a same-name replacement export from being treated as the original source.

**Alternatives considered**: Asynchronous controller rejection is simpler but does not meet the stated API behavior. Admission policy expressions do not resolve another API object and current namespace labels. Validation only in the registry strategy does not have a natural, safe cross-resource lookup path; admission is the repository extension point for request-time policy.

**Repository evidence**: Admission plugins live under `plugin/pkg/admission/`; native API create/update validation and REST storage follow `pkg/registry/`. The API group uses a status subresource so status updates do not require editing user-controlled spec fields.

## Local synchronization and push delivery

**Decision**: Add a focused controller under `pkg/controller/secretsharing`, wired as a feature-gated kube-controller-manager controller. Use shared informers for exports, imports, Secrets, and Namespaces with rate-limited workqueues and indexes. Source updates trigger event-driven reconciliation; namespace label and selector changes enqueue affected push exports.

**Rationale**: Event-driven local work is needed to meet the 60-second p99 target without imposing periodic scans. Existing controller patterns provide cache-sync barriers, workqueue retries, and idempotent reconciliation. In-place update preserves target availability during push adoption. Exclusion checks must happen before evaluating push recipients, including for empty selectors.

**Alternatives considered**: A periodic full scan adds avoidable API load and makes freshness depend on polling intervals. Deleting/recreating targets creates an availability gap and changes object identity. A general-purpose controller is unnecessary for two resource types and their materialized core objects.

**Repository evidence**: Informer handlers, rate-limited workqueues, and cache-sync behavior are used by `pkg/controller/serviceaccount/tokens_controller.go`; filtered Secret and ConfigMap events are used in `pkg/controller/bootstrap/bootstrapsigner.go`. Controller wiring is in `cmd/kube-controller-manager/app/core.go` and the controller manager context.

## Remote transfer and peer trust

**Decision**: Add a narrow `SecretExport/data` HTTPS subresource to the source API server. Configure peer ID, endpoint, trust roots, and client identity on the importing controller manager. The peer controller fetches the data for the namespace of the actual local import; the source API server authenticates the configured peer identity and checks that export's peer-cluster and namespace allow-list before returning only the export-selected keys. Use validated TLS, a peer identity check after redirects, at most three redirects, no HTTPS downgrade, and no credential forwarding to another origin. Read at most 512 bytes of failed response detail.

**Rationale**: The Kubernetes repository has no existing peer-cluster Secret-sharing protocol. A scoped API subresource can use the source API server's authentication and authorization path without sharing the local controller's API credentials or exposing values in the ordinary export object. Bounded error reads avoid retaining arbitrary peer response bodies. `ClusterTrustBundle` supplies trust anchors but does not define peer identity, discovery, or a transfer protocol.

**Alternatives considered**: Reusing a remote kubeconfig or proxying the importer controller's broad local credentials expands the remote trust boundary. A generic peer registry or fleet federation dependency is not present in this repository. Reading response bodies without a size limit can retain untrusted peer content. A peer controller identity is trusted to report the namespace of its actual import; operators must therefore configure only trusted peer clusters.

**Repository evidence**: Client TLS settings are in `staging/src/k8s.io/client-go/rest/config.go` and transport validation is in `staging/src/k8s.io/client-go/transport/transport.go`. Client-go's ordinary error response handling reads response bodies in `staging/src/k8s.io/client-go/rest/request.go`; the feature requires a stricter bound. `ClusterTrustBundle` API types are in `staging/src/k8s.io/api/certificates/v1/types.go`.

## Public interface and generated code

**Decision**: Use the normal Kubernetes API object lifecycle and generic kubectl verbs. Add resource schemas, status subresources, validation/defaulting, OpenAPI, generated clients, listers, informers, and apply configurations through Kubernetes generators. Define a dedicated remote data response contract that is separate from `SecretExport.status`.

**Rationale**: Kubernetes resources are the user's primary interface and support RBAC and standard discovery. Generated API files are repository outputs and are not hand-authored.

**Alternatives considered**: A separate CLI would duplicate standard object operations and would not replace API clients used by automation. Storing values in export or import status would expose payload through normal object reads and status-only RBAC.

**Repository evidence**: Staged API packages use `types.go`, registration, and generated deepcopy/OpenAPI/client artifacts. The repository's `hack/update-codegen.sh` and other update scripts provide generators; generated files are read-only per repository instructions.

## Resolved naming and configuration assumptions

**Decision**: Use group `sharing.k8s.io`, resources `SecretExport` and `SecretImport`, feature gate `SecretSharing`, and namespace labels `sharing.k8s.io/accept-push=true` and `sharing.k8s.io/bootstrap-from=<export-namespace>`. Configure excluded namespaces, remote refresh interval, and peer endpoints/trust in kube-controller-manager component configuration. Default exclusions are `kube-system`, `kube-public`, and `kube-node-lease`; remote refresh defaults to 60 seconds and cannot be configured above 60 seconds.

**Rationale**: The specification defines behavior and defaults but does not define API group, gate, label, or component-config field names. These names align with the API domain and keep cluster operator settings in the controller that consumes them.

**Alternatives considered**: Labels could use a separate organization-specific domain; the chosen API domain keeps the feature's labels grouped. Flags would add command-line surface where Kubernetes already supports versioned component configuration. Allowing refresh periods above 60 seconds would violate the stated refresh requirement.

## Constitution and verification constraints

**Decision**: Treat the checked-in constitution as unpopulated. Apply the repository's `AGENTS.md` requirements as the available project constraints and perform no test execution in this planning step.

**Rationale**: `.specify/memory/constitution.md` contains only template placeholders. The user requested only plan generation, while this plan's quickstart documents later validation scenarios.

**Alternatives considered**: Inventing project principles would misrepresent the source constitution. Running tests would exceed the requested planning step.
