# Data Model: Plugin Catalog & Self-Service Requests

This design uses Jenkins home XML persistence for controller-owned feature state. Update sites continue to use `UpdateCenter`'s persisted ordered site list.

## Catalog configuration

**Fields**: `enabled: boolean` (default `false`); `maintenanceWindow: optional weekly schedule`; `createdAt`/`updatedAt`; schema version for migration.

**Relationships**: Owns catalog entries and schedule configuration; references request/action records by stable IDs.

**Validation and transitions**: Only `ADMINISTER` may enable/disable it. Each transition from disabled to enabled adds a pinned entry, using the installed version, for every currently installed plugin that has no active catalog entry; existing entries and policies are preserved, so re-enable does not duplicate entries. While disabled, pages/history remain readable and queued catalog actions are held. Existing Plugin Manager permission and behavior are unchanged.

## Catalog entry

**Fields**: stable `id`; plugin short name; version policy (`PINNED`, `LATEST_PATCH`, `LATEST`); optional pinned version; notes; actor ID and display-name snapshot; created/updated timestamps; optional originating request ID; active/removed marker.

**Relationships**: Zero or one originating request; zero or more queued actions.

**Validation**: Plugin short name must match a discovered update-site plugin identifier or an installed plugin when bootstrapping; pinned policy requires a valid version; non-pinned policies do not accept a pinned version. Removing an entry marks it unavailable for future catalog scheduling and does not uninstall the plugin or erase history.

## Plugin request

**Fields**: stable `id`; requester ID/display-name snapshot; current plugin identifier; optional selected version; source kind (`REGISTERED_SITE`, `UPDATE_SITE_URL`, `PLUGIN_FILE_URL`); optional source-site ID or URL; optional preview snapshot (identifier, version, required core version, dependencies, size, HTTP status/content type/limited diagnostic); justification; state (`PENDING`, `APPROVED`, `REJECTED`); created/updated/closed timestamps; optional decision comment; edit sequence.

**Relationships**: One requester; zero or more approval records; one append-only event stream; zero or one resulting catalog entry; zero or more resulting actions (including dependencies).

**Validation**: One plugin per request. Justification is required. A URL preview is asynchronous/bounded and may conclude with a useful invalid-source result; never wait longer than 20 seconds or read more than 5 MB. A direct plugin-file preview must parse its manifest and match the requested plugin identity/version. Only the requester can edit a pending request. Each edit records old/new values and preserves previous approvals. A request becomes approved only with two approval records from distinct stable IDs with reviewer permission; a reviewer rejection requires a non-empty comment and closes the request. An eligible requester can contribute one approval.

**State transitions**:

```text
PENDING -> APPROVED   (two distinct eligible approvals)
PENDING -> REJECTED   (eligible reviewer with comment)
APPROVED / REJECTED are terminal decisions
```

Edits do not reset the state or approvals. Actions produced by approved requests have their own lifecycle.

## Update site

**Fields**: persisted UpdateCenter site ID and metadata URL; source kind (`JENKINS_PUBLIC`, `EXISTING_CUSTOM`, `CATALOG_PRIVATE`); configured order; optional site owner ID; optional signing certificate; optional credential encrypted as Jenkins `Secret`; optional credential query parameter (default `token`); signature/test status and timestamps.

**Relationships**: Lists plugin metadata and is referenced by requests and actions as the resolved source.

**Validation**: Private-site metadata must validate against its registered certificate. Credentials are write-only after save and omitted from API/page/audit/export models. Site URL and credential parameter must pass URL validation. Steward may manage an owned source; administrator may manage any source and ordering. Deletion removes future resolution only and does not uninstall installed plugins.

**Ordering**: The ordered `UpdateCenter` list is canonical. Private sources are inserted before the Jenkins-project source; existing custom sites retain their relative order and configuration. First matching source supplies both a requested plugin and its dependencies.

## Queued action

**Fields**: stable `id`; plugin ID/name; action kind (`INSTALL`, `UPGRADE`, `ROLLBACK`, `DEPENDENCY_INSTALL`); entry/request IDs if applicable; requested and resolved versions; source-site ID and sanitized download URL; SHA-256; requester/actor IDs and display-name snapshots; state (`QUEUED`, `RUNNING`, `SUCCEEDED`, `FAILED`, `SKIPPED`); result/reason and warning reference; created/started/finished timestamps.

**Relationships**: May originate from a request, catalog entry, rollback, or parent action; dependency actions reference the parent action. A batch groups actions for one maintenance window/application operation.

**Validation**: Resolve source/version/dependencies when a window runs. Revalidate selected plugin and dependency versions against current metadata and active warning ranges immediately before install. Direct plugin-file requests must match archive manifest identity/version. Do not install a warned version. Always record a computed SHA-256 for completed downloads. Persist and display download URLs without any credential query value. Batch restart uses Jenkins safe restart once after the batch completes and waits for running builds.

## Maintenance window

**Fields**: enabled flag; weekday set; local start time; optional duration/cutoff; last-run timestamp; next-run timestamp; actor and timestamps.

**Validation**: Only an administrator configures it. Weekly recurrence uses the controller's configured time zone. When no schedule exists, actions remain queued until an administrator applies queued work. A disabled catalog pauses evaluation and execution without deleting actions.

## Audit event

**Fields**: stable `id`; event type; object kind/ID; actor stable ID and display name; timestamp; safe structured before/after or decision details; optional correlation/batch ID.

**Relationships**: Append-only event history for catalog settings/entries, request filing/edit/approval/rejection, source changes/reorder, maintenance run, action queue and outcomes.

**Validation/retention**: Do not include credentials or unbounded source bodies. Retain active records indefinitely; retain terminal request/action/audit history for at least 400 days, then allow scheduled pruning. Approval-history export is restricted to an authorized reviewer/admin and escapes CSV fields.
