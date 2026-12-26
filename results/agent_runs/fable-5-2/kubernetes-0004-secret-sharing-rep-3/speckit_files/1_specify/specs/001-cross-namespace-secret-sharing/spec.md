# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and peer clusters) that need it consume an always-current copy. Alpha in v1.39 behind `CrossNamespaceSecretSharing`, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner shares a Secret with named namespaces (Priority: P1)

The payments team owns `payments-signing-key`. They publish it with a `SecretExport` that lists `checkout` and `refunds`. The checkout team adds a `SecretImport` to their GitOps repo, and a Secret named `payments-signing-key` appears in the `checkout` namespace; their Pods mount it exactly as they mount a hand-copied Secret today. Neither team files a ticket with the cluster admin.

**Why this priority**: This is the core loop — owner-controlled publication and consumer-side import. Everything else builds on it.

**Independent Test**: In one cluster, create a Secret and an export listing one namespace; create an import in that namespace and in an unlisted one. The listed namespace gets the Secret; the unlisted one is refused with a message naming the reason.

**Acceptance Scenarios**:

1. **Given** an export in `payments` listing `checkout`, **When** the checkout team creates an import that references it, **Then** a Secret with the requested name and the shared keys exists in `checkout` and the import reports `Synced=True`.
2. **Given** the same export, **When** a team in the unlisted namespace `marketing` creates an import that references it, **Then** creation is refused with a message stating that `marketing` is not a consumer of that export, and no data is delivered.
3. **Given** an export that limits sharing to two of the source Secret's five keys, **When** a consumer imports it, **Then** the local copy contains only those two keys.
4. **Given** an import with a key mapping, **When** it syncs, **Then** the local copy carries the renamed keys with unchanged values.
5. **Given** an export whose consumer selector matches namespaces by label, **When** a namespace matching the selector creates an import, **Then** it is admitted; an operator-excluded namespace is never matched by a selector.
6. **Given** a user who may manage exports but may not read the source Secret, **When** they create an export for it, **Then** creation is refused.

---

### User Story 2 - Rotate once (Priority: P1)

The payments owner updates the source Secret. Every consuming namespace has the new value within a minute, with no PRs and no action from consuming teams.

**Why this priority**: Rotation lag and broken rotation are the main reasons partners want to retire their replicators. A copy that does not stay current is no better than `kubectl apply`.

**Independent Test**: With several synced imports, change the source Secret and measure the time until every local copy matches.

**Acceptance Scenarios**:

1. **Given** N synced imports of one export, **When** the source Secret's value changes, **Then** every local copy holds the new value within 60 seconds (p99) and each import's last-sync time and source version advance.
2. **Given** a synced import, **When** the export's key subset changes, **Then** local copies are re-rendered to match within the same bound.
3. **Given** a synced import, **When** the source Secret is deleted, **Then** the local copy keeps its last synced data and the import reports a not-synced condition with a reason identifying the missing source.

---

### User Story 3 - On-call sees health without seeing values (Priority: P1)

An on-call engineer with read-only (`view`) access describes an import during an incident and sees whether it is synced, when it last synced, and — on failure — why. They never see, and cannot obtain, Secret values through this feature.

**Why this priority**: Partners' main complaint about replicators is "annotations that silently do nothing". Without a trustworthy status the feature cannot be operated; if that status leaked values it could not be shipped.

**Independent Test**: As a `view`-only user, describe healthy and failing imports and exports; confirm state, time and reason are visible and no Secret value appears anywhere in the output.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True`, the last sync time and the source version.
2. **Given** an import whose export was deleted, **When** a `view` user describes it, **Then** they see `Synced=False` with reason `ExportMissing` and a human-readable message.
3. **Given** any import or export in any state, **When** a `view` user reads its spec, status or events, **Then** no shared value, or fragment of one, is present.
4. **Given** an export with consumers, **When** the owner reads its status, **Then** it lists each namespace currently holding a copy, its last sync time, and whether that namespace is still an authorized consumer.

---

### User Story 4 - Owner changes or withdraws sharing (Priority: P2)

The payments owner removes `refunds` from the export's consumers. Running Pods in `refunds` are not broken — the existing copy stays — but `refunds` stops receiving updates, the owner sees it flagged as no longer listed, and the next rotation completes the revocation.

**Why this priority**: G1 ("the owner decides") is meaningless if the owner cannot take access away; partners also asked that a Secret never be pulled out from under running Pods. This story defines how both hold.

**Independent Test**: Sync an import, remove the namespace from the export, rotate the source. The local copy still exists, still has the old value, and the import reports why.

**Acceptance Scenarios**:

1. **Given** a synced import in `refunds`, **When** `refunds` is removed from the export's consumers, **Then** the local copy is not deleted and keeps its last synced data.
2. **Given** that removal, **When** the source Secret is later changed, **Then** the copy in `refunds` does not receive the new value, the import reports `Synced=False` with reason `NotAConsumer`, and the export's status shows `refunds` with `listed: false`.
3. **Given** that removal, **When** the owner adds `refunds` back, **Then** the import resumes syncing without being recreated.
4. **Given** a synced import, **When** the export is deleted, **Then** the import reports `ExportMissing` and keeps its last synced data; a new export created later under the same name does not automatically take over existing imports.
5. **Given** a synced import, **When** the consuming team deletes the import, **Then** the local object that was created for it is removed.
6. **Given** a namespace that matched an export's selector, **When** its labels change so it no longer matches, **Then** it is treated exactly like a namespace removed from the explicit list.

---

### User Story 5 - Platform team pushes to every namespace (Priority: P2)

The platform team publishes the registry pull secret and internal CA bundle with push distribution. Every namespace that accepts pushed Secrets receives them — including namespaces created next week — with no per-namespace step.

**Why this priority**: Registry and CA material in every namespace is the highest-volume use case (Corvel: 4,100 namespaces) but it needs the pull path's machinery first, and it is used by far fewer, more privileged people.

**Independent Test**: Create a push export with an all-namespaces selector; verify accepting namespaces receive the object, non-accepting and excluded namespaces do not, and a newly created accepting namespace receives it without further action.

**Acceptance Scenarios**:

1. **Given** a push export with an empty selector, **When** it is created by a user permitted to push, **Then** every namespace labelled as accepting pushes — and no operator-excluded namespace — receives the object under the configured target name (default: the source name).
2. **Given** that export, **When** a new accepting namespace is created or an existing namespace gains the accept label, **Then** it receives the object within one resync period.
3. **Given** a user with ordinary namespace `edit`/`admin` rights but without push permission, **When** they create a push export or switch an export to push, **Then** the request is refused with a message naming the missing permission.
4. **Given** a target namespace that already holds an unrelated object under the target name, **When** the push export does not request adoption, **Then** that object is left untouched and the export's status reports a conflict for that namespace.
5. **Given** a push export, **When** the source Secret changes, **Then** every pushed copy is updated within 60 seconds (p99).
6. **Given** a namespace holding a pushed copy, **When** it stops accepting pushes, stops matching, or the export is deleted, **Then** the copy is retained with its last data and no longer updated.

---

### User Story 6 - Migrate from a replicator without downtime (Priority: P2)

A team moving off reflector/kubed/replicator points an import (or a push export) at the same Secret name the replicator maintained and explicitly asks for the existing object to be adopted. The object is taken over in place: no Pod spec changes, no restarts, no moment where the Secret is missing.

**Why this priority**: G4. Without in-place takeover, migration means a rename across every workload. It follows push because the largest migrations are push migrations.

**Independent Test**: Pre-create a Secret under the target name, then create an import with adoption requested; the object is never absent, ends up with the shared data, and is tracked from then on. Repeat without the adoption request and confirm the object is untouched.

**Acceptance Scenarios**:

1. **Given** an existing unmanaged Secret under the target name, **When** an import requesting adoption syncs, **Then** the Secret is marked as managed, its data becomes the shared data, an `Adopted` event is recorded, and at no point is the Secret absent.
2. **Given** the same existing Secret, **When** an import that does not request adoption is created, **Then** the Secret is unchanged and the import reports a conflict reason naming the existing object.
3. **Given** an existing object already managed by a different import or export, **When** another import or export targets the same name, **Then** the later one reports a conflict and the first keeps ownership.
4. **Given** a user who may manage imports but may not write Secrets in the namespace, **When** they create an import, **Then** creation is refused.
5. **Given** an existing object of a system-managed kind (for example a ServiceAccount token Secret or the cluster root-CA publication), **When** adoption is requested, **Then** it is refused.

---

### User Story 7 - Consume as a ConfigMap (Priority: P3)

The observability team's CA bundle is exported with ConfigMap delivery permitted. The consuming team imports it as a ConfigMap so the OTel collector, Envoy bootstrap and truststore init containers can read it without a second hand-maintained copy.

**Why this priority**: Real but narrower need; it reuses the whole import path and changes only the output form.

**Independent Test**: Export a Secret with ConfigMap delivery permitted, import it as a ConfigMap and compare contents; repeat against an export that does not permit it.

**Acceptance Scenarios**:

1. **Given** an export that permits ConfigMap delivery, **When** a consumer imports it as a ConfigMap, **Then** a ConfigMap with the shared keys and byte-identical values exists locally and follows rotation like a Secret copy.
2. **Given** an export that does not permit ConfigMap delivery, **When** a consumer requests ConfigMap representation, **Then** the import is refused with a message saying the owner has not allowed it.

---

### User Story 8 - Share across peer clusters (Priority: P3)

A fleet operator connects two clusters once. After that, a team in the `edge` namespace of one cluster imports the CDN credential exported from a namespace in the other, naming the peer by its cluster ID, with no further operator work.

**Why this priority**: G5 matters to fleet customers but depends on every other story, has the largest trust surface, and is the most likely to change after alpha feedback.

**Independent Test**: Connect two clusters as peers, export in one with the other cluster and a namespace listed as remote consumers, import in the other; verify delivery, rotation within 2 minutes, and refusal for an unlisted namespace or unconnected cluster.

**Acceptance Scenarios**:

1. **Given** two connected clusters and an export listing cluster `eu-central`, namespace `edge`, **When** `edge` in `eu-central` creates a remote import, **Then** the local copy appears with the same rendered keys a local import would get.
2. **Given** that import, **When** the source Secret changes, **Then** the remote copy is updated within 2 minutes.
3. **Given** the same export, **When** a different namespace of `eu-central`, or any namespace of a cluster not listed, requests it, **Then** no data is returned and the import reports a not-authorized reason.
4. **Given** an import naming a cluster ID the operator has not connected, **When** it is created, **Then** it is refused or reports a reason that the peer is unknown, and no network request is made on its behalf.
5. **Given** a peer that is unreachable or returns an error, **When** the fetch fails, **Then** the import reports `RemoteUnavailable` with the failure class (unreachable, trust failure, not authorized, export not found, peer error) and status code, keeps its last data, and exposes no raw response content.
6. **Given** a workload in a peer cluster other than that cluster's sharing component, **When** it presents its own identity to the exporting cluster, **Then** it is not accepted as the peer.

---

### Edge Cases

- **Import created before the export, or before being listed**: refused at creation with a clear reason; GitOps tools converge on retry once the owner has listed the namespace. Owners may list a namespace by name before it exists.
- **Namespace deleted and recreated under a listed name**: the new namespace is a consumer, because consumers are named. Owners who cannot accept that list namespaces only where creation is controlled.
- **Consumer selectors and label control**: a selector is only as strong as control over namespace labels. Where tenants can label their own namespaces, selector-based exports are reachable by any tenant who sets the label; this is documented, and explicit names remain the safe default.
- **Requested keys missing from the source Secret**: the import/push reports a not-synced reason naming the missing key and keeps its last data, rather than delivering a partial set.
- **Key mapping collisions** (two source keys mapped to one name, or a mapped name colliding with an unmapped key): refused at creation.
- **Values that are not valid text, delivered as a ConfigMap**: preserved byte-for-byte; never silently altered or dropped.
- **Rendered copy exceeds the size limit of the target kind**: reported as a failure; last data kept.
- **Someone edits or deletes a managed copy by hand**: restored to the shared content on the next sync.
- **Two imports, or an import and a push, target the same local name**: first holder keeps it; the other reports a conflict.
- **Source Secret is a ServiceAccount token or another system-managed credential**: not exportable.
- **Export changed between pull and push**: imports bound to it stop syncing with a reason when it becomes push; pushed copies are retained and no longer updated when it becomes pull.
- **Import deleted after adoption**: the object is removed, as for any managed copy; adoption is an explicit hand-over of the object's lifecycle.
- **Feature disabled after use**: syncing stops; existing copies remain as ordinary objects; re-enabling resumes syncing without recreating anything.
- **Import or export deleted while the sharing component is down**: cleanup happens when it resumes; no copy is orphaned as "managed" indefinitely.
- **Peer redirects a fetch**: followed (at most 3) only to endpoints the operator registered for that same peer; otherwise treated as a failure.
- **Excluded-namespace settings differ between control-plane components**: the more restrictive result applies; an excluded namespace never receives data because one component was misconfigured.

## Requirements *(mandatory)*

### Functional Requirements

**Exports**

- **FR-001**: An owner MUST be able to publish a Secret by creating an export in the same namespace that names the Secret and, optionally, the subset of keys to share (default: all keys). An export can never reference a Secret in another namespace.
- **FR-002**: An export MUST state its consumers as explicit namespace names and/or a selector over namespace labels. An empty selector matches all namespaces except the operator-excluded set. An export with no consumers shares with nobody.
- **FR-003**: An export MUST state its distribution mode: pull (default; consumers create imports) or push (the system delivers to every consumer namespace that accepts pushes).
- **FR-004**: An export MAY list remote consumers: peer clusters by cluster ID, each with the namespaces in that cluster allowed to import.
- **FR-005**: An export MUST state which local representations consumers may use. Secret is always permitted; ConfigMap is permitted only when the owner says so.
- **FR-006**: An export's status MUST list every namespace currently holding a copy, with last sync time and whether that namespace is still an authorized consumer, plus any per-namespace push conflicts.
- **FR-007**: Creating or changing an export MUST be refused unless the requester is themselves permitted to read the source Secret. System-managed credentials (such as ServiceAccount tokens) MUST NOT be exportable.

**Imports**

- **FR-008**: A consumer MUST be able to create an import that names an export (namespace and name), the local object name to create, an optional key renaming, and the local representation (Secret by default, or ConfigMap).
- **FR-009**: Creating a local import MUST be refused, with a message stating the reason, when the export does not exist, does not authorize the importing namespace, is not a pull export, or does not permit the requested representation.
- **FR-010**: An admitted import MUST be bound to the specific export instance it was admitted against. The binding is set only by the system, cannot be supplied or altered by users, and does not transfer to a later export of the same name. The export reference, source cluster, target name and representation of an import are immutable after creation.
- **FR-011**: Creating an import MUST be refused unless the requester is themselves permitted to create and update the target kind (Secret or ConfigMap) in that namespace.
- **FR-012**: Import status MUST expose a synced condition, last sync time, source version and, when not synced, a machine-readable reason and human-readable message.

**Authorization invariants**

- **FR-013**: Shared data MUST only ever be delivered to a namespace that the export authorizes at the time of delivery. Authorization is re-evaluated on every sync, not only when the import is created.
- **FR-014**: No action available to a consuming namespace's users — including creating namespaces, labelling or annotating their own namespace, or timing creation — may grant access the export's owner has not granted. There is no consumer-side bootstrap or grace window.
- **FR-015**: Operator-excluded namespaces (default: `kube-system`, `kube-public`, `kube-node-lease`; operator-configurable) MUST never match a consumer selector and never receive pushed objects.
- **FR-016**: Export and import statuses MUST be writable only by the system, not by namespace users.

**Push**

- **FR-017**: For a push export, the system MUST deliver the object under the configured target name (default: source name) and representation to every namespace that is an authorized consumer, is not excluded, and carries the label `sharing.k8s.io/accept-push: "true"`. A namespace that newly qualifies MUST be picked up within one resync period (10 minutes) without user action.
- **FR-018**: Creating a push export, or switching an export to push, MUST require a distinct permission that is not part of the default namespace `edit`/`admin`/`view` roles and is granted by the cluster operator.
- **FR-019**: When a namespace stops qualifying for a push, or the push export is deleted, the pushed copy MUST be retained with its last data, no longer updated, and no longer marked as managed.

**Materialized copies, adoption and conflicts**

- **FR-020**: Every object the system creates or adopts MUST be identifiable as managed by this feature and MUST record which export and import/push it came from. Copies carry only the shared keys; labels, annotations and ownership metadata of the source Secret are not copied.
- **FR-021**: The system MUST NOT modify or delete an existing object it does not manage unless adoption was explicitly requested on the import (or on the push export). Without that request, the existing object is untouched and a conflict is reported.
- **FR-022**: When adoption is requested and the existing object is of the requested kind and not system-managed, the system MUST take it over in place — never deleting and recreating it — replace its data with the shared data, keep it in sync, and record an `Adopted` event.
- **FR-023**: An object already managed for one import or push MUST NOT be taken over by another; the later claimant reports a conflict.
- **FR-024**: A managed copy that is changed or removed out of band MUST be restored on the next sync while its import or push remains authorized.

**Lifecycle**

- **FR-025**: When the source Secret or the export's key subset changes, every authorized local import and pushed copy MUST reflect the change within 60 seconds (p99).
- **FR-026**: When a namespace ceases to be an authorized consumer (removed from the list, or no longer matching the selector), its existing copy MUST be kept with its last synced data, MUST NOT receive further updates, MUST report `NotAConsumer`, and MUST appear in the export's status as no longer listed. Re-authorizing the namespace resumes syncing.
- **FR-027**: When an export is deleted, its imports MUST report `ExportMissing` and keep their last synced data.
- **FR-028**: When an import is deleted, the system MUST delete the local object it manages for that import, and nothing else.
- **FR-029**: When the source Secret is missing or lacks a requested key, affected copies keep their last data and report the specific reason.

**Peer clusters**

- **FR-030**: Peer clusters MUST be connected by the cluster operator, who registers each peer's cluster ID together with the endpoint(s) and trust anchors used to reach it. Imports refer to a peer only by cluster ID; namespace users cannot supply or override a peer's address or trust material.
- **FR-031**: The system MUST make outbound requests for remote imports only to operator-registered peer endpoints, MUST verify the peer against the operator-registered trust anchors, and MUST follow at most 3 redirects, each only to an endpoint registered for the same peer. Its credential MUST NOT be sent anywhere else.
- **FR-032**: The credential presented to a peer MUST be usable only at that peer: a credential obtained by one peer, or by anyone observing it, MUST NOT be accepted by a different peer or by the issuing cluster. Credentials are short-lived (at most 1 hour) and renewed before expiry.
- **FR-033**: The exporting cluster MUST return shared data to a remote request only when the caller authenticates as a connected peer cluster's sharing component (not any other identity from that cluster), and the export's remote consumers list that cluster ID and the namespace the request is made for. The response is the same rendered key set a local import would get.
- **FR-034**: Access to the remote-serving interface MUST NOT be included in any default namespace role; it is granted only to connected peers.
- **FR-035**: Remote imports MUST be refreshed on an operator-configurable period (default 60 seconds), so that source changes arrive within 2 minutes.
- **FR-036**: When a remote fetch fails, the import MUST report `RemoteUnavailable` (or the specific authorization/not-found reason) with a message containing the failure class, the status code where one exists, and the peer's own error text only when the response is a well-formed API error. Raw response content MUST NOT be copied into status, events or metrics.

**Permissions**

- **FR-037**: Users holding the default namespace `edit` (and therefore `admin`) role MUST be able to create, update and delete pull exports and imports in their namespace without cluster-admin involvement.
- **FR-038**: Users holding the default `view` role MUST be able to read exports and imports including status, and MUST NOT thereby gain access to any Secret value.

**Observability**

- **FR-039**: The system MUST record events on imports for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted` and conflicts.
- **FR-040**: The system MUST expose operator metrics for sync outcomes, sync latency, remote fetch outcomes per peer, and consumer counts per exporting namespace.
- **FR-041**: No Secret value or fragment of one may appear in any status, event, metric label or log line produced by this feature.
- **FR-042**: Every write the system makes to a consuming namespace MUST be attributable in the audit trail to the sharing component and, through the copy's recorded origin, to the export and import/push that caused it.

**Rollout and tooling**

- **FR-043**: The feature MUST be off by default and enabled by an alpha feature gate (`CrossNamespaceSecretSharing`). While off, exports and imports cannot be created and no syncing occurs.
- **FR-044**: Disabling the feature after use MUST leave existing copies in place as ordinary objects; re-enabling MUST resume syncing without data migration.
- **FR-045**: The command-line tool MUST support creating exports and imports and describing them, showing condition, last sync time, source version, reason and message for imports and the consumer list for exports.

### Key Entities

- **Secret export**: The owner's declaration that one Secret in their namespace is shared. Holds the Secret name, optional key subset, consumers (names and/or selector), distribution mode, push target name and representation, permitted representations, adoption request (push), and remote consumers. Its status reports who currently holds a copy.
- **Secret import**: A consuming namespace's request for a copy. Holds the export reference, system-set binding to the export instance, optional peer cluster ID, target name, representation, key mapping and adoption request. Its status reports sync health.
- **Source Secret**: The single authoritative copy, living with its owner.
- **Materialized copy**: The Secret or ConfigMap in a consuming namespace, marked as managed and carrying its origin. An ordinary object under that namespace's access rules.
- **Consumer**: A namespace (local) or a cluster-ID-plus-namespace pair (remote) authorized by the export.
- **Peer cluster**: Another cluster the operator has connected, identified by cluster ID, with operator-registered endpoints and trust anchors.
- **Excluded-namespace set**: Operator-defined namespaces that selectors never match and pushes never reach.
- **Push acceptance**: A namespace's label declaring it receives pushed objects.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A change to a source Secret reaches 99% of same-cluster consumers within 60 seconds and consumers in peer clusters within 2 minutes.
- **SC-002**: In a cluster of 4,000+ namespaces, a pushed credential reaches all accepting namespaces in under 2 minutes after rotation (partner baseline: 3h40m).
- **SC-003**: An owner can share a Secret with another namespace, and that namespace can consume it, with zero cluster-admin actions and zero changes to consuming Pod specs.
- **SC-004**: A rotation requires exactly one change by the owner and zero changes by consuming teams.
- **SC-005**: In testing, 100% of attempts by a non-authorized namespace or non-connected cluster to obtain shared data fail, including attempts that rely on namespace labels, namespace age, user-supplied addresses, or reuse of another party's credential.
- **SC-006**: After an owner removes a consumer and rotates, 0% of removed consumers hold the new value, and 0 existing copies were deleted by the removal.
- **SC-007**: A read-only user can determine whether an import is healthy, when it last synced and why it failed in a single command, and across all states tested 0 Secret values are visible to that user.
- **SC-008**: Migrating a namespace from an existing replicator completes with 0 Pod restarts and 0 seconds during which the target Secret is absent.
- **SC-009**: In tests of every conflict case, 0 pre-existing objects are modified or deleted without an explicit adoption request.
- **SC-010**: Across pilot fleets, fewer than 1% of imports stay non-synced for more than 10 minutes.
- **SC-011**: With the feature disabled, behavior of clusters is unchanged from a release without it.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to consult; these were decided here and should be confirmed at the design-partner review. In each case the PRD text conflicted with its own goal G1 ("the owner decides; nothing a consuming team does can widen that list"), with G6 ("observable without reading values"), or with basic isolation between namespaces.

- **GitOps bootstrap window removed (PRD §10.3, §6.2).** The PRD lets any namespace under 15 minutes old that labels itself `sharing.k8s.io/bootstrap-from: <ns>` import every export of `<ns>`. Where teams create their own namespaces — the PRD says most partner clusters — that gives any tenant every exported Secret, and under the PRD's delisting rule they keep it. Replaced by FR-014; the GitOps need is met by refuse-and-retry and by owners pre-listing namespace names.
- **Delisted consumers keep their copy but stop receiving updates (PRD FR-11).** The PRD has delisted namespaces "keep following the export", which leaves owners with no way to revoke. FR-026 keeps the partner requirement that mattered (never delete a Secret from under running Pods) and makes rotation an effective revocation.
- **Authorization is checked at every sync, not only at creation (PRD §6.2).** Follows from the above; also closes paths around a creation-only check (editing an import afterwards, or supplying the binding by hand).
- **Push requires a separate, operator-granted permission (PRD FR-3, §8).** Under the PRD, anyone with `edit` in one namespace could write an object of their choosing, under a name of their choosing, into every namespace that accepts pushes — which the recommended namespace template makes all of them. Push is the platform team's tool (PRD §3); pull stays self-service, so G3 is intact.
- **Adoption is opt-in, never implicit (PRD §7).** The PRD overwrites whatever object already has the target name. Combined with push that is cross-namespace overwrite of other teams' Secrets and ConfigMaps; even for pull it is silent data loss on a typo. Migrations set one extra field (FR-021, FR-022).
- **Peer addresses and trust anchors come from the operator, not from the import (PRD FR-8, §9).** The PRD lets any namespace user name an arbitrary server URL and CA, to which the control plane then connects and sends its peer credential. That is a request-forgery primitive from the control-plane network and hands a credential valid at every peer to whoever runs that URL. FR-030/FR-031 match the PRD's own persona ("the fleet operator wires clusters together once"). Redirects are limited to the same peer's registered endpoints.
- **One credential per peer, not one for all (PRD §9).** A shared audience lets any peer replay the credential against any other peer and impersonate this cluster (FR-032).
- **Peer identity is the peer's sharing component only (PRD §9).** As written, any token from the peer's issuer with the sharing audience maps to the peer identity, and default namespace roles can mint such tokens (FR-033).
- **No raw response bodies in status (PRD §11).** The PRD copies the first 512 bytes of a remote response into a field `view` users can read. That can surface Secret data from a malformed success response, or internal content from whatever answered. FR-036 keeps the diagnostic value: failure class, status code and well-formed API error text.
- **ConfigMap delivery needs the owner's consent (PRD FR-7).** A ConfigMap is readable by `view`; the consumer alone choosing it downgrades the owner's Secret without the owner knowing (FR-005).
- **Creators must hold the underlying rights (addition).** Managing exports/imports must not let someone read a Secret, or write a Secret/ConfigMap, they could not otherwise (FR-007, FR-011). The default roles satisfy this already; custom roles are the case it guards.

### Other assumptions

- PRD open questions resolved for alpha: the kind is named `SecretImport`; key mapping is rename-only, no templating; no `who-uses` command (export status suffices); no per-namespace push target-name overrides; ServiceAccount-scoped consumers deferred to beta.
- `kubectl sharing migrate --from=reflector` is a stretch goal and out of scope for this specification.
- Out of scope, as in the PRD: replacing external secret managers, new encryption, ServiceAccount-granularity sharing, any UI.
- A copy delivered as a Secret keeps the source Secret's type when the shared keys still satisfy that type (so pull secrets keep working), and is otherwise a generic Secret.
- Pushed copies whose namespace stops qualifying are retained rather than deleted, by analogy with the PRD's rule for imports.
- Explicitly listing an operator-excluded namespace as a pull consumer is allowed; exclusion applies to selectors and pushes, as the PRD states.
- Namespace-label hygiene (who may set `sharing.k8s.io/accept-push` or labels that selectors match) is the cluster operator's responsibility, as with other label-driven policy; documentation will say so.
- Connecting peers relies on the cluster's existing mechanism for trusting external identity issuers; operators perform that setup once per pair of clusters.
- The sharing component necessarily holds cluster-wide read and write on Secrets and ConfigMaps. This is accepted for alpha because it is a first-party control-plane component, and it is why FR-013 to FR-023 constrain what it will do on a user's behalf.
- Rotation targets assume a healthy control plane and, for peers, network reachability between clusters.
- Dates and release targets (alpha v1.39, beta v1.41) are planning inputs, not requirements of this specification. A KEP follows separately.
