# Feature Specification: Scheduled Backups

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Scheduled Backups PRD v0.5, 7 December 2026, targeting Outline 1.16

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect customer storage (Priority: P1)

An administrator opens Settings → Backups → Destinations and checks that the company bucket can hold and return backups.

**Why this priority**: An independent copy requires a working customer-controlled destination.

**Independent Test**: Check and save a test bucket, inspect its contents and read back its configuration without creating a schedule.

**Acceptance Scenarios**:

1. **Given** a customer-operated installation with an approved instance identity, **When** Lukas checks Amazon S3 with both keys blank, **Then** four successful results appear, the test object is gone and managers can select the saved destination.
2. **Given** a permitted internal MinIO address, **When** listing is denied, **Then** the check identifies the failed step, reports the provider status and reason and attempts cleanup.
3. **Given** a saved secret, **When** the owner edits the display name with the secret blank, **Then** the connection still works and configuration readers can detect the change without receiving credentials.

### User Story 2 - Keep a current off-site copy (Priority: P1)

Lukas schedules four departments daily at 02:00 with attachments and keeps 30 copies.

**Why this priority**: Unattended copies remove the recurring manual export and provide evidence for auditors.

**Independent Test**: Use a connected bucket with 30 prior copies and compare the next archive, history and retained objects against the selected collections.

**Acceptance Scenarios**:

1. **Given** the creator has left, **When** the next run succeeds, **Then** newly added subpages are included, unrelated content is absent and only the oldest owned copy is removed.
2. **Given** an administrator selects the whole workspace, **When** a private collection and a personal collection are added, **Then** only the private one joins the next backup.
3. **Given** a run in progress, **When** another user selects Run now, **Then** a notice appears and no second run starts.
4. **Given** two consecutive failures, **When** a third run exceeds the size limit, **Then** previous archives remain intact, history explains the limit and eligible recipients receive both alerts.

### User Story 3 - Recover pages without breaking links (Priority: P1)

Jonas opens Runbooks → Restore from backup and selects Monday’s copy after Tuesday’s bulk deletion.

**Why this priority**: Incident tickets and collaborators depend on stable page addresses.

**Independent Test**: Restore a known archive into a collection containing changed, trashed, missing and newly created pages. Follow saved links and undo an update.

**Acceptance Scenarios**:

1. **Given** 300 deleted pages, **When** Jonas restores in place, **Then** all 300 original URLs resolve, surviving references still work, Monday’s edits are reversible and Tuesday’s new pages remain reachable.
2. **Given** one unchanged attachment and one missing attachment with archived bytes, **When** recovery completes, **Then** the first is reused, the second is recovered and both links work.
3. **Given** a changed file or invalid signature, **When** either restore mode starts, **Then** verification fails before any content changes.
4. **Given** a page now belongs to a collection Jonas cannot manage, **When** he attempts in-place recovery, **Then** the operation stops without moving or disclosing that page.

### User Story 4 - Share schedule maintenance (Priority: P2)

Priya schedules Litigation and Templates weekly. Tom manages Templates and Precedents and covers for Priya.

**Why this priority**: Teams can maintain coverage during absences without involving IT.

**Independent Test**: Exercise the same schedule with overlapping managers, an administrator and a guest.

**Acceptance Scenarios**:

1. **Given** manager setup is enabled, **When** Tom moves the run to Sunday and adds Precedents, **Then** both changes persist and Litigation stays covered. Tom cannot redirect Litigation to his own bucket or restore its pages.
2. **Given** an administrator disables manager setup, **When** Tom revisits settings, **Then** he cannot control backups and existing schedules continue.
3. **Given** a guest can read Templates, **When** a backup succeeds, **Then** its Overview updates the last successful time without exposing other collections or storage details.

### User Story 5 - Recover a separate copy (Priority: P2)

A member with collection creation rights uploads an older JSON export and recovers a separate collection.

**Why this priority**: Existing exports remain useful for recovery and inspection.

**Independent Test**: Upload a manual export without configuring a destination and compare original and imported page identities.

**Acceptance Scenarios**:

1. **Given** a valid unsigned export, **When** the member selects it, **Then** the dialog identifies its origin, offers a new collection and prevents overwriting existing identities.
2. **Given** a multi-collection backup, **When** an authorized user selects one collection for a new copy, **Then** progress counts only that selection and the summary links to a new collection with fresh page IDs.

### Edge Cases

- If the last selected collection disappears, fail the run and identify the stale selection to an administrator. Never expand a selection to the whole workspace automatically.
- If two schedules resolve to the same folder, reject the conflicting configuration. Preserve unrelated objects, earlier destinations and other schedules’ copies during cleanup.
- If permission changes while a restore waits, recheck before writing. Reject conflicting page addresses, inaccessible attachments and foreign workspace identities without revealing ownership.
- Reject malformed, duplicate, unsafe or oversized archive entries before importing. Bound total expanded data and entry counts as well as individual files. Report missing optional attachment bytes separately.
- A failed upload cannot count as a recovery point. A failed retention deletion must identify the incomplete cleanup and preserve the new usable archive.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and access

- **FR-01**: Cloud beta access must be enabled per workspace from February 1, 2027. At general availability on April 20, Business and Enterprise qualify. Only Enterprise may schedule hourly on cloud. Self-hosted installations must work by default with existing background services and allow operator disablement.
- **FR-02**: Only admins may enable or disable workspace backups and manager setup. Manager setup defaults on. Disabling backups must stop new runs and restores while preserving existing settings and archives. Enforce eligibility for every action, including automated requests.
- **FR-03**: Admins and enabled collection managers may list, inspect, check, add and use workspace destinations. Only admins and still-eligible creators may edit or delete them. Block deletion while referenced, including by paused schedules.
- **FR-04**: Members, viewers and guests with collection access must see the latest successful backup age on Overview for scheduled collections, or “Never backed up” before first success. Update it on success without reloading. Viewers and guests must never see backup controls.

#### Destinations

- **FR-05**: Capture name, provider, editable endpoint, region, bucket, optional prefix, path-style choice and optional access key pair. Prefill endpoint and path style for Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability mode and MinIO. Allow other S3-compatible services, custom regions and account-specific endpoints.
- **FR-06**: Support reachable customer-approved private storage and explicitly permitted plain HTTP for internal deployments. Restrict checks and transfers to authorized storage locations, including after address changes or redirects. Never use Outline’s own storage identity, accounts or backup buckets.
- **FR-07**: Accept a complete customer key pair or an approved customer-controlled environment, instance or workload identity when both fields are blank on creation. Reject partial pairs or unavailable identities. Protect stored secrets, preserve a blank secret on edits and require renewed authorization before using saved credentials at a changed endpoint.
- **FR-08**: Configuration readback must expose nonsecret settings and a credential change indicator for drift detection. Show at most the last four characters of keys. Never return reusable secrets or include them in errors, history, notifications or logs.
- **FR-09**: Check saved or proposed settings by writing outline-check.txt under the prefix, listing the prefix, reading and comparing the file and deleting it. Allow 20 seconds per step. Show success, failure or skipped for each, status and bounded plain-text provider diagnostics with sensitive values removed. Preserve existing files, attempt cleanup after failure and retain the latest check time and result.

#### Schedules and evidence

- **FR-10**: Require a name, destination, scope, frequency and integer retention from 1 through 365. Accept an optional schedule prefix and default Include attachments to on. Support hourly, daily at a chosen time and weekly on a chosen day and time in workspace local time.
- **FR-11**: Admins may select any eligible collections or explicitly confirm an empty selection for all nonpersonal collections, including private ones. Managers may select only collections they manage. Never include content from another workspace or follow references into unselected collections.
- **FR-12**: Admins control all schedules. Enabled managers of at least one selected collection may inspect schedule settings and history, rename, reschedule, adjust retention, pause, resume, run or delete it. Show only visible collections and allow additions or removals only for managed collections. Require control of every affected collection to change destination, path or attachment inclusion. Apply the same rule to changes to an underlying destination. Reserve whole-workspace schedules for admins.
- **FR-13**: Evaluate due schedules every five minutes. Each run must capture the full current scope, hierarchy, pages and selected attachment content independently of creator departure, suspension or permission loss. Record paused occurrences as skipped. Run now must start immediately on active schedules. Admit at most one outstanding run per schedule and notify duplicate callers.
- **FR-14**: Write a JSON export version 2 ZIP containing metadata.json, per-collection JSON with hierarchy, page IDs, URL identifiers and attachment records, plus included files. Store under the destination prefix followed by the schedule prefix or stable schedule slug and a UTC timestamp such as 2027-02-02T02-00-04Z.zip. Prevent overwrites and paths outside the designated folder.
- **FR-15**: Include manifest.json identifying workspace, schedule, run time and each payload path with its SHA-256 digest. Include manifest.sig containing a workspace-specific HMAC-SHA256 signature. Exclude the manifest and signature themselves from the payload inventory.
- **FR-16**: Enforce an operator-configurable archive size limit of 20 GB by default and explain limit failures. After successful upload only, remove excess completed copies belonging to that schedule in its current folder, oldest first. Never delete archives merely because a schedule is removed.
- **FR-17**: Retain backup and restore history for 90 days. Show schedule runs with start, duration, path, size, Complete, Failed with safe provider reason, or Skipped because paused. Record initiator or automatic origin and restore verification outcome. After three consecutive failures notify current workspace admins and the still-active creator by email and in-app message.
- **FR-18**: Audit destination and schedule creation, edits, deletion, manual runs and restores with actor, originating IP when available and changed fields excluding secrets. Measure run outcomes, durations, archive sizes, restore durations and connection failures by provider.

#### Recovery

- **FR-19**: Offer Restore from backup from the collection menu. Browse authorized archives under the chosen destination prefix newest first with schedule name, time and size, or upload an accessible ZIP including a manual JSON export. Limit browsing and selection to authorized content even in shared buckets.
- **FR-20**: Allow admins and members with collection creation rights to restore as new using existing JSON import behavior and fresh identities. Allow admins and enabled target managers to restore trusted content in place into an existing collection, defaulting to the original when available. Require authority over the source selection and any collections from which pages would move. Check current permissions again at execution.
- **FR-21**: Before either mode writes content, verify the workspace signature and exact payload inventory including every digest. Reject missing, extra or changed payloads and incomplete signing information with “This archive was changed after it was created”. Mark valid legacy exports lacking both signing files “Created outside Scheduled Backups” and permit only new-copy import.
- **FR-22**: In place, match by original page ID even after moves or renames. Restore archived titles, content, hierarchy and order as undoable revisions. Revive deleted records where present and recreate missing pages with original IDs and URL identifiers. Preserve unrelated pages, existing links, mentions, stars, bookmarks and pins. Refresh search results and collaborators’ views.
- **FR-23**: In place, reuse existing authorized attachments by ID without uploading duplicates. Import missing files from the archive and update references. Never grant access to unrelated files by matching IDs.
- **FR-24**: Run restores in the background. Show page and attachment counts, verification status, failures or omissions and a completion summary linking to the recovered collection. Distinguish partial recovery from success.

### Key Entities *(include if feature involves data)*

- **Workspace backup settings** determine availability, delegation and local scheduling time.
- **Destination** belongs to one workspace and holds its customer storage location, credential choice, creator and check result.
- **Schedule** belongs to the workspace and links a collection selection or workspace scope to one destination, cadence, retention, attachment preference and pause state.
- **Run** records a backup or restore attempt, its timing, actor, outcome, archive details and verification status. Restores need no active schedule.
- **Archive** represents one recovery point with collection trees, pages, attachment references, optional files and, for scheduled copies, signed provenance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: Within 60 days of general availability, at least 20% of Business and Enterprise workspaces have an active schedule.
- **SC-02**: At least 95% of scheduled attempts succeed, excluding paused occurrences. Median completion time for workspaces below 5 GB is under three minutes.
- **SC-03**: In the two quarters after general availability, zero restore support tickets report broken links.
- **SC-04**: Within 90 days of general availability, at least 30% of telemetry-reporting self-hosted instances have a schedule.
- **SC-05**: In the 300-page recovery exercise, every original page link resolves, every newer page remains accessible and the manager can undo a restored edit without support.
- **SC-06**: Across acceptance tests, no altered signed archive changes workspace content and no unauthorized collection or attachment is disclosed.

## Assumptions

- Release scope excludes personal collections even by opt-in, tiered retention, incremental copies, Outline-managed client-side encryption, paragraph or revision recovery and all non-S3 destinations. SFTP versus Google Drive priority remains outside this release. Viewers and guests see backup age only for collections they can read.
- Customer storage must be reachable from the installation. Private addresses and unencrypted transport require operator approval. Blank credentials cannot fall back to a shared cloud identity. Cloud customers without an authorized dedicated identity must supply keys. A credential change indicator and redacted diagnostics replace the PRD’s raw key readback and unrestricted response bodies to protect shared credentials.
- Collection confidentiality takes precedence over unrestricted shared edits. The initial schedule folder stays fixed on rename. Adding a managed collection to an existing schedule authorizes its existing destination. A manager cannot redirect other collections through destination edits or connection checks.
- The manager toggle governs delegated backup administration and in-place recovery. Members who can create collections retain manual upload as new. Signed multi-collection archives support selection by collection, with one target per restore. Admins handle deleted source collections. Unsigned files cannot prove original identity, so they support separate copies only. Removing both signing files cannot authorize an in-place restore.
- Use UTC when no workspace time zone is set. Daily and weekly runs use the next valid time across a clock gap and run once across a repeated time. Paused schedules require resumption before manual runs. Skips do not affect failure streaks. Alert once per streak and reset on success.
- Operators supporting 40 GB archives must raise the default cap and allow adequate recovery capacity. Recovery depends on compatible JSON exports, availability of the original workspace signing authority for verification and customer storage permissions. Bucket encryption remains customer-controlled.
