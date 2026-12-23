# Research: Cross-Namespace Secret Sharing

## API integration

**Decision**: Implement `SecretExport` and `SecretImport` as a first-party `secretsharing.k8s.io/v1alpha1` API group. Use public types in `staging/src/k8s.io/api`, internal types and validation under `pkg/apis`, install/scheme registration, and REST storage under `pkg/registry`. Add `/status` subresources and a policy-filtered `/content` subresource for peer reads. Use the repository generators for clients, informers, listers, deep-copy, OpenAPI, conversions, and other generated outputs.

**Rationale**: This matches Kubernetes API group patterns in `pkg/apis/storagemigration`, `pkg/registry/storagemigration`, and `staging/src/k8s.io/api/storagemigration`. Built-in registration gives the feature a native discovery surface, API-server RBAC, and a place to enforce the alpha feature gate. `pkg/registry/storagemigration/rest/storage_storagemigration.go` is a concrete reference for feature-gated REST registration.

**Alternatives considered**: A CRD can define schemas but would move API installation and feature enablement outside the core control-plane lifecycle. Reusing core Secrets alone has no declarative owner-consent object or safe source policy boundary.

## Authorization and secret-value boundary

**Decision**: Add a validating admission path for `SecretExport` and `SecretImport`. Export admission verifies the requester has normal read access to the same-namespace source Secret. Import admission resolves local exports and evaluates explicit namespace names and selectors, operator exclusions, and the 15-minute bootstrap exception. The reconciliation controller repeats policy checks before every read or write. Remote peers receive only a filtered `SecretExportContent` response from the content subresource after peer-cluster and consumer-namespace checks. Status uses stable conditions, timestamps, and opaque source revisions only.

**Rationale**: FR-007 requires an unauthorized local import to be rejected, while a controller-only design would accept an object and fail later. Rechecking in the controller handles policy changes and bypasses. Requiring Secret read access when publishing ensures that permission to create an export alone does not authorize sharing material the user cannot read. A content subresource prevents ordinary reads of `SecretExport` metadata from disclosing source data and keeps remote access separate from a core Secret read. `pkg/admission/plugin` and first-party registry status subresources are established integration points.

**Alternatives considered**: Controller-only denial is simpler but fails the synchronous rejection requirement. Returning source Secret data from a regular export GET would widen the disclosure surface and complicate read RBAC. Copying values into Events, error strings, logs, metrics, or status is prohibited.

## Reconciliation, ownership, and freshness

**Decision**: Implement a focused `pkg/controller/secretsharing` controller, wired through a controller-manager descriptor that requires `features.SecretSharing`. Use generated typed clients/informers and rate-limited workqueues. Reconcile on export/import/source Secret/namespace changes, with periodic resync for remote pulls. Record export/import UID ownership markers on materialized objects; delete a target on import deletion only when its marker still matches that import. Bind an import to the export UID and source Secret UID observed at first successful synchronization. Treat later same-name objects with different UIDs as replacement sources and fail rather than silently rebinding.

**Rationale**: Kubernetes controller-manager controllers are implemented under `pkg/controller` and wired in `cmd/kube-controller-manager/app`; `app/resource.go` shows the descriptor and feature-gate pattern. UID ownership prevents deleting an unrelated object after a name is reused. Existing imports must remain stable through deletion/recreation as required by FR-015.

**Alternatives considered**: A generic Kubernetes controller framework is not used in this repository's core controllers. Name-only references would allow silent adoption of a recreated export or Secret. A single full-cluster scan per source change is not suitable for 4,100 targets; informer indexes, bounded workers, batched target processing, and jittered resyncs are required.

## Existing object adoption and push policy

**Decision**: Adopt and update an existing Secret or ConfigMap in place, preserving object identity, resource name, and unrelated metadata. Mark the object with the export/import UID only after a successful authorized reconciliation. Push targets are namespaces that both pass the export policy and carry a documented opt-in label; operator exclusions take precedence. For a push target that becomes ineligible, stop refreshing it and retain the last material, consistent with the spec's no-surprise data-retention behavior for existing imports.

**Rationale**: Updating the existing object avoids a missing-object interval for workloads and allows declarative migration. Owner markers make cleanup conditional and auditable. Namespace opt-in and exclusions are independently evaluated on every new target and reconcile.

**Alternatives considered**: Delete-and-recreate can break workloads watching or referencing the object and violates FR-013. Deleting targets immediately when policy changes would introduce revocation semantics that conflict with FR-014's explicit retain-and-continue behavior for existing imports. The alpha will therefore keep existing material and expose the authorization drift in status.

## Peer cluster configuration and remote protocol

**Decision**: Keep peer endpoint and trust configuration operator-owned in kube-controller-manager configuration. A peer entry maps a stable cluster name to an HTTPS API endpoint, trusted CA bundle, and a reference to a credential Secret in the controller's configured namespace. The consumer's `SecretImport` may name a configured peer but cannot supply an endpoint, certificate, or kubeconfig. Authenticate to the configured peer and pass the consumer namespace as a claim that the peer validates alongside the authenticated peer-cluster identity. Fetch only from the `SecretExport` content subresource. Require TLS verification, request timeouts and response-size bounds, a maximum of three redirects, destination validation at every redirect, and no credential forwarding across origins. Refresh at least every 60 seconds with bounded concurrency, jitter, and backoff; preserve last-known-good targets on failures.

**Rationale**: Repository research found no general peer-cluster client or trust configuration. The spec assumes an operator-established trust relationship, so configuration belongs to the operator and not to a namespace consumer. Static peer configuration closes the arbitrary URL/kubeconfig SSRF path. The content endpoint gives the source cluster a single authorization point for peer and namespace policy.

**Alternatives considered**: Consumer-supplied URLs or kubeconfigs allow untrusted workloads to direct controller traffic and credentials. Cross-cluster push requires source-initiated writes into another cluster and is explicitly outside the assumed alpha scope. No remote client feature was found in `client-go/rest` or `clientcmd`; the implementation therefore needs a small, feature-specific transport wrapper.

## Feature gate and CLI

**Decision**: Add `SecretSharing` as a disabled-by-default alpha gate in `pkg/features/kube_features.go`; use the same gate to control API resource exposure/content serving and the controller descriptor. Use ordinary `kubectl create/apply/get/describe` discovery, with safe table columns for Ready, source, and last synchronization time. Do not add a standalone kubectl command.

**Rationale**: Feature gates are versioned in `pkg/features/kube_features.go`, with generated reference files maintained by `hack/update-featuregates.sh`. Controller descriptors declare required gates in `cmd/kube-controller-manager/app`; API storage providers gate exposure using the API resource configuration. Generic kubectl operations satisfy FR-023 for a registered API, while safe printer columns make status useful without displaying values.

**Alternatives considered**: A custom kubectl command adds a second interface to maintain without adding required capabilities. Gating only the controller would leave APIs available while the alpha is disabled.

## Constitution and project guidance

**Decision**: Treat the current constitution as non-operative because it is an untouched template. Apply the repository's `AGENTS.md` requirements and standard Kubernetes API/controller conventions directly.

**Rationale**: `.specify/memory/constitution.md` contains placeholders and example prose rather than ratified project principles. The repository instructions specify Go boilerplate, generator ownership, staging source of truth, and dependency-update policy.

**Alternatives considered**: Inventing principles to fill the constitution would create governance requirements that were not supplied. The constitution itself is not modified in this planning step.

