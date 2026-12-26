# Feature Specification: Scheduled Backups

**Feature Branch**: Detached checkout, feature reference `001-scheduled-backups`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Scheduled Backups PRD v0.5, 7 December 2026, targeting Outline 1.16

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep an off-site copy (Priority: P1)

An administrator connects company storage and schedules a nightly copy of four departments so auditors can verify coverage.

**Why this priority**: A current copy must survive loss of access to Outline.

**Independent Test**: Connect an empty customer bucket, schedule four collections at 02:00 and inspect the resulting archive outside Outline.

**Acceptance Scenarios**:

1. **Given** an approved customer identity and empty key fields, **when** the admin checks the connection, **then** four results appear and a successful check leaves no test file.
2. **Given** a new child page and an unrelated private collection, **when** the schedule runs after its creator leaves, **then** the archive includes the child and its attachments and excludes the unrelated collection.
3. **Given** 30 retained copies and an unrelated file, **when** copy 31 succeeds with keep 30, **then** only the oldest copy disappears and history identifies the new copy.

### User Story 2 - Recover deleted pages without breaking links (Priority: P1)

A Runbooks manager restores Monday’s collection after Tuesday’s bulk deletion.

**Why this priority**: Incident responders depend on existing links during recovery.

**Independent Test**: Use a known signed archive with 300 deleted pages, an edited page and an unchanged attachment. Add a new page before recovery.

**Acceptance Scenarios**:

1. **Given** that archive, **when** the manager restores in place, **then** all 300 original links resolve, the edit remains recoverable from history, the attachment is reused and the new page stays put.
2. **Given** a changed page file or signature, **when** either restore mode starts, **then** verification fails before any collection, page or attachment changes.
3. **Given** an uploaded ordinary JSON export, **when** a member with collection creation rights imports it as new, **then** the dialog identifies its origin and the copy has fresh identities without changing originals.

### User Story 3 - Share schedule maintenance (Priority: P2)

A practice head covers for a colleague without gaining access to confidential case files.

**Why this priority**: Delegation lets teams maintain schedules without routine IT intervention.

**Independent Test**: Give Tom management of Templates and Precedents only. Seed a schedule covering Litigation and Templates.

**Acceptance Scenarios**:

1. **Given** delegation is on, **when** Tom moves the run to Sunday and adds Precedents, **then** all three collections remain scheduled and Litigation content stays private.
2. **Given** the same permissions, **when** Tom tries to redirect Litigation to his bucket or restore its pages, **then** both actions fail without changes.
3. **Given** delegation is disabled, **when** Tom revisits settings, **then** only admins can maintain schedules and existing runs continue.

### User Story 4 - Detect missing coverage (Priority: P2)

Admins need evidence of failures while readers need a simple indication of freshness.

**Why this priority**: A failed copy must never give readers false confidence.

**Independent Test**: Follow one success with three provider failures and inspect history, notifications and a guest’s Overview.

**Acceptance Scenarios**:

1. **Given** three consecutive failures, **when** the third ends, **then** eligible recipients receive both alerts and history shows each failure.
2. **Given** a guest can read the scheduled collection, **when** they open Overview, **then** they see the last success time without destination details or backup controls.

### Edge Cases

- A deleted last selection leaves the schedule invalid. It must never expand to workspace scope.
- A clock change skips a chosen local time or repeats it. Run at the next valid instant for a gap and once at the first occurrence for a repeat.
- A manual request races a scheduled start. Only one archive may result. A pause during a run prevents future automatic starts.
- A check encounters an existing test file. Report a conflict without replacing or deleting customer data.
- An archive contains duplicate paths, unsafe paths, excessive entries or excessive expanded data. Reject it before content changes.
- A page moved into a restricted collection or an attachment belongs to another workspace. Reject conflicting identity claims without revealing the other resource.
- A cleanup failure after upload must identify the saved copy and outstanding cleanup separately. Retry cleanup on the next successful upload.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and authority

- **FR-01** Support workspace-by-workspace cloud beta from February 1, 2027 and Business and Enterprise availability at GA on April 20, 2027. Cloud hourly scheduling requires Enterprise. Self-hosted installations default on with an operator override and require no additional scheduling service.
- **FR-02** Only admins may change Enable scheduled backups and Collection managers can set up backups under Settings → Backups. Delegation defaults on. Platform disablement overrides workspace settings. Disabling backups blocks new runs, restores and configuration changes except authorized re-enablement, preserving configuration and archives.
- **FR-03** Require authenticated workspace membership and enforce current permissions for every action, including direct requests and queued restores. Viewers and guests have no settings access. Readers of scheduled collections see only the latest successful backup time across schedules on Overview, refreshed after success, or “Never backed up” before first success.

#### Customer storage

- **FR-04** Admins and enabled managers can add, list, inspect, check and use workspace destinations. Only admins and still-eligible creators may edit or delete them. Block deletion while referenced, including by paused schedules. Restrict changes affecting existing archive routing to admins or editors managing every affected collection.
- **FR-05** Capture name, provider, editable endpoint, region, bucket, optional prefix, path style and optional access key ID and secret. Prefill endpoint and path style for Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability mode and MinIO. Allow custom S3-compatible services, account-specific addresses and regional overrides.
- **FR-06** Support reachable customer-approved private endpoints including HTTP MinIO on either deployment. Require operator approval for private networks and cleartext transport. Block access outside approved boundaries, including redirected requests to internal services. Never use Outline’s own storage or cloud identity for backup copies.
- **FR-07** Accept a complete credential pair or use a customer-authorized default identity when both are absent, including customer environment credentials, instance roles and workload identities. Fail clearly if unavailable. Protect saved secrets at rest. Blank secret edits retain the saved value. Require fresh authorization before using saved credentials at a changed endpoint.
- **FR-08** Show at most the last four key characters. Authorized automation can read nonsecret configuration, credential mode and a change indicator for credential replacements to detect drift. Never return reusable secrets or include them in logs, errors or notifications.
- **FR-09** Check saved or proposed settings by writing outline-check.txt under the prefix, listing the prefix, reading back matching contents and deleting the test object. Allow 20 seconds per step. Display success, failure or skipped for each, attempt cleanup after failure and retain the latest check time and results. Show available status and provider explanation as inert text with sensitive information removed.

#### Schedule lifecycle

- **FR-10** Require a name, destination, scope, frequency and integer retention from 1 through 365. Allow a schedule prefix. Include attachments by default. Offer hourly, daily at a selected time or weekly on a selected weekday and time in workspace local time.
- **FR-11** Only admins may explicitly confirm an empty selection as whole workspace, including private collections and excluding personal ones. Admins may select individual nonpersonal collections. Managers may add only collections they manage. Show readable choices and disable ineligible ones. Reject implicit empty scope and missing selected collections.
- **FR-12** Admins and enabled managers of at least one selected collection can inspect the schedule and history, rename, retime, change retention, pause, resume, run or delete it. Hide restricted collection details. Require management of removed collections and of every affected collection for destination, folder or attachment changes. Keep the folder stable across renames.
- **FR-13** Evaluate due schedules at least every five minutes. Each run takes a full current copy of exactly its authorized scope, including nested pages, independent of creator departure, suspension or permission loss. Never include out-of-scope content through links or attachment references.
- **FR-14** Run now requests immediate execution even when paused without changing the next scheduled time. Permit only one pending or active run per schedule. Ignore duplicate requests with a toast. Record skipped paused occurrences.
- **FR-15** Store each ZIP under the destination prefix, then schedule prefix or schedule slug, then a UTC timestamp such as 2027-02-02T02-00-04Z.zip. Reject ambiguous or overlapping schedule folders and prevent overwrites. Fail clearly beyond the configurable 20 GB default archive limit. Never present partial copies as complete.
- **FR-16** After successful upload only, remove excess completed archives oldest first within that schedule’s current folder. Preserve unrelated objects and other schedules’ copies. Deleting a schedule leaves stored copies intact.
- **FR-17** Retain backup and restore history for 90 days with initiator or automatic origin, start, duration, path, size where available, verification result and outcome including Complete, Failed with safe reason or Skipped because paused. On the third consecutive failure notify active creator and workspace admins once each by email and in-app. Success resets the streak and skips do not change it.

#### Archive and recovery

- **FR-18** Preserve compatibility with Settings → Export → JSON version 2 ZIPs. Include metadata.json, one file per collection with hierarchy, pages, original page IDs and URL identifiers, attachment records and IDs, and attachment files when enabled.
- **FR-19** Include manifest.json identifying workspace, schedule, run time and the path and SHA-256 digest of every payload file. Include manifest.sig as the workspace-specific HMAC-SHA256 signature of the manifest. Exclude only these two verification files from the inventory.
- **FR-20** From Restore from backup, allow eligible destination users to browse authorized archives under the chosen prefix newest first with schedule name, size and time. Allow authorized uploads of downloaded ZIPs and ordinary JSON exports. Select source collections explicitly in multi-collection archives. Never expose other collections through browsing, preview or recovery.
- **FR-21** Before either mode writes content, verify workspace signature, exact inventory and all digests. Reject missing, extra or altered payloads, incomplete signing pairs and failed verification with “This archive was changed after it was created”. Never downgrade a known scheduled archive to unsigned. Mark ordinary unsigned exports and legacy ZIPs “Created outside Scheduled Backups” and record verification as unavailable.
- **FR-22** Admins and members allowed to create collections can restore as new with fresh collection and page IDs and normal JSON import behavior. Require independent source access for stored copies. Unsigned uploads grant no authority over existing objects.
- **FR-23** For in-place recovery require an admin or manager of the chosen existing target, defaulting to the original collection if available. Require authority over the original and any current collection of moved pages before moving or updating them. Validate all identities and permissions before mutation. Allow unsigned in-place recovery only where independent workspace records establish ownership and scope of every claimed original identity.
- **FR-24** Match by original page ID even after rename or move. Restore title, content and hierarchy as an undoable revision for existing pages. Revive trashed and retained deleted pages and recreate absent pages with original IDs and URL identifiers for verified archives. Preserve links, mentions, stars, bookmarks and pins. Merge positions without removing or editing pages absent from the archive. Refresh search and collaborators.
- **FR-25** In place, reuse matching authorized original attachments without re-upload. Import missing files from the archive and update references. Report unavailable omitted files without substituting unrelated attachments. Run restores in the background with page and attachment counts, final summary, failures and links to recovered collections.
- **FR-26** Audit destination and schedule creation, updates, deletion, pause/resume, runs and restores with actor, request IP when applicable and changed fields excluding secrets. Measure outcomes, run and restore durations, archive sizes and connection failures by provider.

### Key Entities

- **Destination** belongs to one workspace and records storage location, credential mode, creator and latest check.
- **Schedule** binds a workspace scope to a destination folder, timing, attachment choice, retention and pause state.
- **Run** records a backup or restore attempt, origin, progress, evidence and result independently of archive retention.
- **Archive** captures collections, page trees and attachment references at run time with verification evidence for scheduled copies.
- **Restore selection** pairs authorized source content with a recovery mode and, for in-place recovery, an existing target per collection.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** By day 60 after GA, at least 20% of Business and Enterprise workspaces have an active schedule.
- **SC-02** By day 90 after GA, at least 30% of telemetry-reporting self-hosted instances have a schedule.
- **SC-03** During the first 60 days after GA, at least 95% of attempted scheduled backups succeed and median duration for workspaces under 5 GB is under three minutes.
- **SC-04** Zero restore-tagged support tickets report broken restored links in the two quarters following GA.
- **SC-05** In the 300-page recovery exercise, all original URLs and sampled mentions, stars, bookmarks and pins work. The manager can undo the restored edit without assistance.
- **SC-06** Every altered signed archive in acceptance testing is rejected with zero content changes. No tested role gains access to an unauthorized collection.

## Assumptions

- Personal collections remain excluded without opt-in. Only full S3-compatible copies and count-based retention ship. SFTP, Drive, Dropbox, tiered retention, incremental copies, Outline-side client encryption and paragraph or individual revision recovery are deferred. Bucket encryption is customer controlled. Readers include viewers and guests.
- Collection confidentiality and customer ownership take precedence over unrestricted shared edits, raw key readback, verbatim provider errors and automatic use of server credentials. Shared maintenance remains available within FR-12. A customer must provide reachable storage, suitable permissions and an approved identity. Private cloud connectivity cannot be assumed.
- Delegation governs management and destination discovery. Independent upload-based restore rights follow FR-22 and FR-23. An unknown upload stripped of both signing files cannot be distinguished from a legacy export. Treat it as unverified and require restore as new when provenance cannot be established. Verified recovery depends on continued availability of the workspace signing identity.
- Hourly runs occur on the hour. Use UTC when no workspace zone is configured. Active means enabled and unpaused. Exclude paused skips and manual runs from scheduled success rates. Larger deployments must raise the archive limit to accommodate 40 GB copies.
