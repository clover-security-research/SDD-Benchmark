# Proposed alpha contracts

## Kubernetes REST

Under /apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}, expose secretexports and secretimports with standard CRUD, patch/apply, list/watch and /status. Support all-namespace list/watch. See [fields and defaults](../data-model.md). GET secretexports/{name}/recipients?limit=100 returns a snapshot list with metadata.continue for subsequent pages. Bind continuation to export UID and restart on 410. Describe follows all pages. Restrict internal record writes to the controller and peer handler.

Grant view get/list/watch on both objects and status plus recipient reads. Edit adds ordinary object mutations. Only controller identity updates status and binding bookkeeping. Require get on named source for export writes and create on target resource plus update on existing named target for import writes. Reauthorize patches. Local admission reads live namespace and export, rejects missing publication (404), denied grant or mode (403), invalid fields or immutable changes (422), and ownership collisions (409). A remote request validates local authority and approved configuration offline. No Secret data belongs in these responses.

For adoption, a destination writer sets sharing.k8s.io/adopt-export to the export UID on an unclaimed mutable Secret. Consume approval atomically with adoption. No ConfigMap adoption. Protect sharing.k8s.io/{delivery-uid,namespace-uid,export-uid} against non-controller creation or alteration on Secrets and ConfigMaps. Reserve grant labels for provisioning operators via admission. Protect import cleanup finalizers and binding fields equally.

## Peer exchange

Both components read --secret-sharing-peer-config pointing to operator-owned YAML with peers[] containing clusterID, authenticatedUsername, allowedServers (exact HTTPS origins), optional caBundle and controller-only clientCertFile/clientKeyFile paths. Use separate files per component. Require unique identity mappings, dedicated client certificates and peer-only create on secretexports/fetch. Omitted bundle means system roots. Import settings must match configured trust exactly.

POST secretexports/{name}/fetch carries namespace, namespaceUID, importName, importUID, optional bound exportUID, pollPeriodSeconds, targetKind and operation Fetch or Release. Derive cluster solely from authenticated identity. Verify pair and Pull mode on every Fetch, then UID and disclosure consent. Release only retires that caller's matching record. Return 204 for release or 200 with exportUID, sourceResourceVersion, secretType and selected base64 data map for fetch. Set Cache-Control no-store. Use metadata-only audit policy for fetch and core Secret writes. Never record bodies in traces.

401/403 maps to NotAConsumer for denied callers, 404/UID mismatch (409) to ExportMissing, transport, malformed payload and other failures to RemoteUnavailable. Return safe Kubernetes Status errors. Client emits only numeric HTTP code and locally generated descriptions up to 512 bytes. Ignore response error bodies. Disable automatic redirects and proxies. Allow up to three 307/308 hops after validating each resolved URL against the same peer, exact resource path, TLS identity and approved origin before connecting. Reject userinfo, query, fragments and unapproved network destinations. Restrict dial addresses to operator-configured per-origin allowedCIDRs after resolution. Bound response size and total request time (15 seconds).

## CLI and operations

kubectl create secretexport NAME --secret=NAME [--keys=a,b] [--namespaces=x,y] [--distribution=Pull|Push] and kubectl create secretimport NAME --from=NS/EXPORT --target=NAME [--kind=Secret|ConfigMap] [--rename=a=b] support namespace, output and dry-run conventions. Use manifests for advanced policy. Describe shows conditions, reason, safe message, last success and version or recipient rows with cluster, listed and activity. Never fetch source values for display.

Emit Normal Synced and Adopted and Warning ExportMissing, NotAConsumer, RemoteUnavailable or specific validation failures on transitions. Use component-base metrics secret_sharing_sync_total{result}, secret_sharing_sync_duration_seconds, secret_sharing_peer_fetch_total{cluster,code} (transport for no response) and secret_sharing_consumers{namespace}. Count active deliveries. Bound cluster labels to configured IDs.
