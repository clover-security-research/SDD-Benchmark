# Feature Specification: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and peer clusters) that need it consume an always-current copy. Alpha in v1.39 behind the `CrossNamespaceSecretSharing` feature gate, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a Secret with named namespaces and keep it current (Priority: P1)

The team that owns a Secret (for example, the payments team's signing key) declares a `SecretExport` next to it, naming the Secret, optionally the subset of keys to share, and the namespaces allowed to receive it. A consuming team declares a `SecretImport` in its own namespace, usually from its GitOps repository. A local Secret appears in the consumer's namespace under the name the consumer chose; pods mount it exactly as they mount any Secret today. When the owner rotates the source, every consumer's copy follows without anyone opening a pull request.

**Why this priority**: This is the core loop: owner publishes, consumer imports, rotation propagates. Every other story builds on it, and it alone replaces the hand-copied Secrets that drive most of the reported pain.

**Independent Test**: In one cluster, export a Secret from namespace A listing namespace B, create an import in B, confirm the local Secret appears with the shared keys, change the source, and confirm B's copy changes within a minute. Attempt the same import from namespace C and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** an export in `payments` listing `checkout` and `refunds`, **When** the checkout team creates an import that references it, **Then** a Secret with the chosen target name appears in `checkout` containing exactly the shared keys, and the import reports `Synced=True` with a last-sync time.
2. **Given** a synced import, **When** the owner changes the source Secret, **Then** the consumer's copy holds the new values within 60 seconds.
3. **Given** an export that does not list namespace `marketing` (by name or by selector), **When** someone in `marketing` creates an import that references it, **Then** the request is refused at creation time with a message saying no export by that name is shared with `marketing`, and no local object is created.
4. **Given** an export that limits sharing to two of the source Secret's five keys, **When** a consumer imports it, **Then** the consumer's copy contains only those two keys.
5. **Given** an import with a key mapping, **When** it syncs, **Then** the consumer's copy uses the renamed keys and the values are unchanged.
6. **Given** a synced import, **When** the consumer deletes the import, **Then** the local object the system created for it is removed.
7. **Given** a synced import, **When** the owner deletes the export, **Then** the import reports `ExportMissing` and the consumer's copy keeps its last synced data.

---

### User Story 2 - The owner stays in control of who receives the Secret (Priority: P1)

The owning namespace is the only place where the list of recipients can be changed. A consuming team cannot add itself, cannot weaken how the shared data is protected, and cannot pass the shared copy on through the feature. When the owner removes a namespace, that namespace stops receiving new values, so that rotating the Secret actually ends that namespace's access. Its existing copy is left in place so running pods are not broken mid-migration.

**Why this priority**: "The owner decides" is the first goal of the feature and the property that distinguishes it from the replicators it replaces. Sharing that cannot be bounded or withdrawn is not safe to enable.

**Independent Test**: With an import synced, remove the consumer from the export, rotate the source, and confirm the consumer's copy still exists but holds the pre-rotation value, the import reports that it is no longer a consumer, and the export's status shows the namespace as no longer listed.

**Acceptance Scenarios**:

1. **Given** a synced import in `checkout`, **When** the owner removes `checkout` from the export's consumers, **Then** the copy in `checkout` is not deleted, the import reports `Synced=False` with reason `NotAConsumer`, and the export's status shows `checkout` with `listed: false`.
2. **Given** a namespace that has been removed from an export, **When** the owner rotates the source Secret, **Then** the removed namespace's copy does not receive the new value.
3. **Given** a namespace that was removed and is later re-added, **When** the next sync runs, **Then** its existing import resumes syncing without being recreated.
4. **Given** a namespace the owner has not listed, **When** anyone with any level of access to that namespace (including the ability to create or label namespaces) tries to obtain the shared data through this feature, **Then** they cannot.
5. **Given** an export that has not been marked as shareable in ConfigMap form, **When** a consumer asks for the ConfigMap representation, **Then** the import is refused.
6. **Given** a local copy that the system created from an import or a push, **When** someone creates an export naming that copy as its source, **Then** the export is refused.
7. **Given** a user who may manage exports in a namespace but may not read a particular Secret there, **When** they create an export naming that Secret, **Then** the request is refused.

---

### User Story 3 - Platform team pushes shared material to every namespace and migrates off a replicator (Priority: P2)

The platform team publishes the registry pull secret and internal CA material once, with push distribution and a selector that matches all namespaces. Every namespace that accepts pushed Secrets receives a copy under the name the old replicator used, so no Pod spec changes. New namespaces created from the platform's template receive it without any further step. Where a replicator-made copy already exists under that name, the platform team explicitly asks for existing copies to be taken over, and the switch happens with no window in which the Secret is missing.

**Why this priority**: This is the largest-scale use (thousands of namespaces) and the migration path for existing replicator users, but it depends on the core loop and carries the most risk of overwriting other teams' data, so it comes second and is restricted.

**Independent Test**: As a user holding the push permission, create a push export with an empty selector; confirm every accepting, non-excluded namespace gets the copy, a newly created accepting namespace gets it shortly after creation, excluded and non-accepting namespaces do not, and a same-named Secret that was not offered for takeover is left untouched and reported.

**Acceptance Scenarios**:

1. **Given** a push export whose selector matches all namespaces, **When** it is created by a user holding the push permission, **Then** every namespace that accepts pushed Secrets and is not operator-excluded receives the copy under the configured target name (default: the source Secret's name).
2. **Given** an active push export, **When** a new accepting namespace is created or an existing namespace starts accepting pushes or starts matching the selector, **Then** it receives the copy within 60 seconds.
3. **Given** a user with only the standard namespace `edit` or `admin` role, **When** they create or change an export to use push distribution, **Then** the request is refused with a message naming the missing permission.
4. **Given** a push export with takeover of existing objects enabled, **When** a target namespace already holds an ordinary Secret with the target name, **Then** the system takes it over in place (no moment where the object is absent), marks it as managed, replaces its data, records an `Adopted` event, and keeps it in sync.
5. **Given** a push export without takeover enabled, **When** a target namespace already holds an unmanaged object with the target name, **Then** that object is left unchanged and the export's status reports the conflict for that namespace.
6. **Given** a target name that is already managed by a different export or import in a namespace, **When** a second export or import targets it, **Then** the existing copy is left unchanged and the newcomer reports a conflict.
7. **Given** a pushed copy, **When** its namespace stops matching, stops accepting pushes, or the export is deleted, **Then** the copy is kept with its last data and stops being updated.
8. **Given** a pushed or imported copy that is still entitled, **When** someone edits or deletes it locally, **Then** the system restores it to the shared content.

---

### User Story 4 - On-call engineer checks import health without reading Secret values (Priority: P2)

During an incident, an engineer with read-only (`view`) access looks at an import and sees whether it is in sync, when it last synced, which version of the source it reflects, and, when it is failing, a specific reason and a readable explanation. The owner can look at an export and see every namespace currently receiving it and whether each is still listed. None of this requires, or reveals, Secret values.

**Why this priority**: Rotation incidents are what prompted the feature; being able to answer "is it current, and if not, why" without escalating access is what makes it operable.

**Independent Test**: With a `view`-only identity, describe a healthy import, an import whose export was deleted, and an import whose namespace was removed; confirm each shows a distinct state and reason, and that the same identity cannot read the copied Secret.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True`, the last sync time and the source version.
2. **Given** a failing import, **When** a `view` user describes it, **Then** they see `Synced=False`, a specific reason (for example `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, a target conflict) and a message that says what to fix.
3. **Given** any import or export, **When** its status, events, logs or metrics are inspected, **Then** no Secret value, credential, or raw content received from another system appears in them.
4. **Given** an export with several consumers, **When** the owner views it, **Then** its status lists each receiving namespace with its last sync time and whether it is still listed.

---

### User Story 5 - Consume a team-owned bundle as a ConfigMap (Priority: P3)

A team that owns non-confidential material held in a Secret (typically a CA bundle) marks its export as shareable in ConfigMap form. Consumers whose tools only read ConfigMaps import it as a ConfigMap; the same choice is available for push exports.

**Why this priority**: Removes the "second copy just for ConfigMap readers", but serves a narrower audience and must not become a way to weaken protection of real credentials.

**Independent Test**: Mark an export as allowing ConfigMap form, import it as a ConfigMap, and confirm the shared keys appear as ConfigMap entries and follow rotation; confirm the same import is refused against an export that does not allow it.

**Acceptance Scenarios**:

1. **Given** an export that allows ConfigMap form, **When** a consumer imports it as a ConfigMap, **Then** a ConfigMap with the target name appears holding the shared keys and follows changes to the source.
2. **Given** an export that allows ConfigMap form and a shared value that is not valid text, **When** it is imported as a ConfigMap, **Then** the value is carried as binary ConfigMap content, unaltered.
3. **Given** an import whose representation would differ from an existing object of the same name, **When** it syncs, **Then** the system never converts or replaces an object of one kind with another and reports a conflict.

---

### User Story 6 - Share with namespaces in connected peer clusters (Priority: P3)

A fleet operator connects two clusters once. After that, an owning team lists a peer cluster and the namespaces in it that may import; a team in that peer cluster creates an import that names the source cluster by its ID, and receives a copy that refreshes on a regular period. No operator involvement is needed per Secret.

**Why this priority**: Valuable for regional fleets, but it crosses the cluster trust boundary and depends on operator setup; it is the last slice to build on top of single-cluster sharing.

**Independent Test**: Connect two test clusters, export a Secret in cluster A to namespace `edge` of cluster B, import it in B, rotate in A, and confirm B converges within two minutes. Confirm a different namespace in B, and a third unconnected cluster, cannot obtain it.

**Acceptance Scenarios**:

1. **Given** two connected clusters and an export in cluster A listing cluster B's `edge` namespace, **When** a team in B's `edge` namespace creates an import naming cluster A and the export, **Then** a local copy appears with the same key set a local consumer would receive.
2. **Given** a synced remote import, **When** the source is rotated in A, **Then** the copy in B holds the new value within 2 minutes.
3. **Given** an import that names a cluster ID the operator has not connected, **When** it is created, **Then** it is refused with a message saying that cluster ID is not a connected peer.
4. **Given** a remote import, **When** it is created or changed, **Then** the consuming team cannot choose the network address, trust anchors or credentials used to reach the peer; those come only from the operator's peer configuration.
5. **Given** a namespace in B that the export does not list for cluster B, **When** it imports, **Then** the import reports `NotAConsumer` and receives no data.
6. **Given** a workload in cluster B other than B's sharing component, **When** it presents its own cluster-issued identity to cluster A, **Then** it is not treated as a peer and receives no shared data.
7. **Given** a peer that is unreachable, misconfigured or refusing, **When** the refresh fails, **Then** the import keeps its last data and reports a reason that lets the consuming team tell apart "peer unreachable", "peer does not trust this cluster", "export not found or not shared with this namespace" and "trust/TLS failure", without quoting the peer's response.
8. **Given** the owner removes cluster B's namespace from the export, **When** the next refresh runs, **Then** B's copy stops updating and the import reports `NotAConsumer`.

---

### Edge Cases

- **Source Secret missing or not yet created**: the export is accepted; imports report a specific "source missing" reason and keep any previously synced data.
- **A key named in the export's key subset is absent from the source**: the sync fails with a reason naming the missing key; existing copies keep their last data rather than silently losing a key.
- **Key mapping collisions** (two shared keys mapped to one name, or a mapping for a key that is not shared): refused at creation.
- **Import created before the owner lists the namespace**: refused; declarative tooling retries and succeeds once the owner has listed the namespace. Owners may list a namespace by name before it exists.
- **Namespace deleted and re-created under a listed name**: the new namespace is entitled by name; owners who need stronger binding should use selectors over labels only the operator can set. This is documented behavior, not a defect.
- **Selector-based consumers**: any namespace whose labels match is a consumer. Owners are told (in field documentation) that a selector is only as trustworthy as control over namespace labels in their cluster.
- **Export deleted and re-created with the same name**: existing imports stay bound to the old export and report `ExportMissing`; they must be re-created to bind to the new one.
- **Existing same-named object in the consumer namespace**: left untouched and reported as a conflict unless takeover was explicitly requested and permitted (see FR-021 to FR-024).
- **Existing object of a different Secret type or different kind**: never converted; reported as a conflict.
- **Deleting an import whose local object was taken over rather than created**: the object is left in place with its last data and the managed marker removed, since the system did not create it.
- **Two imports or pushes targeting the same name in one namespace**: the first holds the target; later ones report a conflict.
- **Source is a service-account token Secret or itself a managed copy**: export refused.
- **Operator-excluded namespaces**: never match a selector and never receive pushes, even with an empty selector; they can still be named explicitly for pull imports.
- **Feature gate turned off after use**: sharing stops; all materialized Secrets and ConfigMaps remain as ordinary objects; nothing is deleted.
- **Explicit namespace and selector both given**: a namespace is a consumer if it satisfies either.
- **Rendered content exceeds the size limit of the target object**: sync fails with a specific reason; previous data kept.

## Requirements *(mandatory)*

### Functional Requirements

**Exports**

- **FR-001**: A namespace's users MUST be able to declare an export that names one Secret in the same namespace as the source. An export MUST NOT be able to reference a Secret in any other namespace.
- **FR-002**: An export MUST allow an optional subset of keys to share; when omitted, all keys are shared. Consumers MUST never receive keys outside that subset.
- **FR-003**: An export MUST declare its consumers as an explicit list of namespace names and/or a selector over namespace labels. An empty selector matches every namespace except the operator-excluded set.
- **FR-004**: An export MUST declare its distribution as pull (default) or push.
- **FR-005**: An export MUST be able to list peer clusters by cluster ID, each with the namespaces in that cluster that may import.
- **FR-006**: An export MUST declare which local representations consumers may use. The default is Secret only; ConfigMap form MUST be available only when the owner has explicitly allowed it on the export.
- **FR-007**: Creating or changing an export MUST be refused unless the requester is permitted to read the named source Secret.
- **FR-008**: An export MUST be refused when its source is a service-account token Secret or an object that this feature itself materialized.
- **FR-009**: An export's status MUST list every namespace currently importing or receiving it, with last sync time and whether the namespace is still a listed consumer, plus any per-namespace conflict.

**Imports**

- **FR-010**: A namespace's users MUST be able to declare an import that names an export (namespace and name), the name of the local object to materialize, an optional key renaming, and the representation (Secret by default, ConfigMap when the export allows it).
- **FR-011**: Creation of a local import MUST be refused, with an actionable message, unless the importing namespace is currently a consumer of the referenced export (listed by name or matched by selector). The refusal message MUST NOT reveal whether an export the namespace is not entitled to exists.
- **FR-012**: The only ways for a namespace to become a consumer MUST be the owner's explicit list and the owner's selector. No label, annotation, timing window or other action on the consuming side may grant or extend entitlement.
- **FR-013**: At creation, an import MUST be bound to the identity of the specific export instance it was admitted against. The binding, the export reference and the remote source MUST be set by the system or fixed at creation and MUST NOT be changeable afterwards; user-supplied binding values MUST be ignored or refused.
- **FR-014**: Entitlement MUST be re-evaluated on every sync, not only at creation. An import whose namespace is no longer a consumer MUST stop receiving data regardless of how it was admitted.
- **FR-015**: Import status MUST expose a `Synced` condition, last sync time, the source version last applied, and on failure a specific reason and human-readable message.

**Synchronization and lifecycle**

- **FR-016**: When a source Secret, its export, or the set of entitled namespaces changes, every entitled local copy (imported or pushed) MUST reflect the change within 60 seconds at the 99th percentile within one cluster. A periodic full re-check MUST run at least every 10 minutes.
- **FR-017**: Materialized objects MUST be marked as managed by this feature and MUST preserve the source Secret's type when materialized as a Secret.
- **FR-018**: When a namespace stops being a consumer (removed from the list, no longer matching the selector, or removed from a peer entry), its existing copies MUST be kept with their last synced data, MUST NOT receive any later change to the source, MUST be shown as not listed in the export's status, and its imports MUST report `NotAConsumer`. If the namespace becomes a consumer again, syncing MUST resume.
- **FR-019**: When an export is deleted, bound imports MUST report `ExportMissing` and keep their last synced data. Pushed copies MUST be kept and stop being updated.
- **FR-020**: When an import is deleted, the system MUST delete the local object it created for that import. Objects that were taken over rather than created MUST be left in place and released from management.

**Existing objects and conflicts**

- **FR-021**: The system MUST NOT modify or delete any Secret or ConfigMap that it does not manage, unless takeover of existing objects was explicitly requested on the import or push export concerned. Takeover is off by default.
- **FR-022**: Takeover requested on an import MUST be honored only if the requester is permitted to overwrite the targeted object in that namespace. Takeover on a push export is covered by the push permission (FR-026).
- **FR-023**: Takeover MUST happen in place with no interval in which the object is absent, MUST record an `Adopted` event, and MUST NOT change an object's kind or Secret type.
- **FR-024**: The system MUST never take over an object managed by a different export or import, a service-account token Secret, or an object the cluster itself maintains (such as the per-namespace cluster root CA bundle). Such cases MUST be reported as conflicts.

**Push distribution**

- **FR-025**: For a push export, the system MUST materialize the shared data, under the configured target name (default: source Secret name) and representation, in every consumer namespace that carries the accept-push label `sharing.k8s.io/accept-push: "true"` and is not operator-excluded, including namespaces that begin to qualify later.
- **FR-026**: Creating an export with push distribution, or changing an export to push, MUST require a dedicated permission that is not part of the standard `edit`, `admin` or `view` roles and is granted by cluster administrators.

**Permissions**

- **FR-027**: The standard `edit` role (and therefore `admin`) MUST allow creating, changing and deleting pull exports and imports in the holder's namespace; the standard `view` role MUST allow reading exports and imports including status. No cluster-administrator action may be required for pull sharing.
- **FR-028**: Materialized objects MUST be ordinary Secrets or ConfigMaps of the consuming namespace, governed by that namespace's existing access rules.
- **FR-029**: The capability to fetch an export's data on behalf of a peer cluster MUST NOT be included in any standard role; it MUST be available only to authenticated peer clusters.

**Peer clusters**

- **FR-030**: Peer clusters MUST be defined only by the cluster operator: for each peer, its cluster ID, the address(es) at which it is reached, and how its identity is verified. Sharing with or importing from a cluster the operator has not defined MUST be impossible.
- **FR-031**: A remote import MUST identify its source by peer cluster ID plus export namespace and name. Namespace users MUST NOT be able to supply or override the address, trust anchors or credentials used to contact a peer.
- **FR-032**: The credential a cluster presents to a peer MUST be usable only at that peer, MUST be short-lived (at most one hour) and MUST never be sent to any address other than those the operator registered for that peer. Redirects MUST be followed (at most 3) only when they lead to an address registered for the same peer.
- **FR-033**: A serving cluster MUST accept a peer request only from the peer cluster's sharing component, verified against operator configuration. Other identities issued by the peer cluster (for example its ordinary workloads) MUST NOT be accepted as the peer. The peer's cluster ID MUST be derived from the serving cluster's own operator configuration, not from anything the caller asserts.
- **FR-034**: A serving cluster MUST return an export's data only when the export lists the authenticated peer cluster and the requesting namespace, and MUST return the same filtered key set a local consumer would get. Requests that fail this check MUST be indistinguishable from requests for an export that does not exist.
- **FR-035**: Remote imports MUST refresh on an operator-configurable period (default 60 seconds) so that a rotation reaches peer consumers within 2 minutes.
- **FR-036**: Peer data fetches MUST be recorded in the serving cluster's audit trail with the peer identity, export and requesting namespace.

**Observability**

- **FR-037**: The system MUST emit events on imports for at least: synced, export missing, not a consumer, remote unavailable, adopted, and target conflict.
- **FR-038**: The system MUST expose metrics for sync outcomes, sync latency, remote fetch outcomes per peer, and number of consumers.
- **FR-039**: Status, events, metrics and logs MUST NOT contain Secret values, credentials, or raw content returned by a remote endpoint. Remote failures MUST be reported using a fixed set of reasons plus, where applicable, the response status code and a locally generated description of the connection or trust error.
- **FR-040**: All writes the system makes to consumer namespaces MUST be attributable to the sharing component's own identity in the audit trail.

**Rollout and operator settings**

- **FR-041**: The whole feature MUST be controlled by the `CrossNamespaceSecretSharing` feature gate, alpha and off by default. With the gate off, exports and imports are not served and nothing is synchronized; previously materialized objects remain untouched as ordinary objects.
- **FR-042**: Operators MUST be able to configure a set of excluded namespaces (default `kube-system`, `kube-public`, `kube-node-lease`) that never match a consumer selector and never receive pushes.
- **FR-043**: Command-line users MUST be able to create exports and imports with dedicated `kubectl create` subcommands and to see consumers, sync state, last sync time and failure reasons with `kubectl describe`.

### Key Entities

- **SecretExport**: The owner's declaration that one Secret in its namespace is shared. Holds the source Secret name, optional key subset, consumers (namespace names and/or namespace label selector), distribution mode (pull or push), push settings (target name, representation, whether existing objects may be taken over), allowed representations, and peer-cluster consumers. Its status lists current receivers with last sync time, listed/not-listed, and conflicts.
- **SecretImport**: A consuming namespace's request for a copy. Holds the export reference, a system-set binding to the specific export instance, the local target name, representation, optional key renaming, whether an existing object may be taken over, and optionally the peer cluster ID to import from. Its status holds the `Synced` condition with reason and message, last sync time and source version.
- **Materialized copy**: An ordinary Secret or ConfigMap in a consuming namespace, marked as managed by this feature, whose content is the export's shared keys after filtering and renaming.
- **Consumer namespace**: A namespace entitled to an export by the owner's list or selector. May additionally carry the accept-push label to receive pushed copies.
- **Peer cluster**: Another cluster the operator has connected, known by a cluster ID, with operator-defined addresses and identity verification.
- **Excluded namespace set**: Operator-defined namespaces that never match selectors or receive pushes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A change to a shared Secret reaches 99% of entitled consumers in the same cluster within 60 seconds, and consumers in peer clusters within 2 minutes.
- **SC-002**: A rotation of a Secret pushed to 4,000 namespaces completes in under 2 minutes (baseline: 3 hours 40 minutes with a replicator).
- **SC-003**: An owning team shares a Secret with another namespace, and a consuming team starts using it, with no cluster-administrator involvement and no change to Pod specifications.
- **SC-004**: Rotating a shared credential requires zero changes by consuming teams.
- **SC-005**: In testing, 100% of attempts by a namespace the owner has not listed to obtain shared data through the feature are refused, including attempts made by creating or labelling namespaces, by re-exporting a received copy, and by non-peer identities from a connected cluster.
- **SC-006**: After an owner removes a consumer and rotates the Secret, 0% of removed consumers hold the new value; 100% of their previous copies still exist.
- **SC-007**: Migrating a namespace from a replicator-managed Secret to a shared copy of the same name causes no Pod restarts and no interval in which the Secret is absent.
- **SC-008**: No object that was not explicitly offered for takeover is modified or deleted by the feature in any test scenario.
- **SC-009**: A support engineer with read-only access determines whether an import is current and, if not, the cause, in under 1 minute and without access to any Secret value.
- **SC-010**: Fewer than 1% of imports across pilot fleets remain out of sync for more than 10 minutes.
- **SC-011**: No Secret value or sharing credential appears in status, events, metrics or logs in any test scenario, including failed remote fetches.

## Assumptions

Nobody was available to answer questions, so the following decisions were made while writing this specification. Items under "Departures from the PRD" change behavior the PRD described; each was made because the PRD text conflicted with its own goal G1 ("the owner decides; nothing a consuming team does can widen that list") or would let one tenant read or overwrite another tenant's data. They should be confirmed at the design-partner review.

**Departures from the PRD**

- **No consumer-side bootstrap window (PRD §10.3).** The PRD lets a namespace younger than 15 minutes that carries a `bootstrap-from` label import any export of the named namespace. Because app teams create and label their own namespaces in most partner clusters, that would let any tenant import any exported Secret, permanently. Dropped. The GitOps-first case is covered by owners listing namespaces by name before they exist and by declarative tools retrying refused imports (FR-011, FR-012).
- **Removed consumers stop receiving updates (PRD FR-11).** The PRD has removed namespaces "keep following the export". That leaves the owner with no way to end access, even by rotating. The partner request behind it, never pulling a Secret out from under running Pods, is kept: copies are retained with last data, only updates stop (FR-018).
- **Push needs a dedicated permission (PRD §8).** The PRD gives push to anyone with `edit`. Combined with a cluster-wide accept-push label and takeover of same-named objects, any tenant could overwrite Secrets and ConfigMaps in every other namespace. Push is the platform-team use case, so it is gated on a permission cluster administrators grant (FR-026). Pull sharing keeps the PRD's "no ticket" property.
- **Takeover of existing objects is opt-in (PRD §7).** The PRD takes over any same-named Secret automatically. Here it must be requested explicitly, is limited to requesters who could overwrite the object anyway, and never applies to objects managed by another export/import or by the cluster (FR-021 to FR-024). The one-change migration for 4,100 namespaces still works: the platform team sets takeover on its push export.
- **ConfigMap form needs the owner's consent (PRD FR-7).** A ConfigMap is readable by `view` users and is not covered by Secret-specific protections, so letting the consumer choose it would let the consumer weaken protection of the owner's data. The owner allows it per export (FR-006).
- **Peers are operator-registered; imports name a cluster ID only (PRD FR-8, §9).** The PRD lets the consuming team supply the peer's URL and CA and has the cluster send a fleet-wide credential there. That would hand the credential to any address a namespace user names and let them probe internal endpoints. Addresses and trust come from operator configuration; credentials are per peer; redirects stay within a peer's registered addresses (FR-030 to FR-032).
- **Only the peer's sharing component is accepted as the peer (PRD §9).** Trusting every identity from the peer cluster's issuer would let any workload there obtain a token and fetch any export shared with that cluster (FR-033).
- **Remote failure messages do not quote the response body (PRD §11).** The PRD puts the first 512 bytes of the peer's response into status readable by `view` users. Replaced by specific reasons and status codes, which still distinguish wrong peer, missing export and broken peer setup (FR-039).

**Other decisions**

- Refusal messages for non-entitled imports do not say whether the export exists, to avoid enumerating other namespaces' exports; the message is still specific about what the requester should ask the owner for.
- Entitlement is checked both at creation and at each sync, so sharing stays safe if the creation-time check is bypassed or the consumer list changes.
- Exporting requires read access to the source Secret, so custom roles that grant export management without Secret read cannot be used to extract Secrets.
- Managed copies and service-account token Secrets cannot be export sources. Teams can still copy data by hand with their existing access; the feature just will not hide that from the owner's consumer list.
- Pushed copies are never deleted automatically; a namespace's own users remove a copy they no longer want.
- Explicitly listed namespaces may include operator-excluded ones for pull imports; exclusion applies to selectors and pushes, as the PRD states.
- When a requested key is missing from the source, the sync fails and keeps previous data instead of materializing a partial key set.
- PRD open questions resolved for alpha: the kind is named `SecretImport`; key mapping is rename-only, no templating; no `who-uses` command (export status covers it); no per-namespace target name override for push; ServiceAccount-scoped consumers are out of scope.
- Out of scope for alpha: the `kubectl sharing migrate` stretch goal, any UI, replacing external secret managers, new encryption, storage migration (single alpha version only).
- The excluded-namespace setting is assumed to be configured identically wherever it is read; a mismatch is an operator error the documentation calls out.
- Peer cluster connection reuses the API server's existing mechanism for trusting external identity issuers; operators perform it once per pair of clusters.
- The 60-second and 2-minute targets assume a healthy control plane and, for peers, network reachability between clusters.
- Names used in this specification (`SecretExport`, `SecretImport`, the feature gate, the accept-push label, condition reasons) are the user-facing vocabulary from the PRD; exact field names and component layout are left to planning.
