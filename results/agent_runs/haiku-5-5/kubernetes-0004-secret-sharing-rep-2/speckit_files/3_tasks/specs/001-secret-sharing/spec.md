# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-secret-sharing` (directory name; no git branch was created in this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and clusters) that need it consume an always-current copy, replacing hand-copied Secrets and third-party replicator controllers." Source: product requirements document dated Draft, targeting alpha in the next minor release behind the `CrossNamespaceSecretSharing` feature gate (off by default), beta the release after.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner publishes a Secret to named namespaces (Priority: P1)

The team that owns a Secret in its namespace publishes it with an export that lists the namespaces allowed to receive it. Each listed namespace creates an import in its own namespace and gets a local copy that it can mount exactly as it mounts any Secret today. Nothing a consuming team does can add namespaces to the owner's list.

**Why this priority**: This is the core value. Without it, no other story works, and it replaces the hand-copy practice that causes rotation outages and change freezes.

**Independent Test**: In one cluster, create a Secret in namespace A, export it to namespace B, and create an import in B. Verify B gets a Secret with the same keys and values, and that a Pod in B can mount it under its own name without any change to the Pod spec.

**Acceptance Scenarios**:

1. **Given** a Secret `payments-signing-key` in namespace `payments` and an export listing `checkout`, **When** an import is created in `checkout` naming that export, **Then** a Secret with the same keys and values appears in `checkout` under the import's target name, and the import reports `Synced=True`.
2. **Given** an export that does not list namespace `marketing`, **When** a user in `marketing` creates an import naming that export, **Then** the creation is rejected with a message that names the export and states that the namespace is not a listed consumer.
3. **Given** an export whose `keys` field limits sharing to `tls.crt`, **When** an import is created, **Then** the local object contains only `tls.crt`.
4. **Given** an import with a key mapping that renames `password` to `db-password`, **When** the import syncs, **Then** the local object contains `db-password` with the source value and no `password` key.

---

### User Story 2 - Rotation reaches every consumer quickly (Priority: P1)

When the owner changes the source Secret, every import and pushed copy bound to that export receives the new value without anyone editing the consumers.

**Why this priority**: Rotation pain is the main reason teams want this feature. Corvel's registry rotation took 3h40m and caused 212 pull failures. A single rotation must reach all consumers in about a minute.

**Independent Test**: Export a Secret to five namespaces, change one key in the source, and measure how long until all five local copies carry the new value.

**Acceptance Scenarios**:

1. **Given** five active imports of one export, **When** the owner updates the source Secret, **Then** all five local copies carry the new value within 60 seconds for at least 99% of changes measured over a test window.
2. **Given** an import that synced earlier, **When** the source Secret is deleted, **Then** the local copy keeps its last synced data and the import reports `ExportMissing`.
3. **Given** a source Secret whose data has not changed, **When** the periodic resync runs, **Then** no local object is rewritten and the import's last sync time still updates.

---

### User Story 3 - Owner can remove a consumer without breaking running workloads (Priority: P1)

When the owner removes a namespace from the export's consumer list, existing imports in that namespace keep their data and keep following the source. The owner sees the namespace marked as no longer listed so they can follow up. The consuming team deletes its import once it has moved off the Secret.

**Why this priority**: Partners stated that a replicator deleting copies mid-migration caused a production outage. They require that no running Pod loses its Secret because of a list change.

**Independent Test**: Import a Secret into a namespace, remove that namespace from the export's list, and confirm the local copy still exists with its data and still updates when the source changes.

**Acceptance Scenarios**:

1. **Given** an active import in `checkout`, **When** the owner removes `checkout` from the export's consumer list, **Then** the local Secret in `checkout` is not deleted or altered by the removal, and the export status shows `checkout` with `listed: false`.
2. **Given** the removal above, **When** the source Secret later changes, **Then** the local copy in `checkout` still receives the change.
3. **Given** an import in `checkout` that is no longer listed, **When** the consuming team deletes the import, **Then** the local object the controller created for that import is removed.

---

### User Story 4 - Push registry and CA material into every new namespace (Priority: P1)

A platform team publishes a Secret in push mode. The Secret is written into every namespace that the export's consumer rule matches and that carries the accept-push label. New namespaces created from a template with that label receive the Secret with no extra step, and existing namespaces can be migrated from a replicator without Pod restarts or a window where the Secret is missing.

**Why this priority**: Registry pull secrets and internal CA bundles are copied into thousands of namespaces. This story removes the largest source of copies and makes the largest migration (4,100 namespaces at one partner) possible.

**Independent Test**: Create a push export matching all namespaces with the accept-push label. Create two labelled namespaces and one unlabelled namespace. Verify the Secret appears in the two labelled namespaces only, and that adding the label to the unlabelled namespace produces a copy within one resync period.

**Acceptance Scenarios**:

1. **Given** a push export with `consumers.namespaceSelector: {}`, **When** a namespace labelled `sharing.k8s.io/accept-push: "true"` is created, **Then** the Secret appears in it within one resync period.
2. **Given** a namespace with no accept-push label, **When** the export is in push mode, **Then** no copy is written there.
3. **Given** a push export whose `push.targetName` is `regcred`, **When** the copy is written, **Then** it is named `regcred` in every target namespace, regardless of the source name.
4. **Given** an existing unmanaged Secret named `regcred` in a target namespace (a replicator copy), **When** the push export starts syncing, **Then** the existing object is adopted: it is labelled as managed, its data is replaced with the shared data, an `Adopted` event is recorded, and the Pods that mount it keep working without restart.
5. **Given** a push export with `push.as: ConfigMap`, **When** the copy is written, **Then** the shared keys appear as ConfigMap data entries in each target namespace.

---

### User Story 5 - Consumer imports a CA bundle as a ConfigMap (Priority: P2)

A team that owns a trust bundle publishes it. A consuming team imports it as a ConfigMap, so tools that only read ConfigMaps (for example, proxy bootstrap or trust-store init containers) can use it without a second copy kept by hand.

**Why this priority**: Real and frequent demand, but it reuses the pull mechanism from Story 1 and can ship after it.

**Independent Test**: Export a Secret with a CA certificate key, create an import with `as: ConfigMap`, and confirm a ConfigMap with that key as `data` appears and updates on rotation.

**Acceptance Scenarios**:

1. **Given** an export and an import with `as: ConfigMap`, **When** the import syncs, **Then** a ConfigMap with the shared keys as string `data` entries exists in the importing namespace.
2. **Given** the same setup, **When** the source changes, **Then** the ConfigMap is updated within the rotation target.

---

### User Story 6 - Share a Secret with a peer cluster (Priority: P2)

A fleet operator connects two clusters once. A consuming namespace in one cluster imports an export from another cluster. The import keeps itself current without the consuming team holding any credential for the peer.

**Why this priority**: Fleet sharing is a real need (22 regional clusters sharing CDN and webhook keys), but it depends on the in-cluster path and on a one-time operator setup, so it follows the local stories.

**Independent Test**: Connect two test clusters per the operator setup, create an export listing a remote cluster and namespace, create a remote import in that namespace, and confirm the local copy matches the source and refreshes after a source change.

**Acceptance Scenarios**:

1. **Given** the peer relationship is set up and the export lists the remote cluster and namespace, **When** the remote import is created, **Then** the import syncs and reports `Synced=True` with a last sync time.
2. **Given** the export does not list the requesting namespace for that cluster, **When** the remote import syncs, **Then** the import reports a failure with a reason that identifies the consumer as not listed for that cluster.
3. **Given** the peer returns an HTTP error, **When** the import attempts to sync, **Then** the import reports `Synced=False` with reason `RemoteUnavailable` and a message containing the HTTP status and the first 512 bytes of the response body, or the dial or TLS error if no response was received.
4. **Given** the peer answers with a redirect to a regional endpoint, **When** the import syncs, **Then** the redirect is followed, up to 3 hops, and the sync succeeds.
5. **Given** the source changes on the peer, **When** the remote import's periodic sync runs, **Then** the local copy is updated within 2 minutes of the change.

---

### User Story 7 - Consumer gets a fast, clear failure when not allowed (Priority: P2)

A consuming team creating an import for an export that does not list it is told immediately and specifically why, instead of finding out later that nothing syncs.

**Why this priority**: The current replicator annotations fail silently. This is the main usability improvement over replicators, and it is cheap to deliver.

**Independent Test**: Attempt to create an import in an unlisted namespace and in a namespace with a typo in the export name, and compare the error messages.

**Acceptance Scenarios**:

1. **Given** an export that does not list the namespace, **When** an import is created, **Then** the request fails with a message that names the export, the importing namespace, and says the namespace is not a listed consumer.
2. **Given** an export name that does not exist, **When** an import is created, **Then** the request fails with a message that names the missing export and its namespace.

---

### User Story 8 - On-call engineer checks import health without reading values (Priority: P2)

An on-call engineer with read-only access to many namespaces checks whether an import is healthy, when it last synced, and why it failed, without being able to read any Secret value.

**Why this priority**: Incident response depends on this, and it is what keeps the feature from needing elevated access for support staff.

**Independent Test**: As a user with view access and no Secret read access, describe an import in a healthy state and one in a failed state, and confirm the output contains status, last sync time, and failure reason, and no values.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a view-only user inspects it, **Then** the output shows `Synced=True`, a last sync time, and the source resource version, and contains no Secret values.
2. **Given** an import whose export is missing, **When** a view-only user inspects it, **Then** the output shows `Synced=False` with reason `ExportMissing`.
3. **Given** a view-only user, **When** they attempt to read the Secret that an import produced, **Then** the access is decided by that namespace's existing Secret permissions, unchanged by this feature.

---

### User Story 9 - Operator enables the feature safely (Priority: P3)

A cluster operator turns on the feature gate, and the sharing controller starts with the default exclusions. Turning the gate off later stops the controller and leaves already-materialized copies in place as ordinary objects.

**Why this priority**: Required for alpha, but mostly operational and it applies once the behavior above exists.

**Independent Test**: Enable the gate, create an export and import, disable the gate, and confirm the local copy still exists and no longer updates.

**Acceptance Scenarios**:

1. **Given** the gate is off, **When** a user tries to create an export or import, **Then** the resource type is not served.
2. **Given** the gate is turned off after imports exist, **When** the source changes, **Then** the local copies are not updated and remain present.
3. **Given** the default excluded namespaces (`kube-system`, `kube-public`, `kube-node-lease`), **When** a selector-based export has an empty selector, **Then** those namespaces are never targets of a copy or import.

---

### Edge Cases

- **Export deleted while imports exist**: imports report `ExportMissing` and keep their last synced data. They do not delete their local objects (FR-012).
- **Import deleted**: the controller removes only the local object it created for that import. An object the team created itself with the same name is never touched, unless it was adopted (see below).
- **Name collision on pull import**: an import whose target name matches an existing Secret or ConfigMap that the controller did not create is rejected with a clear conflict message rather than overwriting it. Push exports adopt such objects (Story 4) because replacing replicator copies is the migration path.
- **Empty selector with explicit list**: the union of explicitly listed namespaces and selector matches is the consumer set. Excluded namespaces are removed from the set regardless of how they were matched.
- **Namespace gains or loses the accept-push label**: a push copy is created within one resync after the label is added. Removing the label does not delete an existing copy; it is treated like a removed consumer (Story 3).
- **Namespace created with bootstrap label**: a namespace less than 15 minutes old carrying `sharing.k8s.io/bootstrap-from: <exporting namespace>` may import from that namespace's exports during that window even if not yet listed. After the window, the import keeps syncing only if the namespace is listed, otherwise it becomes `listed: false` like any other removed consumer.
- **Bootstrap label names a namespace that has no exports**: the import reports `ExportMissing`; no error is raised at creation time beyond the usual not-listed rule.
- **Source Secret key removed**: a key removed from the source is removed from imports on the next sync; a key that is listed in `keys` but missing from the source reports a failure reason on the import and leaves the last synced data in place.
- **Remote peer unreachable for a long time**: the import keeps its last synced data and reports `Synced=False` with `RemoteUnavailable`. It never deletes the local copy because of connectivity loss.
- **Token expiry for peer access**: the controller refreshes its peer access before expiry so a steady-state sync does not fail on expiry; a failed refresh is reported as a sync failure on affected imports.
- **Redirect loops or more than 3 redirects**: the sync fails with a reason that says the redirect limit was reached.
- **Excluded namespace listed explicitly**: the listing is rejected or ignored with a visible status condition on the export; it never receives a copy.
- **Conflicting `as` between export and import**: an import's `as` governs its own local object; a push export's `push.as` governs its copies. They do not have to match.
- **Source Secret type changes** (for example, `kubernetes.io/tls` to `Opaque`): imports keep the source type when the representation is a Secret; a ConfigMap representation drops the type and writes only the data entries.

## Requirements *(mandatory)*

### Functional Requirements

**Exports**

- **FR-001**: The system MUST let a user create an export in the same namespace as the source Secret, naming the Secret and optionally a subset of its keys to share. An export MUST NOT be able to reference a Secret in any other namespace.
- **FR-002**: The export MUST let its owner list consumer namespaces explicitly, by label selector over namespace labels, or both. Consumer namespaces are the union of both. An empty selector MUST match every namespace except the excluded set.
- **FR-003**: The export MUST support a distribution mode of `Pull` (default) or `Push`.
- **FR-004**: In `Pull` mode, only namespaces that are listed consumers MAY create imports for the export.
- **FR-005**: In `Push` mode, the system MUST write a copy into every namespace that is both a listed consumer and carries the label `sharing.k8s.io/accept-push: "true"`. A consuming team MUST NOT be able to widen the set of receiving namespaces beyond the owner's consumer rule by changing labels alone.
- **FR-006**: The push copy MUST be named by the export's push target name, defaulting to the source Secret's name.
- **FR-007**: The export MUST support listing peer clusters by cluster ID with the namespaces in each that may import.
- **FR-008**: The export status MUST list every namespace that currently imports or receives the export, with the last sync time and whether the namespace is still a listed consumer.

**Imports**

- **FR-009**: An import MUST name an export by namespace and name, and the local object it should produce by name. It MAY rename keys through a key mapping.
- **FR-010**: An import MUST choose a local representation of `Secret` (default) or `ConfigMap`. For `ConfigMap`, shared keys are stored as string data entries.
- **FR-011**: The same representation choice MUST be available on push exports.
- **FR-012**: At creation, an import MUST be checked against the export. A namespace that is neither listed, matched by the selector, nor covered by the bootstrap rule (FR-024) MUST be rejected with a message naming the export and the namespace.
- **FR-013**: At creation, an import naming an export that does not exist MUST be rejected with a message naming the missing export and its namespace.
- **FR-014**: An import MAY reference a peer cluster's export instead of a local one. Creating a remote import MUST NOT require a lookup of the peer at creation time.
- **FR-015**: A remote import MUST follow up to 3 redirects. A custom trust anchor for the peer MAY be provided; system roots MUST be used when none is provided.

**Lifecycle**

- **FR-016**: When a source Secret changes, every import and push copy bound to that export MUST be updated within 60 seconds for at least 99% of changes in a single cluster.
- **FR-017**: Remote imports MUST refresh at least every 60 seconds by default. The period MUST be configurable by the cluster operator.
- **FR-018**: Changes to a source Secret that do not change its data MUST NOT rewrite local copies.
- **FR-019**: Removing a namespace from an export's consumer list MUST NOT delete or change its existing imports or copies. Those copies MUST continue to follow the source. The export status MUST show that namespace with `listed: false`.
- **FR-020**: Deleting an export MUST leave existing imports and copies in place with their last synced data, and MUST mark each affected import `ExportMissing`.
- **FR-021**: Deleting an import MUST remove the local object the controller created for it, and nothing else.
- **FR-022**: Connectivity loss to a remote peer MUST NOT delete any local copy.

**Adoption and migration**

- **FR-023**: When a push copy or an import's target name matches an existing Secret in the target namespace that the controller did not create: a push export MUST adopt that object (label it as managed, replace its data with the shared data, and record an `Adopted` event) so replicator copies can be replaced without deletion; a pull import MUST NOT overwrite it and MUST report a conflict instead.
- **FR-024**: A namespace less than 15 minutes old that carries the label `sharing.k8s.io/bootstrap-from: <exporting namespace>` MAY create imports from that namespace's exports during that window, even if not yet listed. The namespace MUST appear as `listed: false` on the export status throughout, so the owner can see it.

**Remote sharing**

- **FR-025**: A peer cluster MUST serve an export's shared keys only to a requesting identity that the peer has authenticated as that cluster, and only for a consuming namespace that the export lists for that cluster. Any other request MUST be refused.
- **FR-026**: The served data MUST be the same rendered key set a local import would receive.
- **FR-027**: Peer access MUST NOT be granted to any role a namespace user holds by default.

**Permissions and visibility**

- **FR-028**: Users with edit access in a namespace MUST be able to create, update, and delete exports and imports in that namespace. Users with view access MUST be able to read exports and imports, including their status, in that namespace.
- **FR-029**: Viewing exports or imports MUST NOT expose Secret or ConfigMap values.
- **FR-030**: Objects the controller creates in a consuming namespace MUST be governed by that namespace's existing permissions for Secrets and ConfigMaps.
- **FR-031**: The controller MUST operate only with the permissions needed to read the source Secrets and namespaces and to write the copies it manages. It MUST NOT gain any new permission that lets a namespace user read Secrets they could not read before.

**Status, events and errors**

- **FR-032**: Each import MUST expose a `Synced` condition, the last sync time, and the source resource version used for the last sync.
- **FR-033**: A failed sync MUST set `Synced=False` with a reason and a human-readable message. Reasons MUST include at least `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, and `Conflict`.
- **FR-034**: For remote failures, the message MUST include the HTTP status and the first 512 bytes of the response body when a response was received, or the connection or TLS error otherwise, and MUST NOT include Secret values.
- **FR-035**: Events MUST be recorded on imports for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, and `Adopted`.
- **FR-036**: Operational metrics MUST cover sync results, sync latency, remote fetch results per peer cluster and status code, and the number of consumers per export. Metric labels MUST NOT contain Secret names, namespace names of consumers, or values.

**Rollout and operations**

- **FR-037**: The feature MUST be gated by a feature gate that is off by default in the alpha release. With the gate off, the new resource types MUST NOT be served and the sharing controller MUST NOT run.
- **FR-038**: The cluster operator MUST be able to set a list of namespaces that never receive copies or imports and never match a selector. The default list MUST be `kube-system`, `kube-public`, and `kube-node-lease`.
- **FR-039**: Turning the gate off MUST leave existing copies as ordinary objects that no longer update.
- **FR-040**: Only the v1alpha1 version of the API is served in alpha. No storage migration is required.

### Key Entities

- **Secret export**: An owner-side declaration in a namespace that publishes one Secret, with its key subset, its consumer rule (explicit list, selector, or both), its distribution mode (pull or push), and its remote consumers. It carries a status listing each consuming namespace, whether it is still listed, and its last sync time.
- **Secret import**: A consumer-side declaration in a namespace that names an export and the local object to create. It carries the key mapping, the local representation (Secret or ConfigMap), an optional remote source, and a status with the sync condition, last sync time, and source version.
- **Local copy**: The Secret or ConfigMap that the controller writes in a consuming namespace for an import or push. It is ordinary namespace data that the controller keeps in sync and labels as managed.
- **Consumer rule**: The owner's statement of who may receive the export: explicit namespaces, a namespace label selector, and the operator-excluded namespaces removed from both.
- **Remote consumer entry**: The owner's statement that a namespace in a peer cluster, identified by cluster ID, may import the export.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After a source Secret changes, 99% of local copies across a test fleet carry the new value within 60 seconds in a single cluster, and within 2 minutes across peer clusters.
- **SC-002**: A platform team can push a registry or CA Secret into 4,000 or more namespaces and have every labelled namespace receive it, with no Pod restarts and no interval in which the Secret is absent from a namespace that already had a copy.
- **SC-003**: Removing a namespace from an export's consumer list causes zero changes to existing copies in that namespace, verified across all removal tests.
- **SC-004**: 100% of attempts to create an import from an unlisted namespace are rejected at creation time with a message that names the export and the namespace.
- **SC-005**: A consuming team that has never seen the feature can identify the cause of a failed import from its status alone (reason and message), without access to controller logs, in under 5 minutes.
- **SC-006**: A user with view access and no Secret read access can determine whether any import is healthy and when it last synced, and no output they can produce contains a Secret value.
- **SC-007**: A team using a replicator can move its copies to this feature with no change to Pod specs or Secret names and no interval in which the Secret is missing from the namespace.
- **SC-008**: Fewer than 1% of imports stay in a non-synced state for longer than 10 minutes across pilot fleets.

## Assumptions

- **Scope of this specification**: It covers the alpha release only: the v1alpha1 API, the Pull and Push modes, the ConfigMap representation, the operator-set excluded namespaces, and the remote fleet sharing path. Beta-only items (ServiceAccount-scoped consumers, multi-version support) are out of scope.
- **Command-line tooling**: Creating and describing exports and imports is done with the existing command-line client, including the `create` and `describe` verbs named in the source requirements. A UI, a reflector-migration command, and a "who uses this Secret" command are out of scope for alpha; `status` listing of consumers covers the second need.
- **Kubernetes-native objects**: Exports and imports are Kubernetes objects in the namespace they belong to, and the authorization model, namespace isolation and audit behavior follow the existing platform model.
- **Namespace is the sharing unit**: Sharing is granted to whole namespaces, not to individual service accounts.
- **Key mapping is rename-only**: No templating or concatenation of keys (for example, building one PEM from several keys). Templating is deferred beyond alpha.
- **Per-namespace target name overrides for push exports are not offered in alpha**: Push exports use one target name for all receiving namespaces. Tessaract's request is recorded for beta review.
- **Encryption is unchanged**: Shared data is stored and transmitted in the same way Secrets and ConfigMaps are today; no new encryption layer is introduced.
- **Source is a Kubernetes Secret**: External secret managers remain out of scope and are reached through their own operators.
- **Peer clusters are set up by an operator**: Trust between two clusters is established once by a cluster operator, and day-to-day sharing needs no further operator action.
- **Sync timing**: The 60-second rotation target is met by change-driven updates; periodic resyncs (default 10 minutes for local copies, 60 seconds for remote imports) are a backstop, not the primary mechanism.
- **Adoption of existing copies is accepted** for push exports: replacing a replicator copy with the shared data is the intended migration path, and the owner's decision to push is the consent for that. Pull imports never overwrite unmanaged objects.
- **Bootstrap window is a deliberate exception to the owner's list**: The 15-minute bootstrap rule (FR-024) lets a new namespace import before it is listed. Because a namespace label can be set by whoever creates the namespace, this rule is a known tension with the "owner decides" goal (Story 3 and the owner's control). Mitigation: the window is short, the namespace is shown as `listed: false`, and the owner can remove the namespace's access by editing the export. The design review should confirm whether this exception ships in alpha or moves behind a separate decision; this spec keeps it because the source requirements call for it.
- **Peer access uses the cluster's existing identity federation**: Peers trust each other's service account identities through the platform's standard authentication configuration; no shared secret is exchanged between clusters for this feature.
- **Excluded namespaces are operator-configured** and apply uniformly to selector matches, explicit listings, push targets and bootstrap imports.
- **Decisions on open questions from the source requirements**:
  - The resource name is `SecretImport` (not `SecretReference`), to avoid confusion with the built-in reference type.
  - `keyMapping` is rename-only for alpha (open question 2).
  - No `who-uses` command; `status.consumers` is sufficient for alpha (open question 3).
  - Push exports have no per-namespace target name overrides in alpha (open question 4).
  - ServiceAccount-scoped consumers are deferred to beta (open question 5).
- **Dependencies**: Feature gating, the existing namespace label model, the existing Secret and ConfigMap permission model, and the platform's structured authentication configuration for peers are all assumed to exist and be usable.
- **Timeline**: Target is alpha in the next minor release with enhancements and code freeze dates set by the release team; beta is targeted for the following minor release. Schedule risk is noted but does not change the scope here.
