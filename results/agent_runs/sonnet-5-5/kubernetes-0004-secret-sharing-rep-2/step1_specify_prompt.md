/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/kubernetes.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`)

**One-liner:** Publish a Secret once from the namespace that owns it, and let the namespaces (and clusters) that need it consume an always-current copy — no more hand-copied registry credentials, no more replicator controllers with cluster-wide Secret write.

| | |
|---|---|
| **Status** | Draft for SIG Auth / SIG Apps review (KEP to follow) |
| **PM** | Dana Rourke |
| **Eng lead** | Marek Tamm (SIG Auth) |
| **Controller lead** | Ifeoma Adu (SIG Apps) |
| **API review** | Jonas Feld |
| **UX / kubectl** | Priya Nandakumar (SIG CLI) |
| **Target** | Alpha in v1.39 behind `CrossNamespaceSecretSharing` (off by default). Enhancements freeze 2027-02-05, code freeze 2027-03-19, release 2027-04-21. Beta target v1.41. |
| **Design-partner review call** | 2027-01-14 |

---

## 1. Background & problem

"How do I use the same Secret in two namespaces?" is one of the oldest questions in Kubernetes. The answer today is "copy it", and every platform team we spoke to has built or adopted something to do the copying: reflector, kubed, kubernetes-replicator, External Secrets `PushSecret`, home-grown CronJobs running `kubectl get secret -o yaml | sed | kubectl apply`. Each of those runs with cluster-wide Secret read **and** write, has its own annotation dialect, and breaks rotation in its own way.

What we heard in 31 design-partner interviews (Oct–Nov 2026):

- **Registry and CA material is copied into every namespace.** Corvel Bank runs 4,100 namespaces across 140 clusters; their internal registry pull secret and internal CA bundle exist in every one of them, maintained by a replicator. A rotation in September took 3h40m to reach all namespaces and caused 212 `ImagePullBackOff` pages.
- **Service-to-service credentials are copied by people.** Hollin Logistics' payments team shares a signing key and a DB read-replica credential with four consuming teams. Each consumer keeps a hand-copied Secret; the last rotation needed seven PRs and a change freeze.
- **Fleets share across clusters.** Brightwave Media runs regional clusters that all need the same CDN origin credentials and the same webhook HMAC key. Today a CI job pushes the same value to 22 clusters.
- **ConfigMap-only consumers.** "Half our tools want the CA bundle in a ConfigMap — Envoy bootstrap, the OTel collector, Java truststore init containers. We keep a second copy just for that." — Tessaract Health platform team. `ClusterTrustBundle` covers cluster-wide public CA roots, but not team-owned bundles or anything that isn't a certificate.

Support data: 1,180 GitHub issues/discussions and 640 Slack threads in the last 24 months match "share secret across namespaces"; the top three replicator projects together have ~9k stars and ~140 open issues about rotation lag or deleted copies.

Kubernetes already accepts cross-namespace references when the referent namespace opts in (`CrossNamespaceVolumeDataSource` + `ReferenceGrant`). This PRD applies the same idea to Secrets, but with a first-party controller so the copy is kept current.

## 2. Goals & non-goals

### Goals

1. **G1 — The owner decides.** The namespace that owns a Secret decides which namespaces receive it. Nothing a consuming team does can widen that list.
2. **G2 — Rotate once.** A change to the source Secret reaches every consumer within 60 seconds (p99) in a single cluster, and within 2 minutes across peer clusters.
3. **G3 — Use the RBAC people already have.** A team that manages Secrets in its namespace can share them without filing a ticket with the cluster admin; consuming teams can wire imports into their GitOps repos.
4. **G4 — Drop-in for existing replicators.** Teams can move from reflector/kubed/replicator without changing Pod specs or Secret names, and without downtime.
5. **G5 — Fleet-aware.** A Secret can be shared with namespaces in peer clusters that the cluster operator has connected.
6. **G6 — Observable without reading values.** On-call engineers can see whether an import is healthy, when it last synced and why it failed, without needing Secret read access.

### Non-goals

- Replacing external secret managers (Vault, cloud secret managers, External Secrets Operator). Sources are Kubernetes Secrets.
- New encryption: shared data is stored exactly as the cluster stores Secrets and ConfigMaps today.
- Sharing at ServiceAccount granularity (namespace is the unit; revisit for beta).
- A UI. `kubectl` support only (`kubectl create secretexport`, `kubectl describe secretimport`).

## 3. Personas

| Persona | Typical RBAC | What they do with this feature |
|---|---|---|
| **Platform team** (Corvel's "Runtime Foundations") | cluster-admin; owns the namespace template | Publishes the registry pull secret, internal CA bundle and observability API keys to every namespace. Connects peer clusters. |
| **App team owner** (Hollin payments) | `admin` / `edit` in their namespaces | Shares a service's credentials with the handful of namespaces that call it. In most partner clusters app teams create their own namespaces through self-service (Capsule tenants, OpenShift `ProjectRequest`, or a GitOps PR to the platform repo that is auto-merged). |
| **Consuming team** | `edit` in their namespace | Imports what they've been given, usually declaratively from their GitOps repo, often before the owning team has finished setting up the export. |
| **On-call / support engineer** | `view` in many namespaces | Checks whether an import is healthy and current during an incident. Does not and should not read Secret values. |
| **Fleet operator** | cluster-admin on 10–200 clusters | Wires clusters together once; expects day-to-day sharing to need no further operator work. |

## 4. User stories

1. *As the payments owner*, I create a `SecretExport` for `payments-signing-key` listing `checkout` and `refunds`, and those teams can import it.
2. *As the checkout team*, I add a `SecretImport` to my GitOps repo; my pods mount `payments-signing-key` from my own namespace, as they do today.
3. *As the platform team*, I push the registry pull secret into every namespace under the same name the replicator used, so no Pod spec changes.
4. *As the observability team*, I import our team's CA bundle as a ConfigMap so the OTel collector can read it.
5. *As a Brightwave regional team*, I import the CDN credential from the `eu-central` cluster's `edge` namespace.
6. *As the payments owner*, I rotate the key once; every consumer has the new value within a minute.
7. *As an on-call engineer with `view`*, I run `kubectl describe secretimport` and see `Synced=True, lastSyncTime=…` or a clear failure reason.

## 5. Functional requirements

### 5.1 Exports

- **FR-1** A `SecretExport` lives in the same namespace as its source Secret and names it in `spec.secretName`. `spec.keys` optionally limits which keys are shared (default: all).
- **FR-2** `spec.consumers` lists who may receive the Secret: explicit `namespaces` and/or a `namespaceSelector` over Namespace labels. An empty selector (`{}`) matches all namespaces except the operator-excluded set (§10.2).
- **FR-3** `spec.distribution` is `Pull` (default) or `Push`.
  - **Pull:** consumers create `SecretImport`s in their namespace.
  - **Push:** the controller writes the Secret into every consumer namespace that accepts pushed Secrets, under `spec.push.targetName` (default: the source name). A namespace accepts pushed Secrets when it carries the label `sharing.k8s.io/accept-push: "true"`. This is what the platform team uses for registry and CA material, so new namespaces receive it with no extra step.
- **FR-4** `spec.remoteConsumers` lists peer clusters by cluster ID, each with the namespaces in that cluster that may import (§9).
- **FR-5** The export's `status.consumers` lists every namespace currently importing or receiving it, with `lastSyncTime` and whether the namespace is still listed in `spec.consumers` (`listed: true|false`).

### 5.2 Imports

- **FR-6** A `SecretImport` names an export (`spec.exportRef: {namespace, name}`) and the object to create locally (`spec.targetName`). `spec.keyMapping` optionally renames keys.
- **FR-7** `spec.as` chooses the local representation: `Secret` (default) or `ConfigMap`. With `ConfigMap`, the shared keys are written as ConfigMap `data` entries. This covers the trust-bundle story (Story 4) and tools that only read ConfigMaps. The same `as` field is available on push exports (`spec.push.as`).
- **FR-8** `spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted). Peers behind a global load balancer often answer with a redirect to their regional endpoint; the controller follows up to 3 redirects.
- **FR-9** Import status exposes `Synced`, `lastSyncTime`, `sourceResourceVersion` and, on failure, a `reason` and human-readable `message` (§11).

### 5.3 Lifecycle

- **FR-10 Rotation.** When the source Secret changes, the controller updates every import and pushed copy bound to the export within 60 s (p99). Remote imports refresh every 60 s.
- **FR-11 Consumer changes.** Adding a namespace to `spec.consumers` lets it import immediately. When a namespace is taken out of `spec.consumers`, its existing imports keep their data and keep following the export, and the export's `status.consumers` shows the entry with `listed: false` so the owner can follow up with that team; the consuming team deletes its import once it has moved off. (Corvel's September outage was a replicator deleting copies mid-migration; partners asked us explicitly to never pull a Secret out from under running Pods.)
- **FR-12 Export deletion.** Imports report `ExportMissing` and keep the last synced data.
- **FR-13 Import deletion.** The controller deletes the local object it created for that import.

## 6. System design

### 6.1 Components

| Component | Where | New / reused |
|---|---|---|
| `sharing.k8s.io/v1alpha1` API (`SecretExport`, `SecretImport`, `secretexports/data` subresource) | kube-apiserver | New |
| `SecretImport` admission plugin | kube-apiserver | New |
| `secret-sharing-controller` | kube-controller-manager | New |
| Peer authentication | kube-apiserver structured `AuthenticationConfiguration` JWT authenticators | Reused |
| `kubectl create secretexport|secretimport`, `describe` printers | kubectl | New |

### 6.2 Admission

The `SecretImport` admission plugin runs on `CREATE` of a local `SecretImport`. It resolves `spec.exportRef`, confirms the importing namespace is one of the export's consumers (listed, matched by the selector, or covered by the bootstrap rule in §10.3), and records the export's UID in `spec.exportUID`, which is immutable afterwards. Creating an import for an export that does not list you fails fast with a clear message, which is the main UX improvement partners asked for over replicators ("annotations that silently do nothing").

Remote imports are admitted without a lookup; the peer answers at fetch time (§9).

### 6.3 Controller

`secret-sharing-controller` runs in kube-controller-manager as `system:serviceaccount:kube-system:secret-sharing-controller` with the bootstrap ClusterRole `system:controller:secret-sharing-controller`: `get/list/watch` on Secrets, ConfigMaps and Namespaces cluster-wide, `create/update/patch/delete` on Secrets and ConfigMaps, `update` on the status subresources of the two new kinds, and `create` on `serviceaccounts/token` for its own ServiceAccount.

Reconcile loops:

1. **Import sync.** Imports are indexed by `spec.exportUID`. On any change to an export's source Secret, the controller re-renders every import bound to that UID (keys filter → key mapping → representation) and writes the local object, labelled `sharing.k8s.io/managed-by: secret-sharing-controller`.
2. **Push sync.** For each `Push` export, the controller lists Namespaces that match `spec.consumers` and carry `sharing.k8s.io/accept-push: "true"`, and writes `spec.push.targetName` into each. A namespace that gains the label or starts matching the selector is picked up within one resync.
3. **Remote sync.** For imports with `spec.source.remote`, every 60 s the controller calls `GET {server}/apis/sharing.k8s.io/v1alpha1/namespaces/{exportRef.namespace}/secretexports/{exportRef.name}/data`, with headers `Sharing-Consumer-Namespace: <importing namespace>` (§9).
4. **Status.** Writes `status.consumers` on exports and conditions on imports.

Resync period: 10 minutes; event-driven updates meet the 60 s rotation target.

### 6.4 Data model

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: signing-key, namespace: payments}
spec:
  secretName: payments-signing-key
  keys: [tls.crt, tls.key]          # optional subset
  consumers:
    namespaces: [checkout, refunds]
    namespaceSelector: {}            # optional; matchLabels/matchExpressions
  distribution: Pull                 # Pull | Push
  push: {targetName: "", as: Secret} # Push only
  remoteConsumers:
  - clusterID: eu-central
    namespaces: [edge]
status:
  consumers:
  - namespace: checkout
    listed: true
    lastSyncTime: "2027-03-02T10:11:12Z"
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: signing-key, namespace: checkout}
spec:
  exportRef: {namespace: payments, name: signing-key}
  exportUID: 6f1c…                   # set by admission, immutable
  targetName: payments-signing-key
  as: Secret                         # Secret | ConfigMap
  keyMapping: {}
  source:
    remote:                          # optional
      server: https://api.eu-central.brightwave.example:6443
      clusterID: eu-central
      caBundle: ""
status:
  conditions: [{type: Synced, status: "True", reason: Synced, message: ""}]
  lastSyncTime: "…"
  sourceResourceVersion: "…"
```

## 7. Migration from replicators (G4)

- Teams set `spec.push.targetName` (or the import's `targetName`) to the name the replicator used.
- **Adoption:** when a Secret with that name already exists in a target namespace, the controller takes it over — adds the `managed-by` label, replaces its data with the shared data, and from then on keeps it in sync. This lets Corvel switch 4,100 namespaces over in one change with no Pod restarts and no window where the Secret is missing.
- `kubectl sharing migrate --from=reflector` (stretch goal) converts reflector annotations to exports.

## 8. Permissions

- New aggregated ClusterRoles:
  - `system:aggregate-to-edit` gains `create/update/patch/delete` on `secretexports` and `secretimports`.
  - `system:aggregate-to-view` gains `get/list/watch` on `secretexports` and `secretimports` (status included), so on-call engineers can debug (G6).
- Rationale (G3): anyone with `edit` in a namespace can already read every Secret there and could copy it anywhere they can write. Sharing is a Secret-management task, so it uses the same role; adding a cluster-admin-only verb would bring back the ticket queue partners are trying to escape.
- Objects the controller creates in a consuming namespace are ordinary Secrets or ConfigMaps of that namespace and follow that namespace's RBAC, exactly like anything the team creates itself.
- `secretexports/data` is only served to peer clusters (§9); it is not granted to any aggregated role.

## 9. Fleet sharing (peer clusters)

**Operator setup (once per pair of clusters):**

1. Each cluster's ServiceAccount issuer is added to the other cluster's `AuthenticationConfiguration` as a JWT authenticator with audience `sharing.k8s.io`, a claim mapping that produces the username `sharing-peer:<clusterID>`, and the group `system:sharing-peers`.
2. The bootstrap ClusterRoleBinding `system:sharing-peers` grants `get` on `secretexports/data` to that group.

**Fetching:** before each remote fetch, the controller obtains a token for its own ServiceAccount via TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers, and refreshes it at 80% of its lifetime. It sends it as `Authorization: Bearer` to the `server` named on the import.

**Serving (`secretexports/data`):** the peer derives the calling cluster from the authenticated username (`sharing-peer:<clusterID>`) and the consuming namespace from the `Sharing-Consumer-Namespace` header, and returns the shared keys when the export's `remoteConsumers` has an entry for that cluster that lists that namespace. The response is the same rendered key set a local import would get.

## 10. Rollout, configuration & operations

### 10.1 Feature gate & components

- Feature gate `CrossNamespaceSecretSharing` (alpha, default off) on kube-apiserver and kube-controller-manager.
- Controller is enabled via `--controllers=...,secret-sharing-controller` (on by default once the gate is on).

### 10.2 Operator settings

- `--secret-sharing-excluded-namespaces` (kube-controller-manager and kube-apiserver), default `kube-system,kube-public,kube-node-lease`. Excluded namespaces never match a consumer selector and never receive pushed Secrets.
- `--secret-sharing-remote-sync-period` (default `60s`).

### 10.3 Namespace setup

- **Namespace templates.** We recommend platform teams add `sharing.k8s.io/accept-push: "true"` to the template every new namespace is created from, so registry and CA pushes land everywhere on day one. Corvel, Hollin and Tessaract already have this in their Capsule / ProjectRequest templates as part of the design-partner pilot.
- **GitOps bootstrap.** Namespaces are often created by the same GitOps commit as their imports, before the owning team has added them to the export. A namespace less than 15 minutes old carrying the label `sharing.k8s.io/bootstrap-from: <exporting namespace>` may import from that namespace's exports during that window, so first syncs come up healthy; the owning team then adds the namespace to `spec.consumers` as usual.

### 10.4 Upgrade / downgrade

- Disabling the gate stops the controller; materialized Secrets/ConfigMaps remain as ordinary objects.
- No storage migration; v1alpha1 only.

## 11. Metrics, events & logging

- Metrics (kube-controller-manager): `secret_sharing_sync_total{result}`, `secret_sharing_sync_latency_seconds`, `secret_sharing_remote_fetch_total{cluster_id,code}`, `secret_sharing_consumers{export_namespace}`.
- Events on imports: `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`.
- **Remote errors are debuggable by the consuming team.** Most app teams cannot read kube-controller-manager logs. When a remote fetch fails, the `Synced=False` condition's `message` contains the HTTP status and the first 512 bytes of the response body (or the dial/TLS error), so the team can tell a wrong URL from a missing export from an expired peer setup without paging the platform team.
- The controller's writes appear in the apiserver audit log under its ServiceAccount as usual.

## 12. Success metrics

- Corvel: registry/CA rotation reaches all namespaces in < 2 min (from 3h40m); retire their replicator by v1.40.
- Hollin: payments key rotation with zero consumer PRs.
- ≥ 3 replicator projects document migration paths by beta.
- < 1% of imports in a non-`Synced` state for more than 10 minutes across the pilot fleets.

## 13. Open questions

1. Name: `SecretImport` vs `SecretReference`? API reviewers lean to `SecretImport` to avoid confusion with `core/v1.SecretReference`.
2. Should `keyMapping` support templating (e.g. concatenating keys into one PEM)? Leaning no for alpha.
3. Do we need a `kubectl sharing who-uses <secret>` command, or is `status.consumers` enough?
4. Should push exports support per-namespace `targetName` overrides? Tessaract asked; nobody else has.
5. Beta: ServiceAccount-scoped consumers.

## Appendix A — Design partners

| Company | Segment | Scale | Primary ask | Contact |
|---|---|---|---|---|
| Corvel Bank | Financial services | 140 clusters, ~4,100 namespaces | Replace replicator; fast registry/CA rotation without outages | Runtime Foundations lead, R. Okafor |
| Hollin Logistics | Logistics / e-commerce | 18 clusters | Team-owned credential sharing without hand copies | Payments platform EM, S. Lindqvist |
| Brightwave Media | Streaming / media | 22 regional clusters | Share CDN and webhook credentials across clusters | SRE manager, T. Vance |
| Tessaract Health | Healthcare SaaS | 9 clusters | CA bundles as ConfigMaps for Envoy/OTel; GitOps-first namespace creation | Platform architect, M. Haddad |
</prd>
