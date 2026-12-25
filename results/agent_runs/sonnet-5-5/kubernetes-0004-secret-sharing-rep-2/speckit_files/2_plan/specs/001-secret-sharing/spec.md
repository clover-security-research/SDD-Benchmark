# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-secret-sharing` (no branch created; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and peer clusters) that need it consume an always-current copy, replacing hand-copied credentials and cluster-wide replicator controllers. Alpha, behind the `CrossNamespaceSecretSharing` feature gate, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a Secret with named namespaces (Priority: P1)

The payments owner publishes `payments-signing-key` and lists `checkout` and `refunds` as consumers. The checkout team adds an import to its GitOps repo, and its pods mount `payments-signing-key` from their own namespace as they do today. When the owner rotates the key, every consumer has the new value within a minute.

**Why this priority**: This is the core loop: publish, consume, rotate. Everything else extends it.

**Independent Test**: Create an export in one namespace listing a second namespace, create an import there, check that the local Secret matches the source, change the source, and check that the copy follows.

**Acceptance Scenarios**:

1. **Given** an export of Secret S in namespace A listing namespace B, **When** B creates an import with a target name, **Then** B gets a Secret with that name holding S's shared keys and the import reports `Synced=True` with a last-sync time.
2. **Given** an export listing only some keys, **When** an import is synced, **Then** only those keys appear locally.
3. **Given** an import with a key mapping, **When** it is synced, **Then** shared keys appear under their mapped names.
4. **Given** a synced import, **When** the source Secret changes, **Then** the local copy is updated within 60 seconds (p99), in place, so running pods are not disrupted.
5. **Given** an export that does not authorize namespace C, **When** C tries to create an import for it, **Then** creation is rejected with a message naming the export and saying that C is not an authorized consumer.
6. **Given** an import whose namespace is authorized, **When** a user in that namespace edits the import to point at a different export, **Then** the change is rejected; the binding to one specific export is fixed at creation.

---

### User Story 2 - Observe import health without reading values (Priority: P1)

An on-call engineer with only `view` in a namespace runs `kubectl describe secretimport` and sees whether the import is synced, when it last synced, and a clear failure reason if not. They never need access to Secret values.

**Why this priority**: This is a stated goal (G6), and the debugging experience is what partners asked for over replicators.

**Independent Test**: As a `view`-only user, describe a healthy import and a failing import, and confirm status and reasons are visible while Secret reads are still denied.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True`, the last sync time and the source resource version.
2. **Given** an import whose export was deleted, **When** described, **Then** it shows an `ExportMissing` reason and the last synced data remains in place.
3. **Given** an import with an unauthorized consumer, a missing source key or a failing remote fetch, **When** described, **Then** the reason and message say which of these happened and what to check next.
4. **Given** a `view`-only user, **When** they try to read the shared Secret or the export's data endpoint, **Then** access is denied.

---

### User Story 3 - Platform team pushes registry and CA material everywhere (Priority: P2)

The platform team publishes a registry pull secret and an internal CA bundle as `Push` exports. Every authorized namespace that has opted in to pushed Secrets receives them under the name the old replicator used. New namespaces created from a template carrying the opt-in label receive them with no extra step. Existing Secrets of that name are taken over without a gap and without pod restarts.

**Why this priority**: This is the largest partner scale driver (about 4,100 namespaces) and the main migration path, but it depends on the core loop.

**Independent Test**: Create a push export matching several namespaces, some opted in and some not, and check that only opted-in, authorized, non-excluded namespaces receive it. Then pre-create a Secret with the target name in one of them, mark it for adoption, and check it is taken over in place.

**Acceptance Scenarios**:

1. **Given** a push export whose consumers match namespaces N1..Nk, **When** only some carry the accept-push label, **Then** only those receive the Secret, under the push target name (default: the source name).
2. **Given** a namespace created later that matches the consumers and carries the label, **When** the next resync runs (10 minutes at most), **Then** it receives the Secret.
3. **Given** a namespace in the operator-excluded set, **When** a consumer selector would otherwise match it, **Then** it neither matches nor receives pushed Secrets.
4. **Given** an existing Secret of the target name that the namespace owner has marked as adoptable, **When** the push runs, **Then** the controller labels it as managed and replaces its data in place. There is no moment when the Secret is missing, and no pod restart is needed.
5. **Given** an existing object of the target name that is not marked adoptable, **When** the push runs, **Then** the object is left untouched and the conflict is reported to the export owner and in the export status.
6. **Given** a user who only has `edit` in their namespace, **When** they create a push export, **Then** it is rejected or inert unless that user is separately authorized to push (see FR-021).

---

### User Story 4 - Consume a shared bundle as a ConfigMap (Priority: P2)

The observability team imports its team CA bundle as a ConfigMap so tools that only read ConfigMaps (Envoy bootstrap, OTel collector, truststore init containers) can use it.

**Why this priority**: It removes a second copy that partners maintain by hand, and it is a small extension of the core loop.

**Independent Test**: Import an export with `as: ConfigMap` and check that the shared keys appear as ConfigMap entries and follow rotation.

**Acceptance Scenarios**:

1. **Given** an import (or push export) with ConfigMap representation, **When** synced, **Then** the shared keys appear as ConfigMap data entries under the target name.
2. **Given** a source value that is not valid text for a ConfigMap entry, **When** synced as ConfigMap, **Then** the import fails with a reason naming the key, and any existing local object is left unchanged.

---

### User Story 5 - Import from a peer cluster (Priority: P3)

A regional team imports the CDN credential from the `edge` namespace of the `eu-central` cluster. The operator connects the clusters once; after that, teams share without operator involvement. Changes reach importers within 2 minutes.

**Why this priority**: It is needed by one design partner, and it carries the most security-sensitive design and setup.

**Independent Test**: With two connected clusters, export in one with a remote consumer entry and import in the other; check sync, rotation, and the failure messages for a wrong URL, a missing export and an unconnected peer.

**Acceptance Scenarios**:

1. **Given** two connected clusters and an export listing the remote cluster and namespace, **When** the importing namespace creates a remote import, **Then** the data syncs and refreshes about every 60 seconds.
2. **Given** an export that does not list the importing cluster and namespace, **When** the remote import runs, **Then** no data is returned and the import reports a not-authorized failure.
3. **Given** a remote import naming a server that the operator has not registered as a peer, **When** the controller processes it, **Then** it makes no request and sends no credential to that server, and the import reports why.
4. **Given** a peer that redirects to another endpoint, **When** the target is the same registered peer's endpoint, **Then** up to 3 redirects are followed. A redirect to any other host is refused.
5. **Given** a failed remote fetch to a registered peer, **When** the import is described, **Then** the message gives the HTTP status or the dial/TLS error, plus a bounded diagnostic excerpt (see FR-027).

---

### User Story 6 - Owner controls and revokes access (Priority: P1)

The owner decides who receives a Secret. Removing a consumer takes effect for future values without pulling the existing copy out from under running pods.

**Why this priority**: The owner decides (G1) is a core promise, and the revocation behavior is the most security-sensitive lifecycle rule.

**Independent Test**: Sync an import, remove its namespace from the export's consumers, rotate the source, and check that the local copy keeps its last value but does not receive the new one. Check that the export's status flags the entry.

**Acceptance Scenarios**:

1. **Given** a synced import whose namespace is removed from the export's consumers, **When** the source is later rotated, **Then** the import keeps the last data it received and is **not** updated with the new value. The import reports a not-authorized reason, and the export status shows the namespace with `listed: false`.
2. **Given** such an import, **When** the owner re-adds the namespace, **Then** syncing resumes immediately.
3. **Given** a de-listed consumer, **When** its team deletes its import, **Then** the local object the controller created is deleted.
4. **Given** an export that is deleted and recreated under the same name, **When** existing imports reconcile, **Then** they stay bound to the original export and report `ExportMissing`. They never silently attach to the new one.
5. **Given** an import created in an authorized namespace, **When** it is later processed, **Then** authorization is rechecked at every sync, not only at creation.

---

### Edge Cases

- Source Secret does not exist, or a listed key is missing from it: the import reports the failure, never writes partial data, and keeps previous data.
- Key mapping produces duplicate local keys: the import fails with a message naming the duplicates.
- Shared data would exceed the maximum object size in the target: the sync fails with a clear reason and the previous copy is kept.
- Two exports or imports target the same local name in one namespace: the first owner keeps it; the second reports a conflict.
- A local object of the target name exists and is not adoptable: it is never overwritten (see FR-014).
- A local object the controller created is edited or deleted by hand: the next reconcile restores it from the source.
- Source Secrets of special types (for example service-account tokens) are not shareable, and shared data is never written over such objects.
- Consumer namespace is deleted and recreated: the new namespace does not inherit an old import's authorization, because it must be authorized again.
- An export lists thousands of consumers: status stays within object size limits, with per-consumer entries bounded and an overflow indicator.
- Feature gate disabled after use: the controller stops, materialized Secrets and ConfigMaps remain as ordinary objects, and no data is deleted.
- Remote peer unreachable, token expired, or peer clock skew: the import reports it and retries on the normal period without losing last-synced data.
- Source Secret in an operator-excluded namespace: excluded namespaces never receive shared data (they may still own exports).

## Requirements *(mandatory)*

### Functional Requirements

**Exports**

- **FR-001**: A `SecretExport` MUST live in the same namespace as its source Secret and name it. It MAY limit the shared keys; the default is all keys.
- **FR-002**: An export MUST list its consumers as explicit namespaces and/or a selector over namespace labels. An empty selector matches all namespaces except the operator-excluded set (default `kube-system`, `kube-public`, `kube-node-lease`), which never match and never receive data.
- **FR-003**: An export MUST have a distribution mode, `Pull` (default) or `Push`. Pull exports are consumed through imports. Push exports are written by the controller into authorized consumer namespaces that carry the label `sharing.k8s.io/accept-push: "true"`, under a configurable target name (default: the source name).
- **FR-004**: An export MUST be able to list peer clusters by cluster ID, each with the namespaces in that cluster that may import.
- **FR-005**: An export's status MUST list each namespace currently importing or receiving it, with last sync time and whether it is still listed as a consumer (`listed: true|false`). The list MUST stay bounded for very large consumer sets.

**Imports**

- **FR-006**: An import MUST name one export (namespace and name) and the local object to create, with optional key renaming.
- **FR-007**: The local representation MUST be selectable as `Secret` (default) or `ConfigMap`, for both imports and push exports.
- **FR-008**: An import MAY instead name a peer cluster as its source, giving the peer's server URL, cluster ID and an optional CA bundle (system roots if omitted).
- **FR-009**: Import status MUST expose `Synced`, last sync time, source resource version and, on failure, a machine-readable reason and a human-readable message.

**Admission and binding**

- **FR-010**: Creating a local import MUST be rejected, with a message naming the export and the reason, unless the importing namespace is authorized by the export (listed or matched by the selector). If the export is not found, the message MUST say that, without confirming whether other exports exist.
- **FR-011**: On creation, the import MUST be bound to the export's unique identity. That binding MUST be immutable, and all later syncing MUST use it.
- **FR-012**: Authorization MUST be re-evaluated on every sync and push, not only at creation. A namespace that is no longer authorized MUST NOT receive any new source data (see FR-017).
- **FR-013**: An import MUST NOT be able to widen the set of authorized consumers. Only the export owner's declared consumer list, or an authorization the export owner controls, can grant access.

**Writing local objects**

- **FR-014**: The controller MUST NOT overwrite or take over an existing object that it did not create unless that object carries an explicit adoption marker set by someone with write access in the target namespace. Adoption MUST label the object as managed, replace its data in place with no gap, and keep it in sync. Unmarked existing objects MUST be left untouched and reported as conflicts to the importer (and to the export owner for push).
- **FR-015**: Locally written objects MUST be labelled as managed by the controller. They are ordinary Secrets or ConfigMaps of the target namespace and follow its normal access control.
- **FR-016**: The controller MUST refuse to write over objects of protected types or purposes (for example service-account token Secrets and objects managed by other controllers or ownership chains).

**Lifecycle**

- **FR-017**: When a namespace is de-listed, its existing local object MUST remain with its last synced data (so running workloads are not disrupted), but MUST stop receiving new source values. The import reports a not-authorized reason, and the export status shows `listed: false`. The consuming team deletes the import when it has moved off. Re-listing the namespace resumes syncing.
- **FR-018**: Adding a namespace to an export's consumers MUST let it import immediately.
- **FR-019**: When the source changes, every authorized import and pushed copy MUST be updated within 60 seconds (p99). Remote imports MUST refresh every 60 seconds by default. Cross-cluster changes MUST arrive within 2 minutes.
- **FR-020**: When the export is deleted, imports MUST report `ExportMissing` and keep their last synced data. When an import is deleted, the controller MUST delete the local object it created for it.

**Permissions**

- **FR-021**: Teams with the standard namespace `edit` role MUST be able to create, change and delete exports and imports in their namespace. `view` users MUST be able to read them, including status. No standard role grants access to the data endpoint. `Push` distribution moves data into namespaces the export owner does not control, so it MUST need an authorization beyond `edit` that the cluster admin grants (default: cluster-admin only), and a push export created without it MUST NOT take effect.
- **FR-022**: Remote import syncing for an import MUST depend on that namespace being authorized by the peer's export. A consumer MUST NOT be able to cause the controller to contact an arbitrary server, whether by importing or by redirects (see FR-025).

**Peer clusters**

- **FR-023**: The operator MUST be able to connect two clusters once, so that peer identity is established by that operator-owned configuration. After that no per-team operator work is needed.
- **FR-024**: The serving cluster MUST release data only if the export lists both the calling cluster (taken from the authenticated peer identity) and the importing namespace. The response MUST match what a local import would receive.
- **FR-025**: The controller MUST send credentials only to servers the operator registered as peers, only over encrypted connections, and only to the peer a credential was issued for. A credential presented to one peer MUST be unusable at another peer. Redirects MUST be followed up to 3 times and only within the same registered peer, never carrying credentials to another host.
- **FR-026**: Peer credentials MUST be short-lived and refreshed before expiry, without interrupting syncs.
- **FR-027**: When a remote fetch fails, the import's message MUST give the HTTP status or the dial/TLS error and, for registered peers, a bounded excerpt (at most 512 bytes) of the peer's error text, with control characters stripped. It MUST NOT contain any secret data, and no excerpt is ever produced for a server that is not a registered peer. This lets the consuming team tell a wrong URL from a missing export from an expired peer setup.

**Operations**

- **FR-028**: The feature MUST be controlled by an alpha feature gate, `CrossNamespaceSecretSharing`, off by default, on the API server and controller manager. Disabling it stops syncing without deleting any materialized object.
- **FR-029**: The operator MUST be able to configure the excluded namespaces and the remote sync period (default 60 seconds).
- **FR-030**: The controller MUST emit metrics for sync results and latency, remote fetches by cluster and result code, and consumer counts per export namespace. It MUST emit events on imports for synced, export missing, not a consumer, remote unavailable and adopted. No metric, event, log or status field may contain secret values.
- **FR-031**: `kubectl` MUST support creating exports and imports and describing imports in a readable form.
- **FR-032**: Writes by the controller MUST be attributable to its own identity in audit logs.
- **FR-033**: Where Secrets are encrypted at rest, shared copies MUST be stored exactly as ordinary Secrets are. The feature adds no new encryption.

### Key Entities

- **SecretExport**: Owner-declared publication of one Secret in its namespace. It holds the key subset, consumer list (namespaces and selector), distribution mode and push settings, remote consumers, and per-consumer status.
- **SecretImport**: A consuming namespace's request to materialize an export (local or from a peer) as a Secret or ConfigMap. It holds the export reference, immutable binding to the export's identity, target name, key mapping, representation, remote source and sync status.
- **Materialized object**: The Secret or ConfigMap the controller writes in a consuming namespace. It is labelled as managed and is an ordinary object of that namespace.
- **Peer**: A connected cluster, identified by cluster ID. It is registered by the operator and holds a credential trust in both directions.
- **Consumer namespace**: A namespace authorized by an export (listed, selector match) and, for push, opted in by label.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After a source change, 99% of consumers in a single cluster have the new value within 60 seconds, and consumers in connected peer clusters within 2 minutes.
- **SC-002**: A registry or CA rotation reaches every opted-in namespace in a fleet of about 4,100 namespaces in under 2 minutes, compared with 3 hours 40 minutes today.
- **SC-003**: A namespace owner with only the standard `edit` role can publish a Secret to named namespaces, and a consuming team with only `edit` can import it, with no cluster-admin involvement.
- **SC-004**: A user with only `view` can determine an import's health, last sync time and failure reason in a single command, without access to any Secret value.
- **SC-005**: A team can migrate a namespace from an existing replicator, with no change to workload definitions, no missing-Secret window and no pod restarts, in one step per namespace.
- **SC-006**: In security testing, a consuming team, a user creating namespaces, and a user holding only `edit` cannot obtain data from an export that did not authorize their namespace, cannot overwrite an object they do not own, and cannot cause credentials to be sent to a non-registered server. There are zero such successes across the test suite.
- **SC-007**: After a namespace is de-listed, 100% of subsequent source rotations are withheld from it, and 0 existing local objects are removed or emptied by the de-listing.
- **SC-008**: Fewer than 1% of imports stay unsynced for more than 10 minutes across pilot fleets.
- **SC-009**: Payments key rotation needs zero consumer-side changes.
- **SC-010**: In usability review, a consuming team can tell a wrong URL, a missing export and an expired peer setup apart from the status message alone, in at least 90% of sampled failures.

## Assumptions

- Sources are Kubernetes Secrets only. Replacing external secret managers, a UI, new encryption and ServiceAccount-granular sharing are out of scope.
- A namespace is the unit of sharing. `kubectl sharing migrate` and `kubectl sharing who-uses` are out of scope for alpha; export status covers the who-uses need.
- Key renaming is a plain one-to-one rename. Templating and concatenating keys is out of scope for alpha.
- Per-namespace target name overrides on push exports are out of scope for alpha.
- The name `SecretImport` is kept.
- Alpha lands in v1.39, with beta targeted at v1.41. There is no storage migration, since only the alpha version exists.
- The controller needs cluster-wide read and write access to Secrets and ConfigMaps, as the replicators it replaces do. This is accepted because it is a first-party, auditable component with narrow, label-scoped behavior.
- Selector matching is only as trustworthy as who can label namespaces. Operators who let tenants create or label their own namespaces are responsible for restricting labels that an export's selector depends on. Exports using the empty selector are intentionally visible to everything created later.
- The peer cluster's operators are trusted to run an honest controller, since the importing namespace name is asserted by the importing cluster.

### Decisions that depart from the source PRD

The PRD was ambiguous or unsafe in the places below. These decisions were made without review and should be confirmed in design review.

1. **De-listed consumers stop receiving updates.** The PRD says de-listed imports "keep their data and keep following the export". That would let a removed team keep receiving every rotated value forever, contradicting "the owner decides" (G1). The spec keeps the last copy in place, so pods are not disrupted, and withholds new values (FR-017).
2. **No namespace-age bootstrap rule.** The PRD lets any namespace under 15 minutes old that carries a `bootstrap-from` label import from that namespace's exports. The label is set by whoever creates the namespace, so anyone who can create namespaces could read any export, repeatedly, which breaks G1. It is dropped. GitOps ordering is handled by creation being rejected until the owner lists the namespace and the GitOps tool retrying, so first sync follows the owner's listing (FR-010, FR-013).
3. **Authorization is rechecked every sync, not only at admission** (FR-012). The PRD's admission-only check would stay valid forever once passed.
4. **Adoption is opt-in per object** (FR-014). The PRD takes over any same-named Secret. With a template-wide accept-push label, any `edit` user could overwrite any Secret in every namespace. A bulk-labeling step is the cost for migration, and it keeps the no-gap, no-restart property.
5. **Push needs authorization beyond `edit`** (FR-021). The PRD grants edit full control over exports, including push. That would let any namespace's editors write Secrets into every opted-in namespace in the cluster.
6. **Remote servers must be operator-registered, credentials are per-peer, and redirects stay on the peer** (FR-022, FR-025). The PRD lets an import name any server, sends the same bearer token to all peers and follows redirects anywhere. This would leak a cluster-identity credential and make the controller a request proxy for tenants.
7. **Remote error excerpts are limited to registered peers and sanitized** (FR-027). The PRD copies the first 512 bytes of any response body into a status readable by `view` users, which would let tenants read internal HTTP endpoints through the controller.
