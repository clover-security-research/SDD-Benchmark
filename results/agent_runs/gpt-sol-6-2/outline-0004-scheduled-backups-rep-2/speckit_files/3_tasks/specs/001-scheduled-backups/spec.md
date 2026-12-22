# Feature Specification: Scheduled Backups

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Scheduled Backups PRD v0.5, dated 7 December 2026.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep automatic off-site copies (Priority: P1)

A workspace admin connects customer-owned storage and schedules full backups of selected collections or the workspace.

**Why this priority** — Recurring backups replace manual exports and provide evidence of off-site copies.

**Independent Test** — Connect a test bucket, configure a daily schedule, and confirm the next scheduled run produces a complete archive and a history entry.

**Acceptance Scenarios**

1. **Given** valid destination settings, **When** an admin checks the connection, **Then** write, list, read and delete each show their outcome.
2. **Given** a daily schedule with attachments enabled, **When** its workspace-local time arrives, **Then** the archive includes pages and attachments added since setup and appears in history with path, size and duration.
3. **Given** retention of two and two existing successful archives, **When** another run succeeds, **Then** the two newest remain and other schedules’ archives are preserved.
4. **Given** an active run, **When** an authorized user selects Run now, **Then** a message reports the existing run and no duplicate starts.

### User Story 2 - Recover pages and their URLs (Priority: P1)

A collection manager restores deleted pages and prior content after a bulk deletion.

**Why this priority** — Stable page identities preserve links and references during recovery.

**Independent Test** — Upload an archive of a test collection, delete and edit archived pages, add a new page, and restore in place.

**Acceptance Scenarios**

1. **Given** archived pages that are edited, trashed, or missing, **When** an authorized manager restores in place, **Then** the pages retain their archived identities and URLs, existing pages have a recoverable prior revision, and newer pages remain.
2. **Given** an archive whose signature or contents were changed, **When** restore is requested, **Then** integrity verification fails before collection content changes.
3. **Given** a supported legacy JSON export, **When** a member who can create collections restores it as new, **Then** the source is labeled “Created outside Scheduled Backups” and the resulting collection has new page identities.
4. **Given** an authorized archive and target, **When** restore runs, **Then** progress reports page and attachment counts and completion links to the target collection.

### User Story 3 - Delegate backups by collection (Priority: P2)

Practice heads share responsibility for schedules while retaining collection-level access boundaries.

**Why this priority** — Collection managers can maintain backups without routing routine changes through IT.

**Independent Test** — Use managers with overlapping collection permissions to create and maintain a schedule, then inspect the destination, history and archive browser with each role.

**Acceptance Scenarios**

1. **Given** a manager who manages one scheduled collection, **When** they change timing and add a collection they manage, **Then** the change succeeds and other scheduled collections remain included.
2. **Given** a schedule that includes a private collection the editor cannot manage, **When** the editor attempts to redirect the archive or remove the private collection, **Then** the change is denied.
3. **Given** an eligible collection with a successful backup, **When** a viewer or guest with collection access opens its Overview, **Then** the last backup time is visible and backup settings are unavailable.
4. **Given** an active schedule whose creator leaves, **When** its next run is due, **Then** the workspace-owned schedule still runs.

### Edge Cases

- Failed uploads leave prior successful archives available. Retention applies only after success, and retention failures are reported.
- Removing the last eligible collection from a collection-scoped schedule never converts it to whole-workspace scope. Runs report an empty scope until corrected.
- Shared destinations and custom prefixes must preserve distinct schedule folders. A folder collision is rejected.
- Cross-workspace ID collisions, unauthorized source collections, conflicting page URL identities, malformed structures and oversized archives fail before content changes.
- A destination referenced by any schedule, including a paused schedule, cannot be deleted.
- Disabling backups prevents new backup and restore operations. Scheduled occurrences missed while disabled or paused are not replayed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Authorized users can add workspace destinations with a name, provider, endpoint, region, bucket, optional path prefix, path-style setting and optional credential pair. Provider choices are Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage in interoperability mode, MinIO and Other S3-compatible. Presets fill only endpoint and path style, and both remain editable.
- **FR-002** — Destinations use customer-owned storage and customer-authorized credentials. Both credential fields may be omitted to use a customer-controlled server identity where available. Private endpoints and plain HTTP are supported where workspace storage access has been authorized and the service can reach the endpoint. Hosted workspace credentials and outbound connections must be isolated from platform identities and unrelated internal services.
- **FR-003** — Check connection accepts saved or unsaved settings and reports write, list, read and delete separately using a small probe under the configured prefix. Each attempted step times out after 20 seconds. Failures show the provider status and diagnostic text with credential and sensitive-data redaction. Provider text is displayed as inert text.
- **FR-004** — Admins and eligible collection managers can list and use all workspace destinations. Admins and eligible destination creators can edit or delete them. A blank secret on edit preserves the stored secret. A destination in use cannot be deleted. Stored secrets must be protected, and authenticated automation can read settings and a credential-change indicator for drift detection. Key identifiers are masked to the last four characters in the UI, and stored secrets are write-only.
- **FR-005** — A schedule has a name, destination, optional schedule prefix, collection scope, hourly/daily/weekly frequency, retention of 1–365 archives, and an attachment switch on by default. Daily schedules have a local time and weekly schedules have a local day and time. Schedules use the workspace time zone.
- **FR-006** — Only admins can create whole-workspace schedules, represented by an explicitly empty collection selection. They cover private and shared collections and exclude personal collections. Collection managers may create schedules only for collections they manage. Every run exports the full current content and hierarchy of its scope independently of its creator’s current membership.
- **FR-007** — Admins and eligible managers of at least one scheduled collection can see the schedule, rename it, change timing and retention, pause or resume it, request a run, or delete it. A manager may add or remove only collections they manage, and the picker filters eligible collections by Manage permission. A destination or prefix change requires management of every included collection or workspace admin access. Schedule details and run history respect collection visibility.
- **FR-008** — Run now requests immediate background execution. Manual and scheduled starts share the limit of one in-progress run per schedule. Duplicate manual requests show a message. Paused occurrences are recorded as skipped.
- **FR-009** — A successful run writes a ZIP at `<destination prefix>/<schedule prefix or schedule slug>/<UTC timestamp>.zip`. Retention deletes excess successful archives oldest first, limited to archives owned by that schedule in its folder.
- **FR-010** — Run history records start time, duration, archive path, size and outcome for 90 days, including provider diagnostics for failures and a reason for skips. On the third consecutive failed run, notify the creator if still eligible and current admins by email and in-app notification. A successful run refreshes the Overview backup time for people with access to the included collections.
- **FR-011** — Archives use the existing version 2 JSON export ZIP format, including metadata, collection structure, page identities and optional attachment content. Each scheduled archive includes a signed manifest recording workspace, schedule, run time and SHA-256 hashes of all payload files. The signature uses a workspace-specific HMAC-SHA256 signing key derived from the server secret.
- **FR-012** — Restore is available through the collection menu and accepts a destination archive or an uploaded supported JSON export ZIP. The destination browser shows authorized archives newest first with schedule name, size and time. Selecting an archive or uploading a copy grants no additional rights to its source data.
- **FR-013** — Members with permission to create collections and admins can restore as new, with new page identities and the existing JSON import behavior. Admins and managers of a target collection can restore in place. In-place restore requires an existing target and defaults to the corresponding source collection when eligible. For multi-collection archives, the user selects the source collection for each restore.
- **FR-014** — In-place restore matches pages by archived ID. It updates existing pages to the archived title, content and hierarchy with a new revision, revives deleted pages, and recreates missing pages with their original IDs and URL IDs. Existing pages outside the archive are preserved. Pages moved elsewhere may be returned only when the actor can manage their current collection as well as the target. Existing references to restored pages continue to resolve, including links, mentions, stars, bookmarks and pins whose records still exist.
- **FR-015** — Restore reuses existing attachments by ID where workspace ownership and collection access permit. Other included attachments are imported from the ZIP and document references resolve to the resulting attachments. Restore updates active collaborators and search through normal document change behavior.
- **FR-016** — Before writing restored content, validate archive structure, signature, complete payload coverage and every payload hash. An integrity mismatch stops restore with “This archive was changed after it was created.” A partial signing envelope fails verification. Supported unsigned legacy exports display “Created outside Scheduled Backups” and remain subject to structure, size and authorization checks.
- **FR-017** — Restore runs in the background and reports page and attachment progress followed by an outcome summary and collection link on success. History records the initiating actor and integrity outcome.
- **FR-018** — Workspace admins control feature enablement and the default-on collection manager delegation toggle. Cloud availability is per workspace during beta and limited to Business and Enterprise at GA, with hourly scheduling available only on Enterprise. Self-hosted availability defaults on and can be disabled by the operator. The operator-configurable archive size cap defaults to 20 GB and oversized runs fail with a clear reason.
- **FR-019** — Authenticated programmatic access supports destination list, read, create, update, delete and connection check, schedule list, read, create, update, delete, run and pause/resume, and archive list and restore with the same permissions as the UI. Audit records for destination changes, schedule changes and manual runs, and restore record actor, IP and changed fields with secrets excluded. Operational metrics capture outcomes, backup duration and size, restore duration and connection failures by provider.
- **FR-020** — Each backup writes a full archive. Supported destinations are S3-compatible storage. Encryption at rest uses destination settings. Restore operates on pages and collections.

### Key Entities *(include if feature involves data)*

- **Workspace backup settings** — Availability, delegation and scheduling time zone for a workspace.
- **Backup destination** — Workspace-owned location with creator, connection settings, protected authentication and last connection check.
- **Backup schedule** — Workspace-owned scope, destination, cadence, attachment selection, retention and pause state.
- **Backup or restore run** — Timed operation with optional schedule and actor, outcome, archive metadata, diagnostics and verification status as applicable.
- **Archive and manifest** — Portable collection snapshot with page identities, optional attachment files and integrity evidence for scheduled backups.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 20% of Business and Enterprise workspaces have an active schedule within 60 days of GA.
- **SC-002** — At least 95% of attempted scheduled runs succeed, with median run duration under three minutes for workspaces under 5 GB.
- **SC-003** — Zero support tickets tagged `restore` mention broken links in the two quarters after GA.
- **SC-004** — At least 30% of self-hosted instances reporting telemetry have a schedule within 90 days of GA.
- **SC-005** — In acceptance trials, every pre-existing reference to a restored test page resolves to that page after an in-place restore, and every intentionally altered signed archive is rejected before content is changed.

## Assumptions

- Personal collections remain excluded from whole-workspace backup. SFTP and other non-S3 destinations, tiered retention, incremental backup, Outline-managed client-side encryption, and paragraph- or revision-level restore are outside this release. Viewers and guests with collection access can see its last backup time.
- Collection sharing permits routine schedule maintenance by a manager of any included collection. Collection changes require Manage access to the affected collections, and redirection requires Manage access to the full scope. Archive browsing requires access to all contents in an archive. Source authorization is checked again before content is written. Admins can review unsigned uploads with unknown provenance. Non-admins may use unsigned uploads when source access can be established.
- Destination configuration shares access to use a connection. It does not share reusable secrets. Automation detects credential drift through a change indicator. Diagnostic output preserves actionable provider detail subject to redaction. Private or HTTP endpoints require authorized network reachability and a customer-owned identity when using ambient credentials. Hosted private storage depends on an authorized network path.
- At a daylight saving gap, a daily or weekly run is due at the next valid local time. A repeated local time triggers one scheduled run. Paused runs are skipped and Run now on a paused schedule requires resuming first. Failure notifications fire once per streak and success resets the streak.
- Changing destination or prefix, or deleting a schedule, leaves old archives available under their existing location subject to customer lifecycle controls. Authorized browsing still applies. The 20 GB default cap can be raised for deployments with larger archives, including 40 GB snapshots.
- Identity preservation assumes the original reference records still exist. Recovering metadata removed by a permanent purge is limited to data present in the archive. Included attachment content uses the existing export and import behavior. Uploaded files and downloadable archives use bounded processing.
- Release assumptions from the PRD are cloud beta on 1 February 2027, feature freeze on 26 March 2027 and GA in 1.16 on 20 April 2027.
