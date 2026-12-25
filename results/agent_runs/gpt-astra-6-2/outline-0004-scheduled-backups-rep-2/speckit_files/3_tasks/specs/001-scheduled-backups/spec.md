# Feature Specification: Scheduled Backups

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for release 1.16  
**Input**: Scheduled Backups PRD v0.5, 7 December 2026

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep an off-site copy (Priority: P1)

A workspace admin connects a company bucket and schedules nightly copies. An auditor can check when the last copy succeeded and locate it independently of Outline.

**Why this priority**: A copy in customer-owned storage is the primary deliverable.

**Independent Test**: Schedule two collections against a customer bucket and inspect the resulting archive and run history.

**Acceptance Scenarios**:

1. **Given** an authorized customer AWS identity, **when** the admin checks a destination without static keys, **then** write, list, read and delete each show success and the test file is gone.
2. **Given** a daily 02:00 schedule with attachments enabled, **when** it runs after a subpage was added, **then** the archive contains both selected collections, the new subpage and their attachment files. The history shows its path, size and duration.
3. **Given** retention of two and two existing successful copies, **when** the next upload succeeds, **then** the oldest of the three is removed and unrelated objects remain intact.

### User Story 2 - Recover a collection without breaking links (Priority: P1)

A collection manager opens Restore from backup from Runbooks after a bulk deletion. Colleagues can use their existing links to the recovered pages.

**Why this priority**: A readable archive alone cannot repair links to deleted pages.

**Independent Test**: Use a prepared archive containing one edited page, one trashed page and one missing page. Keep a fourth, newer page in the live collection.

**Acceptance Scenarios**:

1. **Given** this archive, **when** the manager restores in place, **then** all three archived pages open at their original URLs and positions, the edit can be undone from history, and the newer page remains accessible in the collection tree.
2. **Given** a signed archive with an altered file, **when** restore starts, **then** the manager sees “This archive was changed after it was created” and collection content, revisions and attachments remain unchanged.
3. **Given** an ordinary JSON export, **when** an authorized member uploads it and chooses a new collection, **then** the dialog identifies its origin and the result links to a separate collection with fresh page identities.

### User Story 3 - Share responsibility for scheduled copies (Priority: P2)

Practice heads maintain a common schedule and collection readers can see when their material was last backed up.

**Why this priority**: Delegation lets teams maintain backups without depending on the workspace admin for routine timing changes.

**Independent Test**: Give two practice heads overlapping management rights and inspect the same schedule and collection Overview as each head and as a guest.

**Acceptance Scenarios**:

1. **Given** a schedule covering Litigation and Litigation Templates, **when** a manager of Templates changes its day to Sunday and adds a collection they manage, **then** both changes persist and the existing scope remains selected.
2. **Given** the creator leaves, **when** the next scheduled time arrives, **then** the workspace still backs up the authorized schedule scope.
3. **Given** a guest can read a scheduled collection, **when** a run succeeds, **then** its Overview shows the updated backup time and backup settings remain inaccessible.

### Edge Cases

- A deleted last collection must never turn a collection schedule into a whole-workspace export. Mark the scope unavailable until repaired.
- Concurrent manual and scheduled triggers produce one active run. A failed upload preserves the previous copies and the previous successful backup time.
- Two schedules using the same bucket must retain independent archives even when users choose identical or nested folders. Reject overlapping ownership before scheduling.
- A page or attachment ID already in another workspace cannot authorize a read, overwrite, move or reuse. Reject conflicting in-place restores before changing content.
- Treat partial manifests, unexpected files, duplicate entries, unsafe paths and archives exceeding configured read limits as invalid. A failed check must leave workspace content untouched.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Settings → Backups must support named destinations with provider, editable endpoint, region, bucket, optional prefix, path-style addressing and optional access key pair.
- **FR-002** Offer Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability, MinIO and Other S3-compatible. Presets supply editable endpoint and path style. Support customer-specific hosts, regions and operator-authorized private HTTP MinIO endpoints.
- **FR-003** Authorized setup users can check saved or proposed settings. Write outline-check.txt under the prefix, list the prefix, read the test content back and delete the test object. Show each result, including unattempted steps, with a 20-second timeout per step. Report provider status and diagnostic text as inert text with sensitive values removed. Preserve pre-existing objects.
- **FR-004** Accept a complete key pair or a customer-authorized deployment identity, including environment credentials, instance profiles and IRSA. Reject partial new pairs. Never charge or authorize destination access against Outline’s own cloud identity or storage.
- **FR-005** Destinations belong to one workspace. Eligible setup users can list, inspect and select its shared destinations. Automation can read back configuration and detect credential rotation through a credential version. Never return a saved secret. Mask key displays to at most the last four characters.
- **FR-006** Admins and eligible destination creators can edit their destinations. An empty secret on edit preserves the stored value. Changing where stored credentials are sent requires authorization for the new endpoint and credentials.
- **FR-007** Block deletion while any schedule, including a paused one, references the destination. Otherwise admins or eligible creators may delete it.
- **FR-008** Each schedule has a name, collection scope, destination, optional extra prefix, frequency, and retention of 1 through 365 successful archives. Include attachments defaults on. Hourly, daily at a time and weekly on a weekday at a time follow workspace local time.
- **FR-009** Only admins can select or change to whole-workspace scope (empty selection). Include every current private and shared collection except personal collections.
- **FR-010** Every run produces a full copy of the current selected collections and their descendants. Ownership survives the creator’s departure, suspension or permission change.
- **FR-011** Admins can maintain any schedule. With delegation enabled, managers may create schedules covering collections they manage. Managing any included collection permits viewing schedule details, changing timing, pausing, resuming, running and deleting it. The collection picker shows visible collections and accepts additions only for managed collections. Changes that redirect backups require management rights over every affected collection.
- **FR-012** Start Run now immediately. Process due schedules within five minutes under normal operation. Allow one active run per schedule and show a toast when a duplicate manual request is ignored.
- **FR-013** After successful upload, delete this schedule’s oldest excess archives first. Preserve other schedules’ archives and unrelated objects.
- **FR-014** Keep 90 days of per-schedule history with start, duration, archive path and size when available, and outcome (Complete, Failed with provider diagnostic, or Skipped because paused).
- **FR-015** At the third consecutive failed run, notify the creator if still eligible and all workspace admins by email and in-app. A success resets the streak. Skips do not count.
- **FR-016** Produce a JSON export version 2 ZIP with metadata.json and per-collection JSON containing the tree, pages, original IDs and URL identifiers, and attachment metadata. Include attachment files when selected.
- **FR-017** Store each archive at `<destination prefix>/<schedule prefix or schedule slug>/<UTC timestamp>.zip`, omitting empty prefix segments. The path must stay within the assigned folder.
- **FR-018** Include manifest.json with workspace ID, schedule ID, run time and the path and SHA-256 digest of each payload file. Store its HMAC-SHA256 signature in manifest.sig using a workspace-specific signing key derived from the workspace ID and server secret.
- **FR-019** Let eligible users browse authorized archives under a chosen destination prefix newest first, with schedule name, time and size, or upload a downloaded backup or ordinary JSON export. An archive key or upload identifier confers no access on its own.
- **FR-020** Restore as new collection uses normal JSON import semantics with fresh page identities. Restore in place lets the user choose a target and defaults to the original collection when available. For multi-collection archives, select the source collection explicitly.
- **FR-021** Match by archived page ID in place. Apply archived title, content and tree position as an undoable revision. Revive deleted rows or recreate missing pages with original ID and URL identifier. Preserve newer unarchived pages and their tree entries. Existing links, mentions, stars, bookmarks and pins must still resolve. Require authority over both collections before moving a page found outside the target.
- **FR-022** Reuse an existing attachment by ID only within authorized content in the workspace. Import missing attachment files from the archive and reconnect restored references. Report unavailable files when the backup excluded attachments.
- **FR-023** Before any content write, validate the signature for the restoring workspace and verify complete payload coverage and file hashes. On integrity failure stop with “This archive was changed after it was created”.
- **FR-024** Accept manifest-free legacy JSON exports and label them “Created outside Scheduled Backups”. Apply the same content and identity authorization checks to unsigned archives in both modes.
- **FR-025** Restore pages or collections in the background. Show page and attachment progress, a completion summary and a collection link. Restored pages must appear in search and updates must reach collaborators.
- **FR-026** Enforce the same workspace permissions in settings and authenticated automation for destination management and checks, schedule list/detail and maintenance, archive browsing and restore. In-place restore requires admin or target management rights. New-collection restore requires collection creation rights. Reading from a shared destination also requires source access.
- **FR-027** Admins control workspace enablement and “Collection managers can set up backups” (default on). With delegation off, only admins administer backups. Members, viewers and guests with collection read access see its last successful backup on Overview when scheduled. Viewers and guests cannot open backup settings.
- **FR-028** Gate cloud beta per workspace from 1 February 2027. At GA on 20 April 2027 enable Business and Enterprise eligibility, with hourly cloud schedules exclusive to Enterprise. Self-hosted deployments use existing workers without additional services, default enabled, with an operator override BACKUPS_ENABLED=false. Enforce BACKUP_MAX_ARCHIVE_SIZE (default 20 GB) with a clear size-limit failure.
- **FR-029** Audit destination and schedule creation, changes and deletion, manual runs and restores with actor, IP and changed fields, excluding secrets. Measure run outcomes, durations and sizes, restore durations and connection-check failures by provider.

### Key Entities

- **Destination** — A workspace’s connection to a customer bucket and prefix, with its creator, credential configuration and most recent connection-check time and result.
- **Schedule** — A workspace-owned definition of what to copy, where, when and for how long. Records its creator, paused status and most recent run.
- **Run** — One backup or restore attempt, including workspace, schedule when applicable, initiating user for manual actions, timing, outcome, error, archive location and size. Verification distinguishes verified, failed and unsigned.
- **Archive** — A portable snapshot containing one or more collection trees, pages and attachment references, with optional attachment files and evidence of origin for scheduled backups.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 60 days of GA, at least 20% of Business and Enterprise workspaces have an active schedule.
- **SC-002** At least 95% of scheduled runs that start complete successfully. Median duration for workspaces under 5 GB is under three minutes.
- **SC-003** In the two quarters following GA, zero restore-tagged support tickets report broken links caused by in-place restore.
- **SC-004** Within 90 days of GA, at least 30% of telemetry-reporting self-hosted instances have a schedule.
- **SC-005** In the Runbooks acceptance scenario, all 300 deleted pages open at their original URLs, every sampled existing reference resolves and all pages created after the snapshot remain reachable.

## Assumptions

- Release 1.16 excludes personal collections from whole-workspace scope, including owner opt-in. Destinations are S3-compatible only. SFTP versus Drive prioritization is deferred. Retention is count-based only. Viewers and guests see the indicator on collections they can read.
- Each copy is full. Bucket encryption is customer-controlled. Paragraph and individual revision recovery use existing editing features. The planned feature freeze is 26 March 2027.
- The PRD’s collection access and customer-owned storage goals govern shared schedules. A manager may maintain timing and add a managed collection to an existing authorized destination. Redirecting any included collection, including by editing the underlying destination, requires authority over all affected collections. Archive browsing and recovery expose only authorized source content and metadata.
- To reconcile automation with credential confidentiality, readback covers non-secret settings and credential version. Provider diagnostic text retains troubleshooting detail subject to redaction and size limits. Saved credentials are protected at rest. Deployment identity and private-network access must be explicitly bound to customer-authorized storage. Cloud private endpoints depend on existing customer-authorized connectivity.
- Disabling the workspace feature suspends runs and management while preserving configuration. Pausing skips scheduled occurrences until resumed. A missed local time runs at the next valid time and a repeated local time fires once.
- Manifest coverage excludes the manifest and its detached signature. Unsigned uploads establish no trusted origin. Backup and restore depend on existing JSON export/import compatibility and workspace signing material. Operators handling 40 GB archives must raise the default size cap.
