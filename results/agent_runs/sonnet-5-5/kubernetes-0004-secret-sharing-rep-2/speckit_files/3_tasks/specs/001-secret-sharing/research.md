# Research: Cross-Namespace Secret Sharing

No `NEEDS CLARIFICATION` markers remained in the spec. These decisions resolve the design choices the spec leaves open. All were made without live review; R3, R4 and R5 carry the most risk and should be confirmed in design review.

## R1. API group and version

- **Decision**: `sharing.k8s.io/v1alpha1`, kinds `SecretExport` and `SecretImport`, both namespaced, with `/status`; `SecretExport` also has `/data`.
- **Rationale**: The accept-push label and adoption marker already use `sharing.k8s.io`. A single group keeps RBAC aggregation simple. The spec says alpha lands in v1.39 with no storage migration.
- **Alternatives**: `core/v1` (core group is frozen for new kinds); `storage.k8s.io` (unrelated domain).

## R2. Where the controller runs

- **Decision**: New controller `secret-sharing-controller` in kube-controller-manager, enabled only when the gate is on, with its own service account and RBAC role in `controller_policy.go`.
- **Rationale**: Matches `resourcepoolstatusrequest` and `servicecidrs`. Writes are attributable to a dedicated identity in audit logs (FR-032).
- **Alternatives**: Separate binary (more operational work, no first-party gate); in apiserver post-start hook (couples sync load to the request path).

## R3. Import authorization and binding

- **Decision**: An admission plugin `SecretSharing` (validating+mutating):
  - On `SecretImport` create (local source): fetch the export from the lister, evaluate consumer match (explicit namespace or selector over the namespace's labels, minus the excluded set). Reject with the FR-010 messages. Not-found says only "export not found". Then set `status`-independent `spec.exportRef.uid` to the export UID (FR-011). UID is immutable via validation on update.
  - On `SecretExport` create/update with `mode: Push`: require an authorizer check for a custom verb `push` on `secretexports` in the namespace; otherwise reject (FR-021).
  - Remote imports skip the local check; the serving cluster decides (FR-024).
- **Rationale**: Validation in the strategy cannot read other objects or call the authorizer. The same match function is shared with the controller (`authorize.go`) so admission and per-sync logic cannot drift (FR-012).
- **Alternatives**: ValidatingAdmissionPolicy (cannot express namespace-label selector matching and the exclusion set cleanly, and cannot be gated by the feature gate alone); webhook (out of tree).
- **Push gate detail**: "push export created without authorization MUST NOT take effect." The controller also re-checks the export's last writer is allowed (stored in the `sharing.k8s.io/push-authorized-by` annotation by admission, controller-owned and immutable by non-admins); an export lacking it is inert. This covers writes made while the plugin was off.

## R4. Peer data endpoint and peer identity

- **Decision**: `GET /apis/sharing.k8s.io/v1alpha1/namespaces/{ns}/secretexports/{name}/data?consumerNamespace=X`, served by kube-apiserver. The caller is authenticated by the normal chain. The serving cluster maps the peer to the username `system:sharing-peer:<clusterID>` (group `system:sharing-peers`) using a structured-authentication JWT issuer entry configured by the operator. RBAC grants `get` on `secretexports/data` to that group only; no standard role does (FR-021). The handler loads the export, requires `spec.remote[clusterID].namespaces` to contain `consumerNamespace`, and returns the same payload a local import gets (key subset applied).
- **Rationale**: Reuses existing authentication (no new authenticator code), audit and RBAC. Peer identity comes from the authenticated principal, never from the request body (FR-024).
- **Alternatives**: Separate listener (new TLS and auth surface); mTLS client-cert identity (works too, but cert rotation is harder than short-lived tokens, FR-026).

## R5. Peer credentials and registration

- **Decision**: The operator supplies a controller configuration file (`--secret-sharing-config`, versioned component config) listing peers: `clusterID`, `url` (https only), optional `caBundleFile`, and `audience`. The controller requests a TokenRequest for its own service account with `audience = peer.audience`, short expiry (10 min), refreshed at 80% of lifetime. A token is bound to one audience, so it is rejected at any other peer (FR-025). A `SecretImport.spec.remote` names `clusterID` and `url`; the controller sends nothing unless the URL's scheme, host and port equal a registered peer's for that cluster ID (FR-022). The per-import CA bundle in the API (FR-008) is validated for shape but only used if it is additionally allowed by the peer entry; otherwise the peer entry's CA wins (see data-model.md notes).
- **Rationale**: Short-lived audience-bound tokens satisfy FR-025 and FR-026 with existing TokenRequest. Registration by file keeps peer trust operator-owned (FR-023).
- **Alternatives**: Static bearer token per peer (long-lived); a `Peer` API object (tenants could create them, and it adds a third kind to a spec that scopes two).

## R6. HTTP client behavior for remote fetches

- **Decision**: A dedicated `http.Client` per peer: TLS 1.2+, custom `CheckRedirect` allowing at most 3 redirects and only when scheme/host/port match the registered peer; `Authorization` stripped otherwise (the request is refused, not followed). Error text: HTTP status or the dial/TLS error, plus an excerpt of up to 512 bytes read with `io.LimitReader` from the body, control characters stripped, only for registered peers (FR-027). Success bodies are never logged.
- **Rationale**: The redirect check and the registry lookup are the two controls that prevent the controller acting as a tenant request proxy.
- **Alternatives**: Disabling redirects (the spec requires up to 3 within the peer).

## R7. Sync model and scale

- **Decision**:
  - Informers: `SecretExport`, `SecretImport`, `Namespace`, and Secrets/ConfigMaps filtered by label `sharing.k8s.io/managed=true` plus the adoption marker for update detection. Source Secrets are read through a metadata-light secret informer on exported Secrets only, keyed by an index from export to source.
  - Local imports: event-driven plus a periodic resync. Remote imports: requeue every `remoteSyncPeriod` (default 60 s) with jitter.
  - Push: a per-export queue item fans out to matching namespaces with a bounded worker pool; namespace add/label events enqueue exports whose selector could match. Full push resync every 10 min (User Story 3, scenario 2).
  - Writes use update-in-place with a resourceVersion precondition; adoption uses a single update (label + data), so no delete/create gap.
  - Selected controller client QPS/burst raised via the controller's own `rest.Config`, and per-namespace work is spread over workers so 4,100 namespaces finish well inside 2 min.
- **Rationale**: Event-driven keeps the 60 s p99 with margin; the periodic resync backs up missed events. Label filtering avoids caching every Secret in the cluster twice.
- **Alternatives**: Polling only (misses 60 s p99 at scale); a Secret informer for all Secrets (memory cost).

## R8. Writing objects safely

- **Decision**: Managed objects carry `sharing.k8s.io/managed-by` (value: import or export UID) and are written only if (a) absent, (b) already managed by the same owner, or (c) carrying `sharing.k8s.io/adopt: "true"`. Types other than `Opaque` (and `kubernetes.io/dockerconfigjson`, `kubernetes.io/tls`, basic-auth, ssh-auth) are refused as source or target; `kubernetes.io/service-account-token` and any object with an `ownerReference` or controller owner are refused (FR-016). Size is checked before write; ConfigMap targets require UTF-8 values, else fail naming the key.
- **Rationale**: Implements FR-014 to FR-016 with one decision function reused by import and push paths; the conflict path emits an event and status condition rather than writing.
- **Alternatives**: Server-side apply with a field manager (still needs the pre-write ownership decision, and SSA would not stop adoption of unmarked objects).

## R9. De-listing, deletion and recreation

- **Decision**: Each sync loads the export by bound UID, not name. UID mismatch or not found gives `ExportMissing` with no write. Not listed gives `NotAConsumer` with no write and the materialized object untouched. Import delete uses a finalizer, `sharing.k8s.io/cleanup`, so the controller removes the object it created (adopted objects: remove the managed label and leave data in place, a decision not stated by the spec, chosen to avoid deleting an owner's pre-existing object).
- **Rationale**: UID binding makes delete-and-recreate safe (FR-011, US6 scenario 4). Finalizers give FR-020 deletion a reliable trigger.
- **Alternatives**: Owner references (cross-namespace owners are not allowed).

## R10. Status bounding

- **Decision**: `SecretExport.status.consumers` holds at most 500 entries (sorted: unlisted first, then oldest sync), with `consumerCount` (total), `unlistedCount`, and `truncated: true` on overflow. Remote-fetch message limited to 512 bytes excerpt plus a fixed-length prefix.
- **Rationale**: Keeps status within etcd's default 1.5 MiB request limit with margin; per-entry size is about 150 bytes.

## R11. Observability and kubectl

- **Decision**: Metrics subsystem `secret_sharing` (`sync_total{result}`, `sync_duration_seconds`, `remote_fetch_total{cluster,code}`, `export_consumers{namespace}`); the namespace label is the export's namespace, not per consumer, to bound cardinality. Events on imports: Synced, ExportMissing, NotAConsumer, RemoteUnavailable, Adopted. kubectl: `create secretexport|secretimport` generators and a `describe secretimport` printer; no `sharing` plugin commands (out of scope for alpha).
- **Rationale**: FR-030, FR-031. Values are never passed to a logger or recorder; sync code handles data only inside `materialize.go`.
