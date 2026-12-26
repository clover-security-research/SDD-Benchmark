# Feature Specification: Scheduled Backups

**Feature Branch** — Detached checkout  
**Created** — 2026-12-25  
**Status** — Draft  
**Input** — Scheduled Backups PRD v0.5, targeting Outline 1.16.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep a nightly off-site copy (Priority: P1)

A workspace admin connects the company bucket and schedules a full copy of four departments every night. The next morning, the admin can find the archive in the company account and show an auditor when the copy completed.

**Why this priority** — A recurring copy outside Outline is the primary customer outcome.

**Independent test** — Configure a reachable bucket, schedule four collections at 02:00 and inspect the first archive and its history entry.

**Acceptance scenarios**

1. **Given** a customer-operated instance with its own storage role, **when** an admin checks an S3 destination with both key fields empty, **then** the four storage checks succeed using that role and the saved destination appears in the workspace picker.
2. **Given** four selected collections and a fifth unselected collection, **when** the first run completes, **then** the archive includes all four current trees and their attachments and excludes the fifth. History shows the object path, start time, duration and size.
3. **Given** a schedule that keeps two archives and has completed twice, **when** the next run succeeds, **then** only its oldest archive is removed. A failed run preserves both earlier copies.

### User Story 2 - Recover deleted pages at their original URLs (Priority: P1)

A Runbooks manager selects Monday’s archive after a bulk deletion. Colleagues can reopen incident links and undo individual content changes after recovery.

**Why this priority** — A usable recovery must preserve the references people rely on during incidents.

**Independent test** — Restore a fixture containing deleted, edited and missing pages into Runbooks and open their original URLs alongside a page added on Tuesday.

**Acceptance scenarios**

1. **Given** 300 deleted pages, an edited page and a subsequently created page, **when** the manager restores Monday’s collection in place, **then** the 300 original URLs work, the edited page has a reversible revision and Tuesday’s page retains its content and place in the tree.
2. **Given** a signed archive with a changed file, **when** either restore mode starts, **then** the user sees “This archive was changed after it was created” and no collection, page, revision or attachment changes.
3. **Given** an ordinary JSON export and permission to create collections, **when** a member uploads it and chooses a fresh collection, **then** the dialog labels its origin, progress counts advance, and the completion link opens a copy with distinct page identities.

### User Story 3 - Share responsibility for related collections (Priority: P2)

Priya schedules Litigation and Litigation Templates together. Tom manages Litigation Templates and Litigation Precedents and can cover routine schedule maintenance during Priya’s absence.

**Why this priority** — Collection owners can maintain their own backups without requiring an admin for each timing change.

**Independent test** — With the manager setting enabled, have Tom move Priya’s schedule to Sunday and add Litigation Precedents. Check what Tom and a guest can see.

**Acceptance scenarios**

1. **Given** Priya’s two-collection schedule, **when** Tom changes the weekday and adds a collection he manages, **then** the original two remain selected and all three appear in the next backup, even after Priya leaves.
2. **Given** Tom lacks access to Litigation, **when** he tries to redirect its copy to a different bucket or recover its pages, **then** Outline prevents disclosure and preserves the existing destination and content.
3. **Given** a guest with access to Litigation Templates, **when** the next successful backup finishes, **then** its Overview shows the updated backup time. Backup settings and archive contents are unavailable to the guest.

### Edge Cases

- A due run and a manual request arriving together produce one archive. A paused occurrence records a skip without aging out an archive.
- Removing the last selected collection requires an explicit admin choice to switch to whole-workspace scope. Deleting a source collection never expands a schedule to the workspace.
- A missing signing file in a recognizably signed archive, an unlisted payload, duplicate paths or a missing payload fails verification before content changes. A structurally valid legacy export can still be imported.
- A colliding page or attachment identity in another workspace, or an existing page in a collection the restorer cannot manage, stops in-place recovery before changes. An archive cannot grant access to the existing object.
- A connection check that fails midway reports the failed step and attempts to remove its probe. It must preserve an existing customer object at the probe path.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** A destination records a name, provider, editable endpoint, region, bucket, optional prefix, path-style choice and credential option. Offer Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability, MinIO and Other S3-compatible. Presets supply only endpoint and path-style defaults.
- **FR-002** Support account-specific endpoints, regional endpoints and customer-authorized private storage, including HTTP MinIO with a custom port, wherever the deployment can reach it.
- **FR-003** Check saved or unsaved settings by writing `outline-check.txt` under the prefix, listing the prefix, reading back the probe and deleting it. Show each result, including steps not reached, with a 20-second limit per step. Show provider status and diagnostic body as inert text, subject to the confidentiality and size assumptions below.
- **FR-004** Accept an explicit access key ID and secret together or use a customer-controlled default AWS credential chain when both are empty on creation. Reject an incomplete new pair. Backups must never use Outline’s cloud account or archive storage.
- **FR-005** Destinations belong to the workspace. Authorized backup managers can list, inspect and select its destinations and specify their own schedule prefix. Admins and eligible creators can update or delete their destinations. Reject deletion while any schedule references the destination, including a paused one.
- **FR-006** Protect stored secrets. An empty secret field on edit preserves its value. Show at most the last four key characters in the UI. Configuration automation can read back nonsecret settings and detect credential changes without receiving reusable secrets.
- **FR-007** Each schedule specifies a name, collection scope, destination, optional extra prefix, frequency, retention of 1–365 successful archives inclusive and an attachment switch initially on. Support hourly, daily at a time and weekly on a weekday at a time, interpreted in the workspace time zone.
- **FR-008** Admins may select any eligible collections or explicitly choose the whole workspace, represented by an empty selection. Whole-workspace runs include all current private and public non-personal collections. Managers may create schedules only for collections they manage.
- **FR-009** Each run captures the full current selected trees, including new descendants. Schedules survive creator departure, suspension and permission changes. A disabled workspace does not start backups.
- **FR-010** Admins and eligible managers of any selected collection can inspect, rename, retime, change retention, pause, resume, run or delete a shared schedule. Show visible collections in the picker and permit additions only for collections the editor manages. Changes that redirect or broaden disclosure require authority over every affected source, including destination endpoint or credential edits used by existing schedules.
- **FR-011** Check for due schedules at least every five minutes. Run now starts an enabled schedule immediately. Allow one active run per schedule across both triggers and show a toast when a duplicate manual request is ignored.
- **FR-012** Write archives at `<destination prefix>/<schedule prefix or schedule slug>/<UTC timestamp>.zip`, omitting empty prefix segments. After success remove excess completed archives oldest first, only in that schedule’s folder. Reject conflicting schedule folders and preserve unrelated objects.
- **FR-013** Keep 90 days of run history with start time, duration, path, size where available and outcome (Complete, Failed with provider or limit reason, or Skipped because paused). On the third consecutive failure notify current workspace admins and the creator, if still eligible, by email and in-app.
- **FR-014** Produce a ZIP compatible with existing version 2 JSON exports, including metadata.json, each collection’s tree and page data, original page IDs and URL IDs, and attachment IDs. Include attachment files when enabled. Enforce the operator’s single-archive size limit, default 20 GB, and report clearly when exceeded.
- **FR-015** Include manifest.json identifying the workspace, schedule, run time and path and SHA-256 digest of each payload file. Store the HMAC-SHA256 signature in manifest.sig using the workspace signing key derived from its identity and the server secret. These are archive interoperability requirements.
- **FR-016** From the collection menu, offer restore from a connected destination or uploaded JSON export ZIP. Browse authorized archives under the destination prefix newest first, showing schedule name when known, time and size. For multi-collection archives allow selection of the source collection and pages to recover.
- **FR-017** Admins and members allowed to create collections may restore as new, applying existing JSON import behavior with fresh collection and page identities. In-place recovery requires an admin or target collection manager. Offer eligible existing targets and default to the archived collection if available and authorized.
- **FR-018** Match in-place pages by original ID, including renamed, moved, trashed and previously purged pages. Restore title, content and tree position as an undoable revision for existing pages. Revive deleted records or recreate missing ones with original IDs and URL IDs. Preserve links, mentions, stars, bookmarks and pins that reference those identities. Preserve unselected and later-created pages and reflect changes in search and collaboration.
- **FR-019** Reuse an existing authorized attachment by ID without another upload. Restore missing attachments from included files and reconnect content references. Report unavailable files when attachments were omitted.
- **FR-020** Verify the workspace signature and every payload before either restore mode writes content. Reject altered or incomplete signed archives with the message in Story 2. Label valid unsigned exports “Created outside Scheduled Backups” and apply the same collection and object permissions during recovery.
- **FR-021** Run restore in the background and show counts of pages and attachments restored, verification status, a final outcome summary and a link to the resulting collection on success.
- **FR-022** Admins control Enable scheduled backups and Collection managers can set up backups under Settings → Backups. Manager setup is enabled by default. Members, viewers and guests with collection access see only its last successful backup time on Overview unless separately authorized for more actions.
- **FR-023** On cloud, gate beta access per workspace and enable Business and Enterprise at GA. Hourly cloud schedules require Enterprise. Self-hosted backups use existing worker and scheduling capacity, default on, with operator controls BACKUPS_ENABLED=false and BACKUP_MAX_ARCHIVE_SIZE. Operator and plan restrictions take precedence over workspace settings.
- **FR-024** Authenticated automation supports the same destination checks and management, schedule listing, inspection, management, immediate runs, archive browsing and restore as the UI, under identical permissions. Audit destination and schedule creation, updates, deletion, run requests and restores with actor, IP where applicable and changed fields, excluding secrets. Record run outcomes, durations, archive sizes, restore durations and connection-check failures by provider.

### Key Entities

- **Destination** — A workspace-owned connection to a customer bucket and base prefix, with its creator, credential status and latest connection-check time and results.
- **Schedule** — The workspace’s recurring instruction for a collection scope and destination, including creator, timing, retention, attachment preference, pause state and last run.
- **Run** — One backup or restore attempt, recording workspace, schedule if applicable, initiator for manual actions, archive, timestamps, size, progress, outcome, error and verification result (verified, failed or unsigned).
- **Archive** — A full snapshot of the selected collection trees and their files at a particular time. The signed inventory ties its payload to the originating workspace and schedule.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 60 days of GA, at least 20% of Business and Enterprise workspaces have an active schedule.
- **SC-002** At least 95% of attempted scheduled backups complete successfully. Median completion time is under three minutes for workspaces below 5 GB. Paused occurrences are counted separately.
- **SC-003** In the two quarters following GA, zero restore-tagged support tickets report links broken by recovery.
- **SC-004** Within 90 days of GA, at least 30% of telemetry-reporting self-hosted instances have a schedule.
- **SC-005** In the 300-page recovery scenario, every original page URL resolves, all tested existing references resolve to their original pages, and every later-created page remains accessible.

## Assumptions

- Release 1.16 targets cloud beta on 1 February 2027, feature freeze on 26 March and GA on 20 April. Existing JSON export/import, workspace permissions, customer storage access and a stable workspace signing identity are dependencies.
- Whole-workspace scope always excludes personal collections, with no owner opt-in. Release scope is full S3-compatible archives and count-based retention. SFTP, Drive, Dropbox, tiered retention, incremental copies, Outline-side client encryption and paragraph or revision recovery are deferred. Bucket encryption remains customer-controlled.
- All collection readers, including viewers and guests, see the last successful backup time. Before the first success a scheduled collection shows that it has yet to be backed up.
- Where shared management conflicts with collection confidentiality, preserve routine cross-manager maintenance but require authority over all affected collections to change where their data goes. A destination picker grants use of the connection only. Archive browsing, downloads and source selection must respect source collection access. For unsigned uploads, possession supplies import content but conveys no rights over existing records.
- An edit retaining credentials may change an endpoint only within the same customer-approved storage identity. A new storage identity requires fresh customer authorization. Default AWS credentials must belong to the customer deployment or a workspace-dedicated customer identity. Hosted private storage requires an authorized reachable route. A private hostname alone cannot establish connectivity or permission.
- Resolve the PRD’s raw-key readback request through a credential change indicator for drift detection. Preserve provider diagnostic text except for secrets and a bounded display length, with truncation indicated.
- A skipped or duplicate run does not count as a failure. Alert once per failure streak, resetting after success. Pausing blocks immediate and timed backups until resumed. For daylight-saving gaps use the next valid local time and run a repeated local time once.
- Multi-collection in-place recovery selects one source and one target per operation. Page-level recovery includes the selected subtree, keeping unaffected siblings in relative order. Moving an existing page between collections requires management rights in both. Recovering a 40 GB archive requires an operator limit large enough to admit it.
