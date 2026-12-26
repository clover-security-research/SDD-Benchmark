# Phase 0 Research: Cross-Namespace Secret Sharing

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Every "NEEDS CLARIFICATION" raised while filling in the Technical Context is resolved below. Nobody was available
to answer questions; decisions marked **(assumed)** go beyond what the spec says and deserve a look in review.

## R1. API group and implementation shape

- **Decision**: New built-in group `sharing.k8s.io/v1alpha1` with namespaced `SecretExport` and `SecretImport`, plus the
  virtual kind `SharedDataRequest` served at `secretexports/shareddata`. Controller in kube-controller-manager (KCM),
  named `secret-sharing-controller`. Follow the `lifecycle.k8s.io` group (EvictionRequest), the most recent alpha group
  added with a controller.
- **Rationale**: The spec requires a feature gate, default-role changes, `kubectl` support and synchronous rejection
  based on the caller's permissions. Those are in-tree API features.
- **Alternatives considered**: CRDs plus webhooks (no default-role or gate integration; a webhook outage would block or
  bypass permission checks). A separate binary (another privileged component to deploy).

## R2. Where permission checks run

- **Decision**: In a storage wrapper, `pkg/registry/sharing/{secretexport,secretimport}/storage/policybased`, modelled on
  `pkg/registry/rbac/role/policybased`. It handles `Create` and `Update`, including create-through-apply, where `Update`
  is called with `forceAllowCreate` and an empty old object. GC-only updates are exempt (`rbac.IsOnlyMutatingGCFields`).
- **Rationale**: An admission plugin can be turned off with `--disable-admission-plugins`, and mutating webhooks may
  change the object after a plugin has looked at it. The wrapper cannot be disabled and sees the object after mutation.
- **Alternatives considered**: Admission plugin (as `ClusterTrustBundleAttest`), rejected for the reasons above.

Checks, all made with the requesting user's identity:

| Operation | Check |
|---|---|
| Create export, or change its spec | `get` on `secrets/<secretName>` in the export's namespace |
| Create a push export, convert to push, or make any non-GC change to an existing push export | verb `push` on `secretexports.sharing.k8s.io`, **cluster-scoped** (empty namespace) |
| Create import, or change its spec | `create` (empty name, as real creates are authorized) **and** `update` (target name) on `secrets` or `configmaps` in the import's namespace |

`push` is checked cluster-wide because its effect is cluster-wide. A namespaced Role with `verbs: ["*"]` is common, and
would otherwise include push. Only a ClusterRoleBinding can grant it; `cluster-admin` already matches through its wildcard.

## R3. Binding an import to one export

- **Decision**: `status.exportUID`. For local imports the storage wrapper looks up the export, then overwrites the entire
  status with just that UID; `PrepareForCreate` keeps only that field. For remote imports the wrapper leaves it empty and
  the controller sets it after the first successful fetch. The status strategy rejects any change once it is set.
  A local import with an empty UID is never synced.
- **Rationale**: One location for both kinds; user input is always discarded; no spec drift for GitOps tools.
  `Store.BeginCreate` cannot be used: it runs before `rest.BeforeCreate`, which clears status.
- **Alternatives considered**: `spec.exportUID` (shows up as drift, and the controller could not set it for remote).

## R4. Evaluating a local import at creation

- **Decision**: Check target permission first, then read the export from storage and the namespace through the loopback
  client. Both are live reads. Missing export, deleting export and unlisted namespace return one `403` with one message.
- **Rationale**: FR-015 requires a new listing to work immediately, and US1.8 creates a namespace and import together;
  informer lag would break both. A single code path produces the refusal, so the two cases cannot drift apart.
- **Alternatives considered**: Informers in the apiserver (stale, especially with several replicas).

## R5. Authorization immediately before every write

- **Decision**: No shared data is written from informer caches. Each write waits for a *snapshot round* for its export:
  1. look up the export in the informer cache, or read it live if missing there, only to learn the Secret name. A stale
     name is caught in step 3;
  2. read the source Secret live;
  3. read the export live again, and require the same UID and Secret name, otherwise restart the round;
  4. if authorization uses namespace labels (selector or push), read the consumer namespace live;
  5. evaluate, then write with a resourceVersion precondition.

  Rounds are batched per export. A request joins the **next** round to start, never one in progress, so every check
  begins after the write asked for it. The shared-data endpoint uses the same read order.
- **Rationale**: Order gives the security property. If a value was stored after the owner removed a consumer, a round that
  read the value also sees the removal, because the export is read last. That holds regardless of cache lag, retries or
  leader changes. Batching matters because an export with 5,000 status entries is several hundred KB.
- **Limit**: A removal that lands between step 5's evaluation and its write (milliseconds) cannot be prevented without
  multi-object transactions. The value written then predates the removal, so SC-003 still holds.
- **Alternatives considered**: Trusting the informer (a lagging cache leaks a rotated value). One full read per write
  (gigabytes per rotation at 5,000 consumers). Joining an in-flight round (its export read may predate the removal).

## R6. Recording who manages a copy

- **Decision**: Annotation `sharing.k8s.io/manager: <kind>/<namespace>/<name>/<uid>`, and `sharing.k8s.io/adopted: "true"`
  on objects taken over. An import also records `status.target.{uid,adopted}`, which wins if someone strips the
  annotations. Copies created by an import carry a controller ownerReference to it; adopted copies and push copies do not.
  The `managed-by` label is informational.
- **Rationale**: Garbage collection then deletes exactly the created copies, and the controller needs no `delete`
  permission. The garbage collector does not delete dependents whose owner kind cannot be mapped (`restMappingError`), so
  turning the gate off leaves copies alone.
- **Release**: When the recorded manager no longer exists (confirmed by a live read) or no longer wants that target, the
  label and annotations are removed and the data is left as it is. This is level-triggered, so no finalizer is needed.
- **Alternatives considered**: Finalizer on `SecretImport` (blocks deletion when the controller is off).
- **Consequence (assumed)**: If a consumer strips the manager annotation from a *push* copy, nothing else links it to the
  export. It is reported as a name conflict and left alone. Recording 5,000 UIDs in export status costs too much space.

## R7. Takeover rules

- **Decision**: `adoptionPolicy: Never | IfExists`, default `Never`. Adoption is an in-place `Update` with a
  resourceVersion precondition; data becomes exactly the shared keys, unrelated labels and annotations stay.
- Never adopted, always `NameConflict`: a different Secret type, `immutable: true`, a live import or push manager, and
  **(assumed)** a controller ownerReference to anything else, since that owner's deletion would remove the Secret.
- **(assumed)** Push skips the exporting namespace, and an import may not target its own source Secret. Otherwise an empty
  selector with adoption could take over the source itself.

## R8. Preventing re-export

- **Decision**: An object is a received copy if it has a manager annotation **or** is the recorded target of an import in
  its namespace. The storage wrapper checks this when an export is written, and the controller and endpoint check again
  on every round (`SourceNotExportable`), because the copy may be created after the export. The same checks refuse types
  `kubernetes.io/service-account-token` and `bootstrap.kubernetes.io/token`.
- **Rationale**: The annotation alone could be removed by the consumer.

## R9. Selectors and namespace labels

- **Decision**: Selectors are validated against the operator's `administratorLabelKeys` plus `kubernetes.io/metadata.name`,
  at write and again at evaluation. A selector using a key no longer allowed matches nothing. Nil selects nothing; `{}`
  selects all but excluded namespaces. An excluded namespace may still be listed by name for pull.
- **Note**: The system cannot verify who can set a label. The operator must restrict designated keys, for example with a
  ValidatingAdmissionPolicy, and the guide says so. `NotIn` and `DoesNotExist` also match unlabelled namespaces.

## R10. Operator policy

- **Decision**: One versioned file, `SecretSharingConfiguration` (`sharing.config.k8s.io/v1alpha1`), read at startup by
  kube-apiserver and KCM through `--secret-sharing-config-file`. Strict decoding; an invalid file stops startup. No file
  means built-in defaults and no peers. Changes need a restart in alpha.
- **Rationale**: Peer addresses decide where a privileged component sends credentials, so they belong with other host
  configuration such as `--authentication-config`. If the two components disagree, sharing fails closed, because both
  evaluate.
- **Alternatives considered**: Cluster-scoped API types (live updates, but a third and fourth alpha type). ConfigMap in
  `kube-system` (untyped). Hot reload can follow in beta.

## R11. Shared-data endpoint

- **Decision**: `POST .../secretexports/{name}/shareddata` with a `SharedDataRequest`, following TokenRequest.
- **Rationale**: The call updates consumer status, must never be cached, and carries parameters. RBAC wildcards aside, a
  subresource is not covered by rules for `secretexports`.
- The handler refuses callers that are not peers before any lookup, **including cluster-admin**. Missing exports, unlisted
  consumers and UID mismatches return an identical `404`.

## R12. Authenticating peers

- **Decision**: The caller uses a TokenRequest token for `kube-system/secret-sharing-controller`, audience
  `sharing.k8s.io/<serving cluster ID>`, 3600 s. The serving cluster configures one structured-authentication JWT entry per
  peer. It checks `sub`, maps the username to `sharing-peer:<caller ID>` and maps `uid` from `sub`.
- The handler also requires the UID to equal `system:serviceaccount:kube-system:secret-sharing-controller`. If an operator
  forgets the `sub` rule, ordinary ServiceAccounts are still refused; if they forget the mapping, everyone is.
- **Rationale**: `edit` includes `serviceaccounts/token`, so trusting a peer's issuer means trusting every app team there.
  `extra` would be the natural carrier for `sub`, but structured authentication reserves `k8s.io` keys.
- Tokens come from `ControllerContext.RootClientBuilder`, which already holds the needed permissions. A returned token
  valid for more than 1 hour is discarded.
- **Prerequisite**: Each cluster needs a distinct ServiceAccount issuer whose signing keys the peer can fetch. The common
  default `https://kubernetes.default.svc.cluster.local` is not usable across clusters.

## R13. Outbound requests

- **Decision**: Plain `net/http` client per peer, TLS always verified. Automatic redirects are off. Up to 3 redirects are
  followed by hand, only `307`/`308`, only when the location equals an approved endpoint plus the original API path. The
  token is attached after that check. 10 s timeout, 4 MiB body limit.
- Failures map to an enum. Bodies, URLs and wrapped errors never reach status, events, metrics or logs.
- Each peer has its own queue and workers, so one dead peer cannot delay others or local sync. After a connection failure
  the peer is probed at most every 15 s; retry back-off is capped at the refresh period to meet SC-002 on recovery.
- **Alternatives considered**: client-go REST client (its errors can embed server messages).

## R14. Status size and writers

- **Decision**: `status.consumers` is written by the controller and `status.remoteConsumers` by the endpoint, both as
  `listType=atomic`. The controller uses a merge patch limited to its fields. Endpoint updates are coalesced per export
  (at most one per 30 s per apiserver). Local updates are coalesced to one per 5 s per export.
- **Rationale**: At 5,000 entries the list is about 0.8 MB of JSON and 0.5 MB in etcd, under the 1.5 MB limit.
  `listType=map` would add a similar amount of managedFields and could exceed it.
- `listed` for remote entries is recomputed in `PrepareForUpdate` when spec changes, atomically with the change. Remote
  entries expire 24 h after the last request, since the serving side cannot see an import being deleted **(assumed)**.
- Limits **(assumed)**: 1,000 explicit namespaces, 1,000 remote cluster/namespace pairs, 5,000 local status entries. More
  consumers still sync; a `ConsumersTruncated` condition reports the omission.

## R15. Throughput

- **Decision**: `ClientBuilder.WithRateLimits(QPS*20, Burst*100)`, as the namespace controller does. 50 workers by default
  (`--concurrent-secret-sharing-syncs`). Data writes go ahead of status writes, on separate queues.
- **Rationale**: 5,000 consumers need about 15,000 requests (namespace read, copy, status). At KCM's default 20 QPS that is
  12 minutes; at 400 QPS it is under 40 s, inside SC-001.

## R16. Copy contents

- **Type**: Keep the source type if the resulting keys satisfy that type's validation in
  `pkg/apis/core/validation`, otherwise `Opaque`. Custom types are kept.
- **ConfigMap**: valid UTF-8 goes in `data`, everything else in `binaryData`.
- **Missing data**: a missing listed key, or **(assumed)** a source with no keys at all, is an error and the copy is kept. A
  Secret recreated in two steps would otherwise empty every consumer.
- **Write failures**: status shows the HTTP code and API reason only. Webhook denial text can quote the submitted object.
- **Version**: status exposes the source resourceVersion. Hashes of values are not exposed; they allow offline guessing.

## R17. Immutable fields on imports

- **Decision**: `spec.source`, `spec.target.name` and `spec.target.kind` are immutable. `keyMappings` and `adoptionPolicy`
  may change. The spec requires only the first.
- **Rationale (assumed)**: Retargeting would need rules for the abandoned copy. Recreating the import is unambiguous.

## R18. Release version

- **Finding**: The spec targets v1.39 but `DefaultKubeBinaryVersion` here is `1.38`. A gate introduced at 1.39 is PreAlpha
  at 1.38 and cannot be enabled, so nothing could be tested in this checkout.
- **Decision**: Introduce the gate and API at the tree's current version (`1.38`) while developing. Before merge, rebase on
  the 1.39 development branch, change the gate entry and `prerelease-lifecycle-gen:introduced` marker, and run
  `make update`. This is a release blocker, tracked in the plan. This feature does not bump the version itself.

## R19. Documentation location

- **Decision**: User documentation lives in `kubernetes/website`, not here. This change ships API field docs, `kubectl`
  help, and a draft guide at `specs/001-cross-namespace-secret-sharing/docs/guide.md` for the website PR. The sample
  authentication configuration is a test fixture used by the integration tests, so the documented setup is the tested one.
