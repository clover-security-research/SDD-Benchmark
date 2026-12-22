# Alpha Interface Contracts

## API

With the feature gate and alpha API enabled, serve standard namespaced CRUD, list and watch for `secretexports` and `secretimports` under `/apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}/`. Each supports `/status`; ordinary writes cannot modify status. Use the [data model](../data-model.md) for fields and validation. The API returns standard Kubernetes Status errors, including 403 for an unauthorized local create and 404 for a missing export. Dry-run applies the same authorization and defaults without creating a binding.

Aggregate declaration CRUD into edit and read into view using existing bootstrap policy conventions. Status writes belong to the controller. Materialized object access follows ordinary Secret and ConfigMap permissions. Protect internal bindings and provenance even if a caller has ordinary destination write access.

## Peer fetch

Use `POST .../secretexports/{name}/fetch` in the source namespace. The request gives the destination namespace and, after binding, the expected export UID. Authentication yields the peer identity from operator mapping. Require dedicated `create` authorization on `secretexports/fetch` and a live owner grant for the authenticated peer and requested namespace on every call. Return only the current export UID, opaque source version, selected key bytes and current approval information for ConfigMap delivery. A mismatched or missing export returns 404. A missing peer permission or grant returns 403. Apply request size and time limits and `Cache-Control: no-store`.

Verify HTTPS certificates and hostnames using system roots by default or the configured custom roots. Check exact approved origin and allowed API path before connecting or attaching any credential, including client TLS credentials. Follow at most three redirects that preserve the fetch method and remain within the same peer's approved configuration. Reject malformed URLs, method-changing redirects and unapproved destinations. Distinguish denied, missing, connectivity, TLS and other upstream failures by fixed safe messages. Keep request and response payloads out of audit bodies and diagnostics.

## CLI

```text
kubectl -n SOURCE create secretexport NAME --source-secret SECRET [--keys KEY1,KEY2] [--to-namespace NAMESPACE ...]
kubectl -n DEST create secretimport NAME --from-namespace SOURCE --export EXPORT --target-name TARGET [--peer PEER] [--target-kind Secret|ConfigMap] [--map-key SOURCE=TARGET ...]
kubectl -n DEST describe secretimport NAME
```

Create commands support standard dry-run and output options. Use manifests for full selectors, bootstrap, push policy and remote grants. The describer reads declaration status without fetching source or destination values. Display `Synced`, last successful time, source version and a safe message. Refresh reasons include `ExportMissing`, `SourceMissing`, `Unauthorized`, `BootstrapExpired`, `InvalidTransformation`, `TargetConflict`, `WriteFailed`, `PeerUnreachable`, `PeerTLSFailed` and `PeerRequestFailed`.

## Operator controls

Enable `CrossNamespaceSecretSharing=true` on the API server and controller manager and enable `sharing.k8s.io/v1alpha1` through API-server runtime configuration. The sharing controller is independently selectable as `secret-sharing-controller`. The default push exclusions are kube-system, kube-public and kube-node-lease. Exclusions block push and selector eligibility. Explicit local pull grants can still apply. Push requires `sharing.k8s.io/push=enabled` plus a current regular grant.

Instrument sync count by outcome, sync latency, remote fetch count by configured peer and outcome, and local consumer count by export namespace. Emit lifecycle events for materialization, takeover, failures and cleanup with transition-based rate limiting. Use a dedicated audited controller identity. Configure metadata-only auditing for fetches and payload-bearing controller writes, including materialized ConfigMaps. Disabling reconciliation or the feature gate preserves outputs and pauses pending import finalizer work until reconciliation resumes.
