# Data Model: Change Events

The canonical records are namespaced app-platform resources in the owning organization. Destination organizations receive event projections in their own namespace so readers can inspect events under local annotation permissions. Annotation markers and silences are projections/actions, not owners of event identity or history.

## ChangeSource

- **Identity**: Resource UID and namespace (owning organization ID); stable across edits, soft deletion, and restoration.
- **Fields**:
  - `name`, `description`, and supported sender formats (`github`, `gitlab`, `argocd`, `generic`). One source may accept multiple formats.
  - `state`: `active`, `disabled`, or `deleted`; `deletedAt` and `purgeAt` for recovery retention.
  - `defaultLabels`: string map; delivery labels override matching keys.
  - `linkedDashboards` and `linkedFolders`: optional UIDs for dashboard setup defaults.
  - `ingestPath`: source-specific opaque identifier; the externally presented address is derived from it.
  - `credentialRefs`: secret-store references for active and previous signing credentials; `previousValidUntil` supports 24-hour rotation overlap. Secret values are never returned by ordinary reads.
  - `enrichment`: enabled state and optional GitHub/GitLab host and credential references.
  - `quieting`: enabled state, duration (default 15 minutes, maximum 2 hours), and silence matcher policy.
  - `destinationOrgIDs`: additional destination organizations. Owning organization is implicit and always receives each event.
  - `createdAt`, `updatedAt`, and optional provisioned ownership/source metadata.
- **Relationships**: Owns many ChangeEvents and DeploymentWindows; each accepted event is projected to the owning organization and configured destinations.
- **Validation**: Name unique within the owning organization; only organizations the managing user may select can be added; source count respects instance quota; labels and destination count are bounded by API limits; provisioning-owned sources cannot be edited through the UI.

## ChangeEvent

- **Identity**: Event UID, source UID, and owning namespace. Optional provider delivery ID is unique within a source for retry deduplication.
- **Fields**:
  - `kind`: deployment start/finish/failure/rollback, configuration change, feature-flag change, or custom change.
  - `occurredAt`, `receivedAt`, `message`, optional `author`, optional `deploymentID`.
  - `sourceNameSnapshot`, `labels`, `links`, `repository`, ordered commit references, and provider event type.
  - `receivedBody`: exact accepted request body, stored with size bounds and storage protections; request auth headers are excluded.
  - `processingState`: accepted, processing, complete, or retryable failure; internal timestamps and error category support controller retry and diagnosis.
  - `enrichment`: optional per-commit title, author, additions/deletions, pull/merge request number/title, and failure explanation.
  - `destinationOrgIDs` and per-destination projection state (annotation UID and delivery status).
- **Relationships**: Belongs to one ChangeSource; has zero or more commit enrichments and destination projections; may open, extend, or close a DeploymentWindow. Its logical event UID is preserved in every destination projection.
- **Validation**: Delivery source UID must resolve to an active or recoverably deleted source; disabled sources reject; body and collection sizes are bounded; provider event must be recognized and supported before event creation; at most 20 commits are enriched; Generic signed delivery timestamp must be within five minutes of receipt. If service is absent, the event applies to every service covered by the source; missing environment does not prevent recording or reading.

## Annotation Projection

- **Identity**: Annotation UID plus `changeEventUID`; one organization-wide annotation per destination organization and event.
- **Fields**: Event time, concise message, searchable tags (`change`, kind, service/environment labels), and the ChangeEvent UID link. No dashboard UID is set, so it is an organization-wide marker. No raw delivery or credentials are copied into annotation data.
- **Relationships**: Points to the ChangeEventProjection in the same destination namespace. That projection carries canonical event UID and source organization identity; it is created in the source organization and each configured destination.
- **Validation**: Projection is idempotent by destination organization plus event UID; readers must pass existing annotation read authorization before receiving marker data or opening event details.

## ChangeEventProjection

- **Identity**: Destination namespace plus canonical ChangeEvent UID; one projection per destination organization.
- **Fields**: Canonical event UID, source UID and owning organization, source-name snapshot, normalized event fields, labels, links, enrichment, exact received body, and destination projection state. The projection never contains source credentials or authentication headers.
- **Relationships**: Refers to the canonical ChangeEvent and is the destination-local detail resource linked from its Annotation Projection.
- **Validation**: Upsert is idempotent per destination namespace and event UID; preserve event labels and ordering across destinations. Projection is removed only under event/annotation retention policy, not when source configuration is purged.

## DeploymentWindow

- **Identity**: Resource UID; uniqueness key is source UID + destination organization + deployment ID while open.
- **Fields**: Source UID, destination organization, deployment ID, start time, end time, state (`open`, `closed`, `expired`), configured duration, latest ChangeEvent UID, related Alertmanager silence ID, and last update time.
- **Relationships**: Belongs to one source and destination organization; points to the latest start event and managed silence.
- **Validation / transitions**: A start creates a window or extends its end from the new event time. A finish/failure closes a matching open window immediately. Reconciliation is idempotent; closed windows are not reopened by duplicate finish/failure messages. Internal change-management labels are excluded from silence matchers. A missing deployment ID cannot match an existing window and therefore does not implicitly close another deployment.

## EnrichmentDetails

- **Identity**: Commit reference within a ChangeEvent, keyed by repository and commit SHA.
- **Fields**: Provider/host, SHA, title, author, additions, deletions, associated pull/merge request number/title, lookup state, and safe error detail.
- **Relationships**: Child data of ChangeEvent; absent when enrichment is disabled or no repository/commit data exists.
- **Validation**: Enrich at most 20 commits per event; public repositories may be queried without a token; self-managed API hosts must be explicitly associated with the source; errors and timeouts never block event visibility.

