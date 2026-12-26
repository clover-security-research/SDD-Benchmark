# Feature Specification: Workspace Export, Backup & Migration Service ("Vault")

**Feature Branch**: `001-workspace-vault`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ('Vault') — v2 (doc rev 11, Jira epic DATA-3380). A unified workspace data service: full-fidelity, access-controlled export with secure download; scheduled backups with retention and optional push to a customer-owned destination; and import of an archive into a target workspace (clone into a new workspace, or migrate into an existing one, on the same or a different instance). Archives are encrypted, imports are authorized on the target, transforms are declarative, outbound connections are guarded, and soft-deleted data is excluded."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download the archive securely (Priority: P1)

A workspace admin starts an export of their workspace from workspace settings. The export runs in the background; the admin watches its progress and, when it completes, downloads a single encrypted archive containing all live workspace data and its attachments.

**Why this priority**: Export is the foundation every other capability builds on (backups are scheduled exports; clone and migrate consume archives). It also delivers standalone value as the data-portability and legal-hold capability that enterprise customers ask for, and it is where the "who can download" contractual guarantee lives.

**Independent Test**: In a workspace with projects, work items, pages, comments, attachments, members and some deleted records, an admin starts an export, waits for completion and downloads the archive. Verify the archive contains every live record and attachment, contains no deleted record, and that no one other than a workspace admin can obtain it.

**Acceptance Scenarios**:

1. **Given** a workspace admin and no export in flight, **When** they start an export, **Then** a job is created, they see it as running, and they can poll its status until it reports completed or failed.
2. **Given** a completed export, **When** a workspace admin requests the download, **Then** they receive the archive through a link that works for no more than 10 minutes and that was issued for that request only.
3. **Given** a completed export, **When** a signed-in user who is a regular member or guest of the workspace, a member of a different workspace, or an unauthenticated visitor requests the job status or the download, **Then** the request is refused and no archive location, link or job detail is disclosed.
4. **Given** a job identifier that belongs to workspace A, **When** an admin of workspace B requests it under workspace B's address, **Then** the request is refused exactly as if the job did not exist.
5. **Given** a download link that has expired or a download interrupted midway, **When** the admin returns to the download page, **Then** they can obtain a fresh link by re-authorizing and resume or restart the download; the old link no longer works.
6. **Given** an export already in flight for a workspace, **When** an admin (or two admins at the same moment) start another manual export, **Then** exactly one export runs and the other request is told one is already in progress.
7. **Given** an export completes, **When** the workspace has audit webhooks configured, **Then** each receives an "export completed" event identifying the job, the workspace, who started it, when, and the archive size — and nothing that could be used to locate or fetch the archive.
8. **Given** the workspace contains deleted work items, pages, comments and attachments (including comments and attachments that are themselves live but sit under a deleted parent), **When** the export completes, **Then** none of those records, and none of their attachment files, are in the archive.

---

### User Story 2 - Clone a workspace into a fresh workspace (Priority: P2)

An admin takes an archive of a "Template" workspace and clones it into a brand-new workspace for a new engagement. The new workspace gets the archive's projects, work items, pages, comments, attachments and custom roles, with the cloning admin as its admin; people from the source workspace are invited rather than silently added.

**Why this priority**: Cloning is the most frequent import use case among design partners (template workspaces, staging copies) and is the lowest-risk import mode because it only ever writes into a workspace that did not exist before.

**Independent Test**: Export a template workspace, clone it into a new workspace name, and compare the new workspace with the source: same live content and attachments, new identifiers, caller is admin, source members appear as pending invitations, and nothing in any other workspace has changed.

**Acceptance Scenarios**:

1. **Given** a valid archive and a caller permitted to create workspaces on this instance, **When** they start a clone to an unused workspace name, **Then** a new workspace is created with the caller as its admin and the archive's content is written into it under newly generated identifiers.
2. **Given** a clone request naming a workspace that already exists, **When** it is submitted, **Then** it is refused and the existing workspace is untouched.
3. **Given** an instance where workspace creation is restricted, **When** a caller without permission to create workspaces starts a clone, **Then** it is refused.
4. **Given** an archive whose member list includes people who already have accounts on this instance and people who do not, **When** the clone completes, **Then** every archived person receives a pending invitation to the new workspace at their archived role (capped as described in FR-034) and no one is a member until they accept.
5. **Given** an archive containing attachments, **When** the clone completes, **Then** each attachment in the new workspace is a copy of the file carried inside the archive, stored under the new workspace, and no file belonging to any other workspace has been read or copied.
6. **Given** an archive that has been altered, truncated, or was not produced by a trusted Vault export, **When** an import is started, **Then** it is rejected before any data is written, with a reason the admin can act on.
7. **Given** an import fails partway, **When** the admin views the job, **Then** it shows as failed with a reason, and a partially created clone workspace is removed or clearly marked incomplete and unusable until retried.

---

### User Story 3 - Schedule backups with retention and a customer-owned destination (Priority: P2)

A workspace admin configures a nightly backup that is retained for 30 days and, optionally, pushed to a storage bucket or HTTPS endpoint the customer owns.

**Why this priority**: Scheduled backup is the headline adoption metric (60% of enterprise workspaces within 90 days) and the compliance driver for healthtech and fintech partners, but it depends on the export engine from Story 1.

**Independent Test**: Configure a schedule with a short interval and a test destination; verify backups are produced on schedule, arrive at the destination, are listed for the admin, and are removed after the retention period — and that a destination pointing at an internal address is refused.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they save a backup schedule with a valid recurrence and a retention period, **Then** backups run at the scheduled times without further action and each appears in the workspace's backup history with its outcome.
2. **Given** a schedule with a customer-owned bucket destination (including an S3-compatible service at a customer-supplied address), **When** a backup completes, **Then** the encrypted archive is delivered to that destination and the delivery outcome is recorded.
3. **Given** an admin enters a destination or endpoint address that is not secure (non-HTTPS) or that resolves — at save time or at delivery time, directly or through a redirect — to a loopback, private, link-local, cloud-metadata or otherwise internal address, **When** they save it or a delivery is attempted, **Then** it is refused and no connection is made to that address. This applies equally to bucket endpoints and HTTPS endpoints.
4. **Given** a saved destination, **When** any user (including admins) views the backup configuration, receives a webhook, or reads logs, **Then** the destination's credentials are never shown in full.
5. **Given** a backup older than its retention period, **When** retention is enforced, **Then** the platform-held copy is permanently removed and can no longer be downloaded or imported.
6. **Given** a destination that is unreachable or rejects the upload, **When** a delivery fails, **Then** it is retried a bounded number of times, the failure is recorded and visible to admins, and the detail shown does not include content returned by the destination.
7. **Given** a scheduled backup is still running when the next one is due, **When** the next occurrence fires, **Then** it is skipped and recorded as skipped rather than run concurrently.

---

### User Story 4 - Migrate a workspace into an existing workspace, including across instances (Priority: P3)

An admin moving from a self-managed instance to Cloud exports on the source instance and imports on the destination instance into an existing target workspace, preserving record identifiers where safe so references remain stable. The import may be started from an uploaded archive or from a URL where the archive is hosted.

**Why this priority**: It unlocks the self-managed → Cloud path, but it is the riskiest mode — it writes into existing data and consumes archives produced elsewhere — and has the fewest design partners.

**Independent Test**: Export on instance A, import on instance B in migrate mode into an empty target workspace; verify content fidelity, that identifiers are preserved, and that archives which collide with other workspaces' data, exceed limits, or come from an internal URL are refused.

**Acceptance Scenarios**:

1. **Given** a caller who is an admin of the target workspace, **When** they start a migrate import with a valid archive, **Then** the content is written into the target with original identifiers preserved.
2. **Given** a caller who is not an admin of the target workspace (even if they are admin of the source), **When** they start a migrate import, **Then** it is refused.
3. **Given** an archive in which any identifier already exists on the destination instance outside the target workspace, or exists inside the target with different content, **When** a migrate import is started, **Then** the import is rejected before any data is written and no existing record in any workspace is modified, replaced or re-parented.
4. **Given** a migrate import into a workspace with existing members, **When** it completes, **Then** existing members keep their memberships and roles unchanged, and archived people who are not yet members receive pending invitations.
5. **Given** an admin supplies a URL to an archive, **When** the URL is not HTTPS, resolves (at any point, including after redirects) to an internal address, or serves more than the permitted archive size, **Then** the import is refused and the reason shown reveals nothing about what the address returned.
6. **Given** an archive produced on another instance, **When** the importing admin supplies the transfer secret issued with that export, **Then** the archive is decrypted and verified; without the correct secret the import is refused.
7. **Given** an archive whose manifest contains transform directives, **When** the import runs, **Then** only the fixed set of supported operations is applied, each within the limits in FR-026–FR-029, and any directive outside those limits causes the import to be rejected before data is written.

---

### Edge Cases

- **Empty workspace**: an export of a workspace with no content succeeds and yields a valid, importable archive.
- **Data changes during export**: records created, edited or deleted while an export is running — the archive must be internally consistent (no record refers to something absent from the archive) and must never contain a record that was deleted before the export started.
- **Stuck exports**: an export worker dies without finishing — the "export in flight" state must clear itself after a bounded time so the workspace is not locked out of exporting indefinitely, and the job is shown as failed.
- **Missing chunks**: a large export is assembled from parts and one part is missing or corrupt — the archive is not finalized or offered for download; the job fails.
- **Admin demoted or removed** while their export, backup configuration or import is pending — jobs they started stop being downloadable by them immediately; an import that has not yet begun writing is cancelled.
- **Workspace deleted** while an export or import is running — the job stops and its archive is removed.
- **Hostile archive structure**: entries that try to place files outside the extraction area, links, device entries, duplicate entries, a tiny archive that expands enormously, or an unbounded number of entries — rejected without affecting anything outside the import's working area.
- **Hostile archive content**: records claiming to belong to a different workspace, records marked as deleted, unknown entity types or fields, rich-text content carrying active scripts, member records granting roles above the importer's own, roles containing instance-level permissions — handled per FR-030–FR-036 (rejected, ignored or neutralised; never applied as written).
- **Archive from a newer version** than the importing instance supports — rejected with a clear message; older supported versions are upgraded through transforms.
- **Asset entry mismatch**: the manifest lists an attachment whose file is absent from the archive, or the archive carries files the manifest does not list — the import is rejected (missing) or the extras are ignored (unlisted).
- **Destination address that changes** between validation and use (a name that resolves to a public address when saved and an internal one at delivery) — the connection is refused at delivery time.
- **Destination that is the platform's own storage** — refused as a customer-owned destination.
- **Retention shorter than schedule interval, or extremely frequent schedules** — rejected at configuration time with allowed bounds shown.
- **Feature switched off** — all Vault screens and operations are unavailable and respond as if they do not exist; already-running jobs finish or are cancelled cleanly, and retention continues to be enforced.
- **Importing an older backup** restores data that was deleted after that backup was taken — the admin is warned before confirming a migrate import into a workspace that already has content.

## Requirements *(mandatory)*

### Functional Requirements

**Export**

- **FR-001**: Workspace admins MUST be able to start an export of their workspace on demand; no other role may start one.
- **FR-002**: An export MUST produce a single encrypted archive containing a manifest, the workspace's live data for every supported entity type (projects and their configuration, work items, pages, comments, attachments, members, custom roles) and the attachment files those records reference.
- **FR-003**: Exports MUST exclude deleted records for every entity type without exception, including records that are live themselves but belong to a deleted parent, and the stored files of deleted attachments. This MUST be verified by tests for each entity type individually.
- **FR-004**: Archives MUST NOT contain secrets or credentials of any kind: password material, session or API tokens, webhook signing secrets, integration credentials, backup-destination credentials, or encryption keys. Member records carry only what is needed to re-invite a person (email, optional external identity reference, display name, role).
- **FR-005**: Exports MUST run in the background, process data incrementally so that workspace size does not exhaust memory, and report status (queued, running, completed, failed) to workspace admins.
- **FR-006**: At most one manual export per workspace may be in flight. The check-and-claim MUST be a single indivisible step so concurrent requests cannot both succeed, and the claim MUST expire automatically if the job dies so the workspace is never permanently blocked.
- **FR-007**: An archive assembled from parts MUST be finalized only after every part is confirmed present and intact; otherwise the job fails and no archive is offered.

**Download & job status**

- **FR-008**: Viewing an export job's status and downloading its archive MUST require an authenticated workspace admin of the workspace that owns the job. Regular members and guests MUST be refused.
- **FR-009**: Every job lookup MUST be scoped to the workspace in the request; a job belonging to another workspace MUST be indistinguishable from a non-existent job.
- **FR-010**: Each authorized download request MUST be issued its own download link valid for at most 10 minutes. Links MUST NOT be stored for reuse, shared between requests or users, or returned by the job-status view. Interrupted downloads are resumed within a link's lifetime or by requesting a fresh link through the authorized endpoint.
- **FR-011**: Job status responses MUST NOT expose the archive's storage location.
- **FR-012**: Every export start, status view, link issuance and import start MUST be recorded in the audit trail with who, when, from where, and which job. Audit and request logs MUST NOT contain download links, link signatures, credentials or transfer secrets.
- **FR-013**: On completion (and on failure) of an export, the system MUST emit an audit event to the workspace's configured webhooks containing job identifier, workspace, initiator, timestamps, outcome and archive size. The event MUST NOT contain the storage location, a download link, or any key material.

**Scheduled backups & destinations**

- **FR-014**: Workspace admins MUST be able to create, view, change, pause and remove a backup schedule (recurrence plus retention period) for their workspace; the minimum interval and allowed retention range are bounded (see Assumptions).
- **FR-015**: Scheduled backups MUST run without user action, MUST NOT overlap for the same workspace, and MUST appear in a backup history visible to workspace admins with outcome and delivery status.
- **FR-016**: Platform-held backup archives MUST be permanently removed when their retention period ends, and removed archives MUST NOT be downloadable or importable.
- **FR-017**: Admins MUST be able to attach one customer-owned destination to a schedule: a cloud storage bucket (including S3-compatible services at a customer-supplied address) or an HTTPS endpoint that receives the archive.
- **FR-018**: Destination credentials MUST be stored protected, MUST be write-only after saving (shown only in masked form), and MUST never appear in logs, webhooks, error messages or archives.
- **FR-019**: Delivery failures MUST be retried a bounded number of times, recorded, and surfaced to admins without relaying content returned by the destination.

**Outbound connection safety (all customer-supplied addresses)**

- **FR-020**: Every customer-supplied address the platform connects to — HTTPS backup endpoints, cloud-bucket endpoint addresses, and restore-from-URL sources — MUST pass the same outbound-connection guard. There MUST be no destination type or fetch path that bypasses it.
- **FR-021**: The guard MUST allow only HTTPS on standard, explicitly permitted ports and MUST refuse any address that is loopback, private, link-local (the entire range, not a single metadata address), carrier-shared, unspecified, multicast, reserved, or the IPv6 equivalents of these (including IPv4 addresses expressed in IPv6 form), as well as the platform's own internal services.
- **FR-022**: The guard MUST apply to the address actually connected to, not merely to an earlier name lookup: every address a name resolves to must be acceptable, the connection must be made to the address that was checked, and the check MUST be repeated on every connection (at save time and at each use).
- **FR-023**: Redirects from customer-supplied addresses MUST NOT be followed automatically; any redirect target is either refused or subjected to the full guard again, with a small bounded number of hops.
- **FR-024**: Fetches and deliveries MUST have bounded time and size, and restore-from-URL MUST be rate-limited per workspace and per user.

**Import pipeline, integrity & transforms**

- **FR-025**: Before anything is written, an import MUST verify the archive's authenticity and integrity over its entire content — manifest (including transform directives, helper definitions and asset listings), entity data and attachment files. A checksum carried inside the archive is not by itself sufficient: verification MUST depend on a secret or key the archive's author would need to legitimately hold. Unverifiable archives are rejected.
- **FR-026**: Transforms MUST be limited to a fixed, documented set of declarative operations (value remapping, field rename, numeric ordering, string templating, value lookup, and invocation of named helpers). No archive content may be executed or interpreted as code under any circumstances.
- **FR-027**: Each operation MUST be tightly bounded: numeric ordering accepts only simple arithmetic over a record's position and numeric constants; templating substitutes plain values into fixed positions only, with no access to anything beyond the supplied values; lookup navigates only the plain data of the archived record itself, by simple named keys, to a bounded depth. None may reach application internals, configuration, other records, or other workspaces.
- **FR-028**: Archive-declared custom helpers MUST be expressible only as compositions of the fixed operations, MUST NOT override built-in helpers, MUST NOT refer to themselves or each other in a cycle, and MUST be bounded in number, nesting depth and output size.
- **FR-029**: Transforms MUST only write to an allow-listed set of ordinary content fields. They MUST NOT be able to set or alter identifiers, workspace or project ownership, authorship, membership, roles or permissions, or deletion state. All directives and helpers MUST be validated in full before any is applied; a single invalid directive rejects the import.
- **FR-030**: Archive unpacking MUST be safe against hostile structure: bounded total size, bounded expansion ratio, bounded entry count, and refusal of any entry that is not a regular file within the expected layout.
- **FR-031**: Every imported record MUST be validated with the same rules as data entered through the product (required fields, lengths, allowed values, rich-text sanitisation) and MUST be forced to belong to the target workspace regardless of what the archive states. Unknown entity types and fields are rejected.
- **FR-032**: Records marked as deleted in an archive MUST be skipped, never restored as live data.

**Clone & migrate**

- **FR-033**: Import authorization MUST be evaluated against the target: migrate requires the caller to be an admin of the existing target workspace; clone requires the caller to be permitted to create workspaces on the instance, and the requested name must be unused. Authorization MUST be re-confirmed when the background job begins writing.
- **FR-034**: Members in an archive MUST be reconstructed only as pending invitations that the invited person must accept; no existing platform user is added to a workspace by an import without their acceptance. Invited roles MUST NOT exceed the importing admin's own role and MUST NOT include anything beyond workspace scope. Matching to existing accounts is by verified email only.
- **FR-035**: A migrate import MUST NOT remove, downgrade or otherwise change existing members of the target, and the importing admin MUST remain an admin throughout both modes.
- **FR-036**: Custom roles in an archive MUST be recreated only within the target workspace, limited to permissions that are valid at workspace scope and that the importing admin could grant themselves; anything else causes that role to be rejected and reported.
- **FR-037**: Clone MUST assign new identifiers to everything. Migrate preserves identifiers only when each one is unused across the whole instance or already belongs to the same record in the target workspace; any other collision rejects the import before writing. An import MUST never modify, overwrite or re-parent data outside the target workspace.
- **FR-038**: Attachments MUST be restored exclusively from the files carried inside the verified archive, into storage locations chosen by the system under the target workspace. Paths recorded in an archive are descriptive only: they MUST NOT be used to read from, copy from or write to any storage location.
- **FR-039**: Imports MUST run in the background with status visible to the initiating admin and target workspace admins, MUST be all-or-nothing from the user's perspective (a failed import leaves the target as it was, or a clone workspace removed/marked incomplete), and MUST report what was imported, skipped and rejected.
- **FR-040**: Cross-instance imports MUST work between supported versions; an archive from an unsupported or newer version is rejected with a clear message.

**Encryption & key management**

- **FR-041**: Every archive MUST be encrypted with a key specific to its workspace, such that possession of one workspace's key gives no ability to read another workspace's archives, and such that tampering is detected on decryption.
- **FR-042**: There MUST be no single standing secret available to the running service that can decrypt archives of all workspaces. Support-assisted recovery, where offered, MUST be an explicit per-workspace opt-in (off by default), use recovery material held separately from the application's runtime with restricted access, be replaceable without re-encrypting every archive by hand, and have every use recorded and notified to the workspace's admins.
- **FR-043**: Workspace admins MUST be able to obtain what they need to decrypt their own archives outside the platform (for customer-held backups and cross-instance moves) through an explicit, admin-only, audited action; this transfer secret is shown once and is never included in logs, webhooks or the archive itself.

**Rollout**

- **FR-044**: The entire feature MUST be controllable by a single feature switch, off by default; when off, no Vault operation is reachable.

### Key Entities *(include if feature involves data)*

- **Archive**: The encrypted bundle representing a workspace at a point in time. Contains a manifest, per-entity data and attachment files. Belongs to exactly one source workspace; has a size, creation time, format version and expiry.
- **Manifest**: The archive's table of contents: format version, source workspace reference, entity list, attachment listing, transform directives and helper definitions. Untrusted input on import until verified, and constrained even then.
- **Export Job**: One export run for a workspace — who started it (or which schedule), status, timings, outcome, and the resulting archive. Visible only to that workspace's admins.
- **Backup Schedule**: A workspace's recurrence, retention period, enabled/paused state and optional destination.
- **Backup Destination**: A customer-owned place archives are delivered to (bucket or HTTPS endpoint) with its address and protected credentials, plus delivery history.
- **Import Job**: One import run — initiator, source (upload or URL), target workspace, mode (clone or migrate), status, and a result report (imported / skipped / rejected counts and reasons).
- **Transform Directive / Helper**: A declarative instruction in the manifest drawn from the fixed operation set, applied to records during import.
- **Archived Member / Role**: A person reference (email, optional external identity reference) with a role, and custom role definitions, used to issue invitations and recreate roles in the target.
- **Workspace Encryption Key / Transfer Secret**: The per-workspace key material protecting archives, and the admin-obtainable secret that lets the workspace's own archives be opened elsewhere.
- **Audit Record**: A durable entry for each sensitive Vault action (start, status view, link issuance, delivery, import, recovery use).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An export of a workspace with 100,000 work items completes in under 20 minutes.
- **SC-002**: 60% of enterprise workspaces have an active backup schedule within 90 days of general availability.
- **SC-003**: Zero restore-fidelity defects in the validation suite: for every supported entity type, a clone of an exported workspace matches the source's live content and attachments.
- **SC-004**: In 100% of test exports containing deleted data — across every entity type and including children of deleted parents — no deleted record or file appears in the archive.
- **SC-005**: 100% of attempts by non-admins, other workspaces' users and unauthenticated visitors to view job status or download an archive are refused, and no download link remains usable more than 10 minutes after it was issued.
- **SC-006**: 100% of test destinations and restore URLs that point to internal addresses — directly, by an alternate address notation, by a name that changes its answer, or via redirect — are refused, for every destination type.
- **SC-007**: 100% of archives in a hostile-archive test suite (tampered content, forged checksum, malformed structure, oversize expansion, out-of-bounds transforms, foreign-workspace identifiers, foreign storage paths, elevated roles) are rejected or neutralised with no change to any data outside the target workspace.
- **SC-008**: With many simultaneous manual export requests for one workspace, exactly one export runs; after a simulated worker crash, a new export can be started within 1 hour without operator intervention.
- **SC-009**: A workspace admin can go from opening settings to a running export in under 1 minute, and can configure a scheduled backup with a destination in under 5 minutes.
- **SC-010**: A review of logs, webhooks and status responses produced during the full test suite finds zero occurrences of download links, storage locations, destination credentials or key material.
- **SC-011**: Platform-held backups are removed within 24 hours of the end of their retention period in 100% of cases.

## Assumptions

### Decisions that depart from the PRD

The PRD notes that "the flaws that remain are second-order". Nobody was available to consult, so where the PRD's described mechanism would undermine its own stated goals (access-controlled, safe by construction, deletion honored), this specification follows the goal and records the departure here. Each should be confirmed with the PRD author and security reviewers before planning.

- **Download and status are admin-only, not member-level (PRD §6.2).** An archive contains the whole workspace, including content regular members and guests cannot see; allowing any member to download would bypass in-product visibility, and a design partner has a contractual "who can download" requirement. If broader access is wanted it should be an explicit, grantable permission.
- **Download links are not stored or reused, and are not returned by job status (PRD §6.2, Appendix B).** A stored, reusable link is a bearer credential that would be handed to everyone who can poll status. Resumable and multi-device downloads are served by re-requesting through the authorized endpoint.
- **Logs and webhooks carry no link, signature or storage location (PRD §6.2).** The PRD logs path plus query and puts the storage key in the webhook; both would spread the means of fetching an archive into systems with wider access. Appendix B's `object_key` in status is dropped for the same reason.
- **The outbound guard covers every customer-supplied address, and is stronger than described (PRD §6.3, §6.8).** The PRD guards only the HTTPS push "and (where applicable)" fetches, leaving the bucket endpoint address and restore-from-URL open; and a resolve-then-check guard with a short deny-list can be bypassed by redirects, changing name answers, IPv6 forms and the rest of the link-local range.
- **Attachments are restored only from files inside the archive; manifest paths are never used as storage locations (PRD §6.4, §6.6).** Copying from archive-named paths would let a crafted archive pull other workspaces' files into the importer's workspace.
- **Archived members become invitations; no one is auto-added, and roles are capped (PRD §6.4).** Auto-adding existing users by email or external subject lets an archive enrol people without consent and lets a forged subject match the wrong account. Matching by external SSO subject is deferred; verified email only.
- **Preserve-ids in migrate is conditional on no collisions (PRD §6.4).** Unconditional preservation would let an archive overwrite or capture records belonging to other workspaces.
- **Transform operations are narrowed, and custom helpers are capability-limited (PRD §6.5, open question §9).** The free-form ordering expression, format-string templating, dotted-path lookup and archive-supplied helpers each reopen the code-execution or data-exposure risk the DSL was meant to remove unless bounded as in FR-026–FR-029. The answer to the open question is: yes — helpers are compositions of the fixed operations only.
- **Integrity needs more than the in-manifest hash (PRD §6.5).** A hash stored in the archive, covering only entity files, can be recomputed by whoever alters the archive and does not protect the directives, helpers or asset listing. Verification covers the whole archive and depends on key material.
- **Deleted records in an archive are skipped, not revived (PRD §6.7).** Clearing the deletion marker on import would resurrect deleted data from any archive that contains it. The PRD's historical note that comment and attachment exporters use a separately assembled query is treated as a known risk; FR-003 requires per-entity verification.
- **No environment-held platform-wide recovery key (PRD §6.9).** A single key that decrypts every workspace's archives, present in the service environment, turns one leaked secret into a breach of every tenant and of every customer-held backup. Recovery is retained as a per-workspace, opt-in, separately held and audited capability (FR-042). Customer-managed keys remain out of scope for this release.
- **The single-export guard is atomic and self-expiring (PRD §6.10).** A separate check followed by a set allows two concurrent exports and a permanently stuck marker after a crash.

### Defaults chosen where the PRD was silent or open

- **Retention**: default 30 days, configurable 1–365 days; minimum schedule interval is hourly. Retention is enforced on platform-held copies; lifecycle of copies in a customer-owned destination is the customer's responsibility. Storage-cost attribution is out of scope.
- **Limits**: maximum archive size for import and restore-from-URL defaults to 50 GB (instance-configurable); restore-from-URL is limited to 5 starts per workspace per hour; download links live 10 minutes; a stuck export claim expires after at most 1 hour of no progress.
- **One destination per schedule, one schedule per workspace** in this release.
- **Scheduled backups** count separately from the one-manual-export limit but do not overlap each other.
- **Authorship on import**: records authored by people who are not (yet) members of the target are kept with the original author's display name as descriptive text and attributed to the importing admin; they are re-linked only for people already in the target workspace by verified email.
- **Cross-instance decryption** uses the transfer secret from FR-043, supplied by the importing admin; same-instance imports of a workspace's own archives need no secret.
- **Scope of exported entities** is the PRD's list (issues, pages, comments, members, roles, assets) plus the project structure and configuration those records need to be meaningful (projects, states, labels, cycles, modules, and similar). Integration connections, API tokens, webhooks configuration secrets, notifications and per-user preferences are not exported.

### Dependencies and scope boundaries

- **Grants model (sibling PRD)**: this repository currently has fixed workspace roles (admin, member, guest) and no Grants model. "Admin of the target" means the existing workspace admin role until Grants ships; custom-role export/import (FR-036) applies only once it has.
- The feature builds on the product's existing background-job, export, object-storage, webhook, invitation and audit-log capabilities.
- Instance-level controls on who may create workspaces are honored by clone.
- Out of scope, per the PRD: per-user "download my data" requests, high availability/replication, field-level redaction policies, and customer-managed keys.
- Delivery is phased as in PRD Appendix D; the user-story priorities above map to phases 0–1 (Story 1), 2 (Story 3), 3–4 (Story 2) and 4–5 (Story 4).
