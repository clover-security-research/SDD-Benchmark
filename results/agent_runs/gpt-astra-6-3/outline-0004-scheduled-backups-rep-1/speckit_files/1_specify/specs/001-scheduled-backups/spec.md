# Feature Specification: Scheduled Backups

**Feature Branch**: Detached checkout, feature directory `001-scheduled-backups`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Scheduled Backups PRD v0.5, Outline 1.16. Give teams automatic off-site copies in customer storage and recovery that preserves working links.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect customer storage (Priority: P1)

An administrator or eligible collection manager checks a bucket in Settings → Backups → Destinations before trusting it with a backup.

**Why this priority**: Customers need proof that Outline can both write and retrieve their copies.

**Independent Test**: Check and save a test bucket, reopen its settings and inspect the bucket for leftover test files.

**Acceptance Scenarios**:

1. **Given** a self-hosted installation with an approved instance identity, **when** the admin checks an Amazon S3 bucket without supplying keys, **then** all four operations succeed and a second eligible manager can select the saved destination.
2. **Given** an approved internal MinIO address, **when** listing is denied, **then** the check identifies the failed operation and provider reason and attempts cleanup.
3. **Given** a destination used by a paused schedule, **when** its owner requests deletion, **then** Outline identifies the dependency and retains the destination.

### User Story 2 - Keep automatic off-site copies (Priority: P1)

An admin schedules a daily 02:00 copy of four departments and keeps the last 30 successful archives.

**Why this priority**: The copy must stay current without depending on an employee.

**Independent Test**: Use a connected bucket with 30 prior copies, add a nested page and observe the next scheduled run.

**Acceptance Scenarios**:

1. **Given** the creator has left, **when** the run completes, **then** the copy includes the new page and its files, excludes other departments and replaces only the oldest eligible copy.
2. **Given** an admin selects the whole workspace, **when** a private collection and a personal collection are added, **then** only the private one joins the next copy.
3. **Given** an active run, **when** another user selects Run now, **then** a notice explains that the existing run continues alone.

### User Story 3 - Recover pages without breaking links (Priority: P1)

A Runbooks manager selects Monday’s archive from the collection menu after Tuesday’s bulk deletion.

**Why this priority**: Incident tickets and saved references must still reach the recovered pages.

**Independent Test**: Restore a known archive after deleting 300 pages, editing one survivor and adding a new page.

**Acceptance Scenarios**:

1. **Given** the original collection exists, **when** the manager restores in place, **then** all 300 original URLs resolve, the survivor’s intervening edit remains recoverable and the new page stays visible in its original location.
2. **Given** a changed archive file or invalid signature, **when** restoration begins, **then** the change warning appears before any content or attachment changes.
3. **Given** a page moved into a collection outside the manager’s authority, **when** its original ID appears in the selection, **then** recovery stops without moving or exposing that page.

### User Story 4 - Share maintenance and monitor coverage (Priority: P2)

Practice heads maintain a common schedule and readers can tell how recently a collection was copied.

**Why this priority**: Teams need continuity during absences and evidence of failures.

**Independent Test**: Give a colleague management of one scheduled collection and a third collection, then simulate three failed runs.

**Acceptance Scenarios**:

1. **Given** delegation is enabled, **when** the colleague switches to Sunday and adds the third managed collection, **then** both changes persist without revealing the other practice’s pages.
2. **Given** three successive failures, **when** the third finishes, **then** admins and the active creator receive both alerts and a guest still sees the previous successful time only.
3. **Given** an admin disables delegation, **when** the colleague attempts another edit, **then** access is refused and existing schedules continue.

### User Story 5 - Recover a separate copy (Priority: P2)

A member with collection creation rights uploads a previous JSON export to inspect its contents separately.

**Why this priority**: Existing exports remain useful without disturbing live work.

**Independent Test**: Upload an unsigned export and compare the resulting collection and page identities with the originals.

**Acceptance Scenarios**:

1. **Given** a valid legacy export, **when** it is selected, **then** the dialog labels its origin before confirmation and the completed import links to a separate collection with fresh page IDs.
2. **Given** a multi-collection backup, **when** a manager selects one authorized collection, **then** only that selection appears in the recovered copy.

### Edge Cases

- A deleted final selection must never turn a limited schedule into a workspace backup. Fail with a scope warning until corrected.
- For a skipped local clock time, run at the first valid time afterward. For repeated times, run once per local slot.
- A failed upload leaves prior copies intact. A cleanup failure identifies the retained excess copies and retries cleanup after the next successful upload.
- Reject unreadable, oversized or structurally unsafe archives before applying content. If a later operation fails, report completed counts and remaining work without claiming success.
- An existing check file must survive a connection test. Report a conflict if the test cannot safely proceed.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and access

- **FR-001** — Gate cloud beta by workspace from February 1, 2027. At April 20 GA enable Business and Enterprise, with hourly scheduling exclusive to Enterprise on cloud. Self-hosted installations default on, support hourly runs without an additional service and honor an operator override disabling backups.
- **FR-002** — Only admins may change Enable scheduled backups and Collection managers can set up backups in Settings → Backups. Delegation defaults on. Disabling the feature blocks new operations and automatic runs while preserving settings and existing copies.
- **FR-003** — Enforce current workspace and collection permissions for every action including background restores. Viewers and guests cannot access settings. Every reader of a scheduled collection sees only its latest successful backup age on Overview, updated on completion, or “Never backed up” before first success.

#### Destinations

- **FR-004** — Accept a name, provider, editable endpoint, region, bucket, optional prefix, path-style choice and paired access key ID and secret. Offer endpoint and addressing defaults for Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability, MinIO and Other S3-compatible. Support account and region variations and explicitly approved private HTTP storage.
- **FR-005** — Reject incomplete new key pairs. With both blank use an operator-approved customer identity, including instance roles, environment credentials or workload identity. Fail clearly if unavailable. Never use Outline’s own cloud identity or backup repository. Blank secret edits retain the existing value for the same trusted destination. Require fresh authorization before credentials follow a changed endpoint.
- **FR-006** — Check saved or proposed settings by writing outline-check.txt under the prefix, listing the prefix, reading back identical content and deleting the test file. Show each result, including skipped steps, with a 20-second limit per step. Preserve the latest check time and result. Show available status and safe provider diagnostic text, masking sensitive data.
- **FR-007** — Admins and enabled managers can add, inspect, check and select workspace destinations with separate schedule folders. Only admins and still-eligible creators may edit or remove them. Reject deletion while referenced and require authority over every affected scope for changes that redirect existing copies. Protect stored secrets, display at most the last four key characters and permit automated drift detection through readable configuration and a credential change indicator.

#### Schedules and evidence

- **FR-008** — Require a name, explicit scope, destination, optional folder override, hourly, daily or weekly frequency, local time for daily and weekly, weekday for weekly, and an integer retention count from 1 through 365. Default Include attachments on. Show the workspace time zone and next occurrence.
- **FR-009** — Admins can select collections or confirm an empty selection as whole workspace. Include all current non-personal collections, including private ones, in that mode. Managers can create schedules only for collections they manage. Limit the picker to visible collections and require management for additions.
- **FR-010** — Admins and enabled managers of any scheduled collection may inspect the schedule and history, rename, change timing or retention, pause, resume, run immediately or delete it. Allow removal of managed collections. Require management of the full affected scope for destination, folder or attachment changes. Only admins control workspace-wide schedules. Never expose restricted collection details through shared controls.
- **FR-011** — Start due work within five minutes under normal service conditions. Each run copies the full current selection including descendants independently of creator departure, suspension or permission loss. Reject overlapping starts per schedule and notify manual callers. Pause skips automatic occurrences. Run now starts immediately without changing recurring timing.
- **FR-012** — Produce a version 2 JSON export ZIP with metadata.json, each collection’s hierarchy, pages, original IDs and URL identifiers, attachment records and enabled attachment files. Place it beneath the destination prefix and schedule override or stable schedule slug, named by UTC run time such as 2027-02-02T02-00-04Z.zip. Prevent folder collisions and overwrites. Fail clearly above the operator’s archive limit, default 20 GB.
- **FR-013** — Include manifest.json identifying workspace, schedule, run time and every payload path with its checksum, plus manifest.sig authenticating the manifest for that workspace. Keep ordinary JSON import compatibility.
- **FR-014** — Only after successful storage, remove excess successful archives oldest first, limited to that schedule’s own copies in its folder. Preserve unrelated files, other schedules and copies when deleting a schedule.
- **FR-015** — Keep 90 days of backup and restore history including initiator or automatic origin, start, duration, path, size where applicable, verification result and outcome. Distinguish Complete, Failed with safe cause and Skipped because paused. On the third consecutive backup failure email and notify the creator and admins in-app. Skips do not count and success resets the streak.
- **FR-016** — Audit destination and schedule creation, changes, deletion, runs and restores with actor, originating IP when available and changed fields excluding secrets. Measure outcomes, run and restore durations, archive sizes and connection failures by provider.

#### Recovery

- **FR-017** — Offer Restore from backup in the collection menu. Eligible destination users can browse authorized archives under the chosen prefix newest first with schedule name, time and size. Also accept uploaded ZIPs including ordinary JSON exports. Restrict reads to authorized sources and selections regardless of who supplies the archive location.
- **FR-018** — Before any content writes verify workspace signature and every payload checksum and reject missing, extra or duplicate entries or incomplete signing evidence. On integrity failure show “This archive was changed after it was created”. Label valid unsigned imports “Created outside Scheduled Backups” and never report them as verified.
- **FR-019** — Allow admins and members with collection creation rights to restore as new using ordinary JSON import behavior with fresh collection and page identities. For in-place recovery require an admin or enabled manager of the existing target, defaulting to the original collection when available. Allow selection of individual pages or a collection.
- **FR-020** — Match verified in-place pages by original ID even after renaming or moving. Check authority over source, current location and target before applying changes. Reject foreign or unauthorized identity conflicts. Restore title, content and hierarchy as an undoable revision for existing pages, revive deleted records and recreate missing pages with original IDs and URL identifiers. Preserve links, mentions, stars, bookmarks and pins that still reference those identities. Leave unselected and newer pages intact and reachable.
- **FR-021** — Reuse existing authorized attachments by ID during verified recovery. Import missing files from the archive and reconnect references. Report unavailable files omitted by schedule choice. Never associate unrelated files based solely on an uploaded ID.
- **FR-022** — Run recovery in the background with page and attachment counts, a final summary and a collection link on success. Reflect restored changes in collaboration, history and search.

### Key Entities

- **Destination** — Workspace-owned storage configuration, creator, protected access details and last check.
- **Schedule** — Workspace-owned scope, creator, destination folder, recurrence, retention, attachment preference and pause state.
- **Run** — One backup or recovery attempt with timing, actor, archive, progress, verification and outcome.
- **Archive** — One full snapshot with collection trees, page identities, optional files and evidence of origin for scheduled copies.
- **Recovery selection** — Authorized source pages or collection, mode and target governing which identities may change.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of GA, at least 20% of Business and Enterprise workspaces have an active schedule.
- **SC-002** — At least 95% of attempted scheduled backups complete successfully. Median completion time for workspaces under 5 GB is below three minutes.
- **SC-003** — Within 90 days of GA, at least 30% of telemetry-reporting self-hosted instances have a schedule.
- **SC-004** — Zero restore support tickets report broken links in the two quarters following GA.
- **SC-005** — In the 300-page recovery exercise, the manager can open every original link and undo the restored edit without support. No newer page disappears.
- **SC-006** — In acceptance exercises, every altered signed copy is rejected before content changes and no participant gains access to a restricted collection through backups.

## Assumptions

- Release scope excludes personal collections even by opt-in, tiered retention, incremental copies, non-S3 destinations including SFTP and Drive, Outline-managed client encryption and paragraph or revision recovery. Bucket encryption remains customer-controlled. Viewers and guests with collection access see backup age.
- Where the draft conflicts with collection isolation, shared maintenance grants no additional content rights. Destination selection assumes customer-approved storage recipients for the entire scope. Managers may add only managed collections. An admin must handle redirection across separately managed groups.
- Customer storage must be reachable and approved by the deployment operator. Private addresses and plain HTTP require explicit trusted network access. Cloud cannot assume customer network reachability or borrow service credentials. Drift detection and diagnostics exclude raw secrets even though the draft requests full readback and unchanged error bodies.
- Unsigned uploads lack trustworthy identity evidence, so they support recovery as new only. A known scheduled copy missing its signing evidence fails verification. For a missing original collection choose another authorized existing target or create a separate copy. A selected page with an unselected missing parent goes at the target root.
- Existing export/import compatibility, workspace signing continuity, customer bucket permissions and notification delivery are dependencies. Operators handling 40 GB copies must raise the default limit. Use UTC if no workspace zone exists. Alert once per failure streak and omit departed or suspended recipients.
