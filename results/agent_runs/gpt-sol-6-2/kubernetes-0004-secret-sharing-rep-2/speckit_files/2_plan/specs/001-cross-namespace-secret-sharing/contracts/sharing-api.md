# Alpha interfaces

## Kubernetes API and CLI

Serve namespaced `secretexports` and `secretimports` under `/apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}`, including standard CRUD, list/watch and controller-owned `/status`. Fields, defaults, ownership and lifecycle are defined in the [data model](../data-model.md). Explicit empty selector matches every non-excluded namespace. Omission matches none. Push mode keeps the regular pull rules and additionally publishes to opted-in eligible local destinations. Remote authority uses the explicitly listed peer and namespace pair. Reject invalid names, enum values, selectors, duplicate keys or rename outputs, ambiguous references and unauthorized ConfigMap requests. Validate dynamic inputs again at reconciliation.

Local import create responds with Kubernetes Forbidden for an ineligible request and retryable Invalid for a missing export, with safe guidance. Remote create validates the declaration locally and reports peer failures asynchronously. Status reasons include `Synced`, `ExportMissing`, `IneligibleConsumer`, `SourceMissing`, `InvalidProjection`, `TargetConflict`, `PeerNotConfigured` and `RemoteFailure`. For peers, expose a fixed failure category and an HTTP response code where available.

Support `kubectl create secretexport NAME --source-secret=NAME` and `kubectl create secretimport NAME --export-namespace=NS --export-name=NAME --target-name=NAME`, with standard namespace, dry-run and output flags. Use declarative manifests for optional policy, projection and peer fields. `kubectl describe secretimport NAME` and the equivalent export command show status metadata. Aggregate view gets read/list/watch on sharing resources. Aggregate edit gets normal declaration writes. Controller roles own status, binding and copy-management privileges.

Use the Namespace label `sharing.k8s.io/accept-push: "true"`. On a destination object, set `sharing.k8s.io/adopt-for` to the sharing object's UID to consent to in-place adoption. Protect the controller claim from user writes, including forged creates and patches. Consent requires ordinary write authority on the destination.

## Operator and peer interface

Enable `CrossNamespaceSecretSharing` on kube-apiserver and kube-controller-manager and serve the alpha group with the API server runtime-config. Add a controller-manager controller named `secret-sharing-controller`, enabled by default under the gate. Operator configuration provides namespace exclusions, peer trust and delegation, and a refresh interval. Defaults are the three reserved namespaces in FR-002 and 60 seconds for remote refresh.

Use authenticated POST requests under `/apis/sharing.k8s.io/v1alpha1/peer/` with operations `fetch`, `receipt` and `deregister`. Requests carry export namespace/name, optional expected UID on the first fetch, receiving namespace, import UID and requested output kind. Derive peer ID from the authenticated principal. Validate delegation and current export policy before returning a complete selected payload and export UID, Secret type, and opaque source version. The receiving controller applies renames and checks the bound UID and local projection before writing. Versioned receipt and deregistration requests affect only the corresponding authenticated import identity. Receipts include the bound export UID and source version and must be correlated to a successful fetch for that import. Discard stale receipts and recheck current eligibility independently of recorded success.

Return 401 for missing authentication, 403 for denied authority, 404 for a missing or replaced bound export, and controlled error codes for transient failures or invalid projection. Use no-store responses. On each redirect, accept only configured HTTPS destinations for the same peer, preserving the request only after TLS identity verification. Permit at most three hops. Use metadata-only audit records on payload routes and for controller copy writes. Never surface raw peer response text in diagnostics.

## Telemetry

Expose sync counters and latency histograms, configured peer outcome counts by response code or bounded transport category, and consumer counts by export namespace through component metrics. Use distinct import events for sync, missing export, ineligible consumer, remote failure and adoption. Record copy writes under the dedicated controller identity.
