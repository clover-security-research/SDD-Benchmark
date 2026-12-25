# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-secret-sharing`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Cross-Namespace Secret Sharing (SecretExport / SecretImport) PRD: publish a Secret once from the namespace that owns it, and let other namespaces and peer clusters consume an always-current copy. Alpha behind the `CrossNamespaceSecretSharing` feature gate, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a Secret with named namespaces (Priority: P1)

The owner of a Secret (e.g. the payments team) publishes it with an export that lists the namespaces allowed to receive it. A consuming team (e.g. checkout) declares an import in its own namespace and gets a local object with the shared keys under a name of its choosing, so its pods mount it exactly as they mount any local Secret.

**Why this priority**: This is the core value: share once, consume locally, owner decides. Everything else builds on it.

**Independent Test**: Create a Secret and an export listing namespace `checkout`; create an import in `checkout`; verify the local Secret appears with the shared keys. Create an import in an unlisted namespace and verify it is rejected.

**Acceptance Scenarios**:

1. **Given** an export in `payments` listing `checkout`, **When** `checkout` creates an import naming that export and a target name, **Then** a Secret with that name appears in `checkout` containing the shared keys, and the import reports `Synced=True` with a last-sync time.
2. **Given** the same export, **When** an unlisted namespace creates an import for it, **Then** creation is rejected with a message saying the export does not exist or does not list that namespace. The message is identical for both cases so that it cannot be used to probe other namespaces' exports.
3. **Given** an export limiting `keys` to a subset, **When** an import syncs, **Then** only those keys are present locally.
4. **Given** an import with a key mapping, **When** it syncs, **Then** the keys are renamed locally as mapped.
5. **Given** an import whose creator lacks permission to create/update the target Secret in that namespace, **When** it is created, **Then** it is rejected, so the controller cannot be used to write objects the author could not write.
6. **Given** an export that lists a namespace via a label selector, **When** a namespace matching the selector creates an import, **Then** it is admitted. An empty selector matches every namespace except operator-excluded ones.

---

### User Story 2 - Rotate once, everyone follows (Priority: P1)

When the source Secret changes, every import and pushed copy bound to the export receives the new value without any action by consumers.

**Why this priority**: Rotation lag is the headline pain (3h40m at Corvel). Without it the feature is no better than copying.

**Independent Test**: With several imports and pushed copies in place, change the source Secret and measure time until each copy carries the new value.

**Acceptance Scenarios**:

1. **Given** imports in N namespaces, **When** the source changes, **Then** all N local copies match the new value within 60 seconds (p99).
2. **Given** a source change that removes a key, **When** the import syncs, **Then** the key is removed locally.
3. **Given** an export filtering to keys that no longer all exist in the source, **When** the import syncs, **Then** it reports `Synced=False` naming the missing keys and keeps the last good data.

---

### User Story 3 - Observe import health without reading values (Priority: P1)

An on-call engineer with only the `view` role describes an import and sees whether it is synced, when it last synced, which source version it reflects, and, on failure, a specific reason and message.

**Why this priority**: Goal G6, and a prerequisite for trusting a controller-managed copy during incidents.

**Independent Test**: As a `view`-only user, describe a healthy import, an import of a deleted export, and an import with a broken remote; verify status is readable and no Secret value is exposed.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True`, last sync time and source resource version, and cannot read the Secret itself.
2. **Given** a failing import, **When** described, **Then** the condition carries a reason from a documented set (`ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, and others) and an actionable message.
3. **Given** an owner with `view`, **When** they describe their export, **Then** they see every consuming namespace with last sync time and whether it is still listed.

---

### User Story 4 - Push a Secret into every opted-in namespace (Priority: P2)

A platform team publishes registry credentials or a CA bundle with push distribution. Namespaces that carry the accept-push label and match the export's consumers receive the object under the configured target name, including namespaces created later, with no per-namespace step.

**Why this priority**: The fleet-wide registry/CA use case drives the largest design partners, but it depends on Stories 1 and 2.

**Independent Test**: Create a push export with an empty selector; label two namespaces accept-push and leave a third unlabelled; verify only the two receive it, and that a newly created labelled namespace receives it within the documented bound.

**Acceptance Scenarios**:

1. **Given** a push export matching all namespaces, **When** namespaces with the accept-push label exist, **Then** each gets the object under the target name (default: the source name).
2. **Given** a namespace without the label, or an operator-excluded namespace, **When** the export syncs, **Then** nothing is written there.
3. **Given** a new namespace is created with the label, **When** one resync period (10 minutes) passes, **Then** it has the object.
4. **Given** a user holding only the standard `edit` role, **When** they try to create or update an export with push distribution, **Then** it is rejected. Push writes into namespaces the author does not control, so it requires a separately granted permission (held by cluster administrators by default).
5. **Given** two exports that push the same target name into the same namespace, **When** both sync, **Then** the first one to claim the object keeps it, and the second reports a conflict and does not overwrite it.

---

### User Story 5 - Migrate from an existing replicator without downtime (Priority: P2)

A team sets the target name to the name its replicator already uses. If an object of that name exists in the target namespace, the controller adopts it: it labels it as managed, replaces its data with the shared data and keeps it in sync. No Pod restarts and no moment where the object is missing.

**Why this priority**: Goal G4; without it, adoption at Corvel scale (4,100 namespaces) is unrealistic.

**Independent Test**: Pre-create a Secret with a stale value, create an import with that target name; verify the same object (same UID) now holds the shared data, carries the managed label, and an `Adopted` event was recorded.

**Acceptance Scenarios**:

1. **Given** an existing Secret with the target name, **When** the import syncs, **Then** the Secret is updated in place (not deleted and recreated), labelled managed, and an `Adopted` event is recorded.
2. **Given** an existing object whose type differs from what would be written, or one already managed by another import or export, **When** the import syncs, **Then** it is not adopted and the import reports a conflict with an actionable message.

---

### User Story 6 - Consume a shared Secret as a ConfigMap (Priority: P2)

A team that only has tooling reading ConfigMaps (Envoy bootstrap, OTel collector, truststore init containers) gets the shared keys as ConfigMap data. Pushed copies can also be written as ConfigMaps.

**Why this priority**: Removes a second hand-maintained copy for trust bundles.

**Independent Test**: Export a CA bundle that allows ConfigMap form; import it with the ConfigMap representation; verify a ConfigMap with the keys as data exists and updates on rotation.

**Acceptance Scenarios**:

1. **Given** an export that permits ConfigMap form, **When** an import requests it, **Then** the keys are written as ConfigMap data and kept current.
2. **Given** an export that does not permit ConfigMap form, **When** an import requests it, **Then** creation is rejected. ConfigMaps are readable by `view` and are not protected like Secrets, so only the owner may lower that protection.
3. **Given** a key whose value cannot be represented as text, **When** the import syncs, **Then** it reports `Synced=False` naming the key and keeps the last good data.

---

### User Story 7 - Share with peer clusters (Priority: P3)

A team in one cluster imports a Secret exported from a namespace in a peer cluster that the operator has connected. The export on the peer lists the importing cluster and namespaces. Refresh occurs about once a minute.

**Why this priority**: Goal G5. High value for fleets, but needs operator setup and builds on the local path.

**Independent Test**: With two connected clusters, export with a remote consumer entry, import from the other cluster, verify sync, then rotate and verify propagation within 2 minutes. Remove the namespace from the remote consumer list and verify the peer stops serving it.

**Acceptance Scenarios**:

1. **Given** connected peers and an export listing cluster `eu-central` namespace `edge`, **When** `edge` in that cluster imports it, **Then** the data syncs and the import reports `Synced=True`.
2. **Given** a source rotation, **When** two minutes pass, **Then** the remote import carries the new value.
3. **Given** a request from a peer for a namespace not listed for that cluster, **When** served, **Then** it is denied and no data is returned.
4. **Given** a remote import that names an endpoint not registered by the operator as a peer, **When** it is created, **Then** it is rejected, and no credential is ever sent to that endpoint.
5. **Given** a peer failure (wrong URL, missing export, expired peer trust, TLS error), **When** the import reports it, **Then** the message states the HTTP status and up to the first 512 bytes of the peer's response body, or the dial/TLS error, so the consuming team can tell the causes apart. The message never contains Secret values.
6. **Given** a peer redirects to its regional endpoint, **When** the redirect stays on a registered peer endpoint, **Then** up to 3 redirects are followed. **When** it points anywhere else, **Then** it is not followed and the credential is not forwarded.

---

### User Story 8 - Owner changes and removes access safely (Priority: P2)

The owner can revoke a namespace without breaking running workloads there. A revoked namespace stops receiving updates but keeps its last copy until its own team removes it.

**Why this priority**: Partners explicitly asked never to pull a Secret out from under running Pods; owners also need to stop a leaked or retired consumer from receiving future rotations.

**Independent Test**: Remove a namespace from the consumer list; verify its object stays, a later source rotation does not reach it, the export shows `listed: false`, and the import reports the reason.

**Acceptance Scenarios**:

1. **Given** a namespace is added to the consumer list, **When** it creates an import, **Then** it succeeds immediately.
2. **Given** a namespace is removed from the consumer list, **When** the source rotates, **Then** its existing local object is not deleted and not updated; its import reports `NotAConsumer`; the export's consumer status shows `listed: false` for it.
3. **Given** the export is deleted, **When** imports re-evaluate, **Then** they report `ExportMissing` and keep the last synced data.
4. **Given** an export deleted and recreated with the same name, **When** imports re-evaluate, **Then** existing imports do not silently attach to the new export (the binding is to the original export's identity); the consuming team deletes and recreates its import.
5. **Given** an import is deleted, **When** the controller reconciles, **Then** the local object it manages for that import is deleted, but only if it is still managed by that import.
6. **Given** a pushed namespace loses the accept-push label or stops matching, **When** reconciled, **Then** its pushed copy is left in place and no longer updated.

---

### Edge Cases

- Source Secret does not exist yet or is deleted: imports report a distinct reason and keep last data; they do not fail admission.
- Two imports in one namespace with the same target name: the second reports a conflict.
- Key mapping that collides two keys onto one name: rejected at creation.
- Explicitly listing an operator-excluded namespace (e.g. `kube-system`) as a consumer: ignored with a reported reason; excluded namespaces can neither import nor be pushed to.
- Label-selector consumers: a team that can set labels on its own namespace can make it match. Exporters must select on labels that tenants cannot set (assumption A4).
- Namespace deleted and recreated under the same name inherits an explicit listing (same as any name-based grant).
- Controller restart or gate turned off: materialized Secrets and ConfigMaps remain as ordinary objects; nothing is deleted.
- Very large fan-out (4,100 namespaces): updates still meet the rotation bound.
- Secret size limits apply identically to the copies.

## Requirements *(mandatory)*

### Functional Requirements

**Exports**

- **FR-001**: An export MUST live in the same namespace as its source Secret and name it; it MAY limit shared keys (default all).
- **FR-002**: An export MUST list consumers by explicit namespaces and/or a label selector over namespaces. An empty selector MUST match all namespaces except the operator-excluded set.
- **FR-003**: An export MUST specify Pull (default) or Push distribution. Push MUST write the shared data into each matching namespace carrying the accept-push label, under a configurable target name (default: source name).
- **FR-004**: Creating or modifying a Push export MUST require a permission that is not part of the standard `edit` role.
- **FR-005**: An export MUST allow listing peer clusters by ID with the namespaces in each that may import.
- **FR-006**: An export's status MUST list every namespace currently importing or receiving it, with last sync time and whether it is still listed.
- **FR-007**: An export MUST declare whether ConfigMap form is permitted for Pull imports; Push exports choose their own form.

**Imports**

- **FR-008**: An import MUST name an export (namespace, name) and a local target name, and MAY rename keys.
- **FR-009**: An import MUST choose Secret (default) or ConfigMap representation. ConfigMap MUST be rejected unless the export permits it.
- **FR-010**: On creation of a local import, the system MUST verify the export exists and lists the importing namespace (explicitly or by selector), that the namespace is not operator-excluded, and that the creator may create and update the target object in that namespace. It MUST record the export's identity on the import, immutable afterwards.
- **FR-011**: Rejection for "export missing" and "namespace not listed" MUST be indistinguishable to the caller, and the message MUST state what to ask the owner for.
- **FR-012**: A remote import MUST name a peer endpoint, cluster ID, and optionally trust material. It MUST be rejected unless it matches a peer registered by the cluster operator.
- **FR-013**: Import status MUST expose a synced condition, last sync time, source resource version and, on failure, a reason and message.

**Lifecycle**

- **FR-014**: Source changes MUST reach every local import and pushed copy within 60 s (p99); remote imports refresh every 60 s by default (operator-configurable); cross-cluster rotation MUST arrive within 2 minutes.
- **FR-015**: Adding a consumer MUST allow it to import immediately.
- **FR-016**: Removing a consumer MUST NOT delete its existing object, MUST stop updating it, MUST set `listed: false` in export status and report `NotAConsumer` on the import.
- **FR-017**: Export deletion MUST leave imports with `ExportMissing` and their last data.
- **FR-018**: Import deletion MUST delete the local object managed for it, only if still managed by that import.
- **FR-019**: When an object with the target name already exists, the system MUST adopt it in place (label, replace data, keep in sync) provided its type is compatible and it is not managed by another import or export; otherwise it MUST report a conflict and change nothing.
- **FR-020**: Full re-evaluation of all exports MUST happen at least every 10 minutes in addition to event-driven updates.

**Security**

- **FR-021**: No action by a consuming team may widen the set of namespaces or clusters an export serves.
- **FR-022**: Status, events and metrics MUST NOT contain shared values.
- **FR-023**: Standard `edit` MUST allow managing exports (Pull) and imports; standard `view` MUST allow reading both including status. No standard role may read the peer-serving data endpoint.
- **FR-024**: Peer serving MUST authenticate the calling cluster, serve only keys the export permits, and only to a namespace listed for that cluster. Peer credentials MUST only be sent to operator-registered peer endpoints and MUST NOT be forwarded to unregistered hosts on redirect.
- **FR-025**: Peer-failure messages MUST include the HTTP status and up to 512 bytes of the peer response body, or the dial/TLS error, and MUST NOT include Secret values.

**Operations**

- **FR-026**: The feature MUST be controlled by an alpha gate, off by default, on the API server and controller manager; with the gate off, no API, admission or controller behaviour is active.
- **FR-027**: Operators MUST be able to set the excluded-namespace list (default `kube-system`, `kube-public`, `kube-node-lease`) and the remote sync period (default 60 s).
- **FR-028**: Disabling the gate MUST leave materialized objects in place.
- **FR-029**: The system MUST emit events on imports (`Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`) and metrics for sync count by result, sync latency, remote fetch count by cluster and status code, and consumers per export namespace.
- **FR-030**: Command-line support MUST provide creation of exports and imports and readable descriptions of both that show status and reasons.

### Key Entities

- **Export**: Owner's declaration, in the source Secret's namespace. Names the Secret, optional key subset, consumers (namespaces, selector), distribution mode, push target, whether ConfigMap form is permitted, and peer-cluster consumers. Status lists consuming namespaces.
- **Import**: Consumer's declaration naming an export, a local target, optional key renames, representation, and optionally a peer source. Carries the bound export identity. Status holds the sync condition, last sync, source version.
- **Materialized copy**: The Secret or ConfigMap written to a consuming namespace, labelled as managed.
- **Peer cluster**: A cluster registered by the operator with an ID, endpoint and trust, allowed to fetch rendered exports.
- **Excluded namespace set**: Operator-defined namespaces that never take part as consumers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A source change reaches 100% of local consumers within 60 s at p99, including a fan-out of at least 4,100 namespaces.
- **SC-002**: A source change reaches peer-cluster consumers within 2 minutes.
- **SC-003**: Registry/CA rotation at the largest design partner reaches all namespaces in under 2 minutes (previously 3h40m).
- **SC-004**: Switching from a replicator to this feature causes zero pod restarts and zero moments with a missing object, verified on a pilot of at least 100 namespaces.
- **SC-005**: A team with the standard `edit` role shares a Secret with another team without cluster-administrator involvement; no such team can send a Secret to a namespace the owner did not list, or push into namespaces without the separate permission.
- **SC-006**: A `view`-only engineer identifies the health, last sync time and failure reason of any import in under 1 minute without reading Secret values.
- **SC-007**: Fewer than 1% of imports are non-`Synced` for more than 10 minutes across pilot fleets.
- **SC-008**: A rotation of a shared service credential needs zero changes in consumer repositories.
- **SC-009**: Consumers can distinguish a wrong URL, a missing export and expired peer trust from status alone in 100% of tested failure cases.
- **SC-010**: Removing a consumer never deletes or alters its running workloads' object, and that namespace receives no further rotations.

## Assumptions

- **A1 (scope)**: Alpha only; `sharing.k8s.io/v1alpha1`; no storage migration. Not in scope: UI, ServiceAccount-granular sharing, templating of key mappings, per-namespace push target overrides, a `who-uses` command (export status is sufficient), the `migrate --from=reflector` stretch command, replacing external secret managers.
- **A2 (open questions resolved)**: Name stays `SecretImport`; no key templating; export status replaces a `who-uses` command; no per-namespace push overrides; SA scoping deferred to beta.
- **A3 (pre-existing requirements changed from the PRD, for security)**: The PRD, as written, conflicts with its own goal G1 ("the owner decides; nothing a consuming team does can widen the list"). The decisions are below; the PRD owners should confirm them at review.
  - **No bootstrap-label admission path.** The PRD's rule letting a namespace less than 15 minutes old with a `bootstrap-from` label import from any exporter is dropped. Any team that can create or label a namespace could grant itself access to any export. GitOps-first creation is served by the fail-fast rejection plus the GitOps tool's normal retry once the owner lists the namespace.
  - **Revocation stops updates.** The PRD kept removed consumers "following" the export forever, which makes revoking a leaked or retired consumer impossible. Removed consumers keep their last copy (satisfying the never-pull-from-under-Pods request) but receive no more rotations.
  - **Push needs an extra permission.** With adoption and a blanket accept-push label, any `edit` user could overwrite a pull secret or CA bundle in every opted-in namespace. Push therefore requires a separately granted permission; pull remains available to `edit`.
  - **Peers must be operator-registered.** A consumer-supplied server URL would let any `edit` user make the control plane call arbitrary URLs, send its peer credential to them, and read response bodies through status. Imports may only name peers the operator registered (ID, endpoint, trust); redirects stay within registered endpoints.
  - **ConfigMap form is opt-in by the owner.** ConfigMaps are readable by `view` and not covered by Secret protections, so a consumer cannot downgrade the owner's Secret.
  - **Import creation checks the creator's permission on the target object**, because the controller holds broad write access and would otherwise be a confused deputy for adoption.
  - **Uniform rejection message** for missing export and unlisted namespace, to stop cross-namespace probing.
  - **Excluded namespaces are excluded entirely**, including when explicitly listed, not just from selectors.
- **A4 (trust boundaries)**: Selector-based consumers are only as strict as who can set labels on namespaces; operators are expected to restrict this. Peer trust is at cluster level: an exporter trusts the peer cluster's governance of namespace names and the consuming-namespace claim made by that cluster's controller.
- **A5 (re-binding)**: An import binds to one specific export instance; recreating an export requires recreating its imports. This favours safety over convenience in alpha.
- **A6 (pushed copy cleanup)**: Pushed copies are never auto-deleted (consistent with FR-016/FR-017); cleanup is a manual or owner-driven action.
- **A7 (non-UTF-8 values)**: ConfigMap form supports text values only in alpha.
- **A8 (peer setup)**: Mutual peer authentication relies on existing cluster-issued identity tokens and existing structured authentication configuration; the operator performs one-time setup per cluster pair. Registration of peers is operator configuration, with exact form decided in planning.
- **A9 (adoption)**: Adoption replaces the existing data wholesale; the consumer who sets the target name accepts this.
- **A10 (push pick-up latency)**: A newly labelled or newly matching namespace is served within one 10-minute resync, per the PRD, not the 60 s rotation bound.
- **A11 (dependencies)**: Requires the existing kube-apiserver, controller manager, RBAC aggregation and kubectl; no external secret manager.
