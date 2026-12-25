# Alpha API and command contract

## Discovery and storage

Serve namespaced resources under `/apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}` when CrossNamespaceSecretSharing and the API version are enabled. Expose SecretExportList and SecretImportList, ordinary collection and item verbs, and a status subresource on both resources. Main-resource writes discard status input. Status writers cannot change spec. Return Kubernetes Status errors and field paths for invalid input. Gate-off discovery omits the group and its peer operations.

| Resource / field | Contract |
| --- | --- |
| secretexports, spec.secretName | Required local Secret name. Publishing or revising a grant requires get on that named source in addition to permission to write the export. Enforce for create, update, patch and apply using the effective request user. |
| spec.keys | Omission selects all current keys. A supplied list must be nonempty, unique and valid. |
| spec.consumers | namespaces (exact names) and namespaceSelector use union semantics. A nil selector has no matches. Exclude configured namespaces from selector matches. allowBootstrapFrom defaults false. If true, a protected bootstrap-from label naming this export's namespace grants local pull until creationTimestamp + 15 minutes. The operator controls grants to set selector and bootstrap labels. |
| spec.distribution, spec.push | Pull by default. Push delivers only to current eligible namespaces with accept-push opt-in. Exclusions override any push match. push.targetName defaults to secretName. push.as defaults to Secret. |
| spec.allowConfigMap, spec.remoteConsumers | ConfigMap output requires explicit true on each render. Remote grants are exact (clusterID, namespace) pairs. |
| secretimports, spec.exportRef | Required namespace and name. Omit remote for a local import. For remote use spec.exportRef.remote with clusterID, HTTPS server and optional caBundle. |
| spec.exportUID | Set by the server for local binding, exposed read-only. On local create resolve the export and live eligibility in the destination namespace; reject a missing export, unauthorized grant or conflicting supplied UID. Re-read at reconciliation and require the same UID. Remote creation validates syntax without network access. |
| spec.targetName, spec.as, spec.keyMapping | Required local target name, output kind Secret (default) or ConfigMap, and map of exported source keys to destination keys. Binding, reference, target name and kind are immutable after admission. Validate destination keys and check collisions across mapped and retained keys against the current export before writing. |
| status | Import exposes conditions (including Synced), lastSyncTime and opaque sourceResourceVersion from the last successful delivery. Export exposes recipients keyed by cluster and namespace, with listed and lastSyncTime. Scope inventory to current bindings/deliveries and retain distinct claims internally when multiple imports share a namespace. |

Keep grant checks in authoritative API storage paths for every write method, including dry run. Handle optimistic conflicts by re-evaluating before persistence. An import may update its key mapping but cannot use status or a patch to redirect its binding. Managed Secret outputs preserve registry credential types. Reject automatic creation or adoption of service-account-token Secret targets, which would invoke the destination token controller. ConfigMap data requires valid UTF-8. Report whole-render failure on incompatible values or types.

## Peer operations

The trusted destination controller derives the importing namespace and import UID from a persisted import. For each request it attests those values over mutually authenticated HTTPS. The source authenticates the certificate using Kubernetes authentication and maps a dedicated peer principal to exactly one operator-configured cluster ID. Only grant peer subresource verbs to that identity. Verify the peer mapping in the handler even if a broader RBAC rule is present.

| Call on secretexports/{name} | Request and response |
| --- | --- |
| GET data | Query importingNamespace and importUID. Resolve caller identity and check remoteConsumers on every request. Read the source in the export namespace. Return exportUID, sourceResourceVersion, Secret type, allowConfigMap and filtered data (base64 byte values). Use Cache-Control: no-store. Missing source and missing export have distinct machine-readable causes. |
| POST receipts | Peer-only create subresource. Body binds export UID, attested namespace, import UID and delivered sourceResourceVersion to a successful target write. Persist receipt idempotently under the authenticated cluster, namespace and import UID. Only accept acknowledgements for the matching export and authorized delivery. Retry after lost acknowledgement; never advance lastSyncTime on a fetch alone. Accept identity-bound release of the peer's own receipt on import deletion/revocation, even after the grant is removed. Return success on repeat release. |

Persist delivery timestamps from the destination's last successful target write on receipts. Serialize per import, reject older delivery timestamps and fence retries after release using a durable release marker for that import UID. Retain a pending release on the destination until acknowledged, independently of deleting the user's target. An unreachable peer's inventory reflects last acknowledged delivery.

Peer configuration is operator-owned on both components. Bind each logical cluster to approved HTTPS origins, trust roots, dedicated client credentials and authenticated inbound identities. The optional import CA must correspond to approved roots; omission uses system roots where approved. Validate every redirect before connecting, allow at most three, and select credentials scoped to the approved recipient at each hop. An unapproved URL, authority, userinfo, downgrade or trust change fails closed. Endpoint approval precedes DNS/dial and credential attachment. Do not follow redirects on receipt writes unless the method and body are preserved. A peer cannot request local Secret APIs with the sharing credential.

Record only stable reason, HTTP status and locally allowlisted diagnostics (at most 512 bytes), or sanitized TLS/dial cause. Omit raw peer bodies, URLs with query strings, credential fields and shared values. Require metadata-level auditing for data responses and managed Secret/ConfigMap writes in operator audit policy; place these rules before broader body-logging rules.

## Local permissions and ownership

Extend aggregated edit roles with declaration write verbs, and view roles with get/list/watch declarations and read of status. Only the controller may update status under default policy. Agent credentials used for peer fetches have separate grants for get on secretexports/data and create on secretexports/receipts. Destination target access follows ordinary Secret/ConfigMap RBAC. Only an actor authorized to update the existing target can opt it into adoption by setting sharing.k8s.io/adopt-for to the intended import name (pull) or exporting object's UID (push), with an explicit import/ or export/ prefix. Validate this annotation against the claimant on a resourceVersion-conditional update and consume it on adoption. Bind ongoing ownership to object UIDs.

## kubectl

- `kubectl -n payments create secretexport signing --secret=signing --consumer=checkout --key=active`. Repeat --consumer and --key to add entries.
- `kubectl -n checkout create secretimport signing --from=payments/signing --target-name=workload-key`. Support --target-kind for the output kind and repeated --map-key=old=new for renaming. Use standard create printing and dry-run behavior.
- `kubectl -n checkout describe secretimport signing` displays reference, target, bound UID where applicable, last successful version/time, conditions and events using declaration/status access. It does not fetch source or target data.
- YAML supports the full schema for GitOps, including push and remote configuration.
