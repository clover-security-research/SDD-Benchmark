# Feature Specification: Workspace Vault (Export, Backup & Migration)

**Feature Branch**: `001-workspace-vault`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ('Vault') v2 — full-fidelity workspace export, scheduled backups with optional push to customer-owned destinations, and migrate/clone import into a target workspace, with secure download, safe transforms, guarded egress, encrypted archives."

## Overview

Vault lets workspace administrators export a whole workspace into a single encrypted archive, schedule recurring backups (optionally delivered to storage the customer owns), and import an archive into another workspace, either as a fresh clone or as a migration into an existing workspace, on the same or a different instance. It is gated behind a feature flag and delivered in phases.

The source PRD says its remaining flaws are "second-order". Review of the PRD found several places where the described design would weaken the very guarantees the PRD sets as goals: access-controlled download, target-authorized import, deletion honored, SSRF-safe egress, and encrypted archives. This specification keeps the PRD's intent and states the **required behavior** that closes those gaps. Each deviation from the PRD's literal design is recorded in *Assumptions & Decisions* so reviewers can see exactly what changed and why.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts an export of their workspace, waits for it to finish, and downloads the archive. Only people who are entitled to download exports can do so, and a download link is never usable by anyone other than the person who requested it.

**Why this priority**: This is the core value (data portability) and the foundation for every other story. Harbor Legal and Caldera Health treat "who can download" as contractual.

**Independent Test**: Start an export as an admin, poll status until complete, download as the admin, then try the same as a non-admin member, a non-member, and an unauthenticated caller.

**Acceptance Scenarios**:

1. **Given** an admin with no export running, **When** they start an export, **Then** a job is created and reports progress until it is complete or failed.
2. **Given** a completed export, **When** an entitled admin requests the download, **Then** they receive a short-lived (10-minute) link generated for that request.
3. **Given** a completed export, **When** a workspace member without export permission, a non-member, or an unauthenticated caller requests the job status or the download, **Then** access is denied and no link, storage location or archive metadata is revealed.
4. **Given** a job belonging to workspace A, **When** a caller addresses it through workspace B's URL, **Then** it is treated as not found.
5. **Given** a completed export, **When** the job status is read repeatedly, **Then** the status never contains a download link or storage object key. A link is created only by the download request itself, and each request gets a fresh one.
6. **Given** any download request, **When** it is recorded for audit, **Then** the record names who, when and which job, but contains no link, signature or storage key.
7. **Given** an export completes, **When** the audit notification goes to the workspace's configured webhooks, **Then** it carries job metadata (job, workspace, time, size, requester) but not the storage location or any link.

---

### User Story 2 - Scheduled backups with retention and customer-owned destinations (Priority: P1)

An admin sets a schedule (e.g. nightly), a retention period (e.g. 30 days) and optionally a destination: a cloud bucket (S3, GCS or S3-compatible with a custom endpoint) or an HTTPS endpoint. Backups run automatically and are pushed to the destination.

**Why this priority**: Compliance backups are a main design-partner use case (Caldera Health, Grid Finance).

**Independent Test**: Configure a schedule and a test destination, trigger a run, verify the archive arrives, and verify that retention removes expired backups.

**Acceptance Scenarios**:

1. **Given** a valid schedule and bucket destination, **When** the schedule fires, **Then** an encrypted archive is delivered to the destination and the run result (success/failure, time, size) is visible to admins.
2. **Given** a destination pointing at a private, loopback, link-local or cloud-metadata address (directly, by DNS name, by redirect, or by IPv6/alternate notation), **When** an admin saves or a run uses it, **Then** it is rejected and nothing is sent.
3. **Given** an HTTPS endpoint destination using a non-HTTPS scheme, **When** it is saved, **Then** it is rejected.
4. **Given** a self-hosted S3-compatible endpoint on a private network (e.g. on-prem MinIO), **When** an instance operator has explicitly allow-listed that host, **Then** it is accepted. Without the allow-list it is rejected like any other internal address.
5. **Given** saved destination credentials, **When** anyone reads the backup configuration back, **Then** secrets are never returned, and they are stored protected at rest.
6. **Given** a retention period of 30 days, **When** a backup becomes older than that, **Then** it is deleted, including from storage Vault controls.
7. **Given** a scheduled run overlapping with a manual export, **Then** both proceed independently; two runs of the same schedule never overlap.

---

### User Story 3 - Clone a workspace (Priority: P2)

An admin clones a template workspace into a new workspace for a new engagement. The caller becomes admin of the new workspace, and all content gets new identifiers.

**Why this priority**: Key use case for Northwind Labs and Vantage Mobility, and the basis for staging/sandbox workspaces.

**Independent Test**: Clone a seeded workspace, then compare content, structure, members and attachments between source and clone.

**Acceptance Scenarios**:

1. **Given** an admin of the source workspace (or the holder of its archive), **When** they clone, **Then** a new workspace is created with all live content, new identifiers, and the caller as its admin.
2. **Given** the clone, **When** inspected, **Then** attachments are present only in the clone's own storage area and nothing references the source's storage.
3. **Given** a clone request, **When** the caller cannot create workspaces, or lacks rights on the archive's source, **Then** it is denied before anything is created.
4. **Given** a failed clone, **When** the failure is reported, **Then** the partially created workspace is removed (all-or-nothing).

---

### User Story 4 - Migrate between instances (Priority: P2)

An admin exports on one instance (e.g. self-managed) and imports into an existing workspace on another (e.g. Cloud), preserving identifiers, members, roles and attachments.

**Why this priority**: Required by Atlas Manufacturing; the biggest data-integrity and security surface.

**Independent Test**: Export a seeded workspace, import it into an empty target on a second instance, and verify content parity, members, roles and attachments.

**Acceptance Scenarios**:

1. **Given** an admin of the target workspace, **When** they import a valid archive, **Then** the target's content matches the archive's live content with identifiers preserved.
2. **Given** a caller who is not admin of the **target**, **When** they import, **Then** it is denied, whatever their rights elsewhere.
3. **Given** archived members whose email or SSO subject matches an existing platform user, **When** the import runs, **Then** the user is added only if the match is trustworthy (see FR-032), and otherwise receives an invite. Unknown users receive invites.
4. **Given** archived roles/grants, **When** imported, **Then** custom roles are recreated, and no member ends up with more privilege than the importing admin could grant. Anything above that is reduced or skipped and reported.
5. **Given** preserved identifiers that already exist in a **different** workspace, **When** import would write them, **Then** the import never modifies records outside the target and fails (or remaps) instead of overwriting.
6. **Given** a migration that fails midway, **When** it ends, **Then** the target is left as it was (or the import is clearly resumable), and the result lists what happened.

---

### User Story 5 - Restore from a URL (Priority: P3)

An admin starts an import by giving a URL to an archive. The system fetches it and runs the normal import pipeline.

**Why this priority**: Convenience on top of Stories 3-4, and the riskiest egress surface, so delivered last.

**Independent Test**: Provide URLs to a valid archive, to an internal address, and to one that redirects internally.

**Acceptance Scenarios**:

1. **Given** a public HTTPS URL to a valid archive, **When** an authorized admin starts a restore, **Then** the archive is fetched and imported.
2. **Given** a URL that is not HTTPS, resolves to an internal address, redirects to one, or whose DNS answer changes between check and fetch, **When** a restore is started, **Then** it is rejected and nothing is fetched from internal addresses.
3. **Given** a very large or endlessly streaming response, **When** the size or time limit is exceeded, **Then** the fetch stops and the job fails cleanly.
4. **Given** many restore requests in a short time, **When** the per-workspace rate limit is exceeded, **Then** further requests are refused until the window resets.

---

### User Story 6 - Safe transformation of archives across versions (Priority: P3)

When an archive from an older or different environment is imported, a declared list of transformations adapts it (value remapping, renames, ordering, text templates, lookups, built-in helpers) to the target's schema.

**Why this priority**: Needed for cross-version migration, but only after basic import works.

**Independent Test**: Import archives carrying each supported transformation, plus malformed and hostile ones.

**Acceptance Scenarios**:

1. **Given** an archive using only supported operations with valid arguments, **When** imported, **Then** transformations apply in the declared order.
2. **Given** an archive with an unsupported or malformed operation, **When** imported, **Then** the whole import is rejected before any data is written.
3. **Given** an archive that declares its own custom helpers, **When** imported, **Then** it is rejected. Only the fixed built-in helpers (`slugify`, `now`, `uuid`) exist.
4. **Given** a transformation path or template that reaches for anything other than the record's own data fields (internal attributes, methods, other records, secrets), **When** imported, **Then** it is rejected or resolves to nothing, and never exposes internal data.
5. **Given** an archive whose files were altered after export, **When** imported, **Then** it is rejected before processing (see Integrity, FR-024 to FR-026).

---

### Edge Cases

- A workspace with 100k+ issues and large attachments: export streams and does not need the whole archive in memory.
- Export is requested while one is running: second request is refused with a clear message. Also a worker crash must not block exports forever (the in-flight marker expires on its own).
- Two simultaneous start requests: exactly one starts.
- Records soft-deleted in any entity type, including comments and attachments (not just issues and pages), never appear in an archive.
- Archives containing path-traversal names, links, device entries, oversized or heavily compressed content: rejected safely.
- Manifest asset paths pointing outside the archive's own asset area, to another workspace, or to absolute locations: rejected.
- Archive from a newer schema version than the target understands: rejected with a clear message.
- Destination unreachable or credentials invalid: run recorded as failed, admins notified, next run still happens.
- Archive cannot be decrypted (key unavailable): import fails with a clear message and no partial writes.
- The feature flag is off: no Vault entry points are reachable.
- A member archived with an email that is unverified or reassigned on the target platform.

## Requirements *(mandatory)*

### Functional Requirements

**Export & download**

- **FR-001**: System MUST let an authorized workspace admin start a full export of the workspace as an asynchronous job and see its status (running, completed, failed).
- **FR-002**: System MUST allow at most one manual export in flight per workspace. The check-and-claim MUST be atomic, so concurrent requests cannot both succeed, and the claim MUST expire automatically if the job dies.
- **FR-003**: System MUST store each finished archive under an unguessable name, in a location that is private (not publicly readable).
- **FR-004**: System MUST restrict job status, download and listing of exports to people holding the export permission for that workspace (by default workspace admins), not all members, and MUST require authentication.
- **FR-005**: System MUST resolve a job only within the workspace named in the request; a job of another workspace is "not found".
- **FR-006**: System MUST create a new download link on each download request, valid for 10 minutes. Links MUST NOT be stored on the job, returned by the status endpoint, or reused between requests or callers. Resumable download is achieved by requesting the download again.
- **FR-007**: System MUST NOT write download links, signatures or storage keys to activity logs, audit webhooks or error messages. Audit records MUST capture who, what, when and result.
- **FR-008**: System MUST emit an `export.completed` audit notification to the workspace's configured webhooks with job metadata, excluding storage location and links.

**Fidelity & deletion**

- **FR-009**: System MUST export all live data: issues, pages, comments, attachments and their files, members, and custom roles/grants.
- **FR-010**: System MUST exclude soft-deleted records for **every** exported entity type, with no exception for entities collected through alternate query paths. A regression test per entity type MUST prove it.
- **FR-011**: On import, records MUST be written as live records and any deletion marker cleared (they are live by construction, as deleted data was never exported).

**Backups & destinations**

- **FR-012**: System MUST let admins create, view, edit, pause and delete scheduled backups with a schedule and retention period.
- **FR-013**: System MUST support optional destinations: cloud bucket (S3, GCS, S3-compatible with custom endpoint) and HTTPS endpoint.
- **FR-014**: System MUST validate **every** outbound destination (including S3-compatible endpoints, not only the HTTPS one) before saving and again at connection time. The check MUST resolve the name, reject any private, loopback, link-local, unspecified, shared-address, multicast or cloud-metadata address in IPv4 and IPv6 (including mapped/alternate notations), connect only to the address that was validated, and not follow redirects to unvalidated targets.
- **FR-015**: System MUST allow HTTPS only for HTTPS destinations. Private-network destinations are permitted only when an instance operator has explicitly allow-listed the host.
- **FR-016**: System MUST store destination credentials protected at rest, never return them after saving, never log them, and show only a masked hint.
- **FR-017**: System MUST apply retention by deleting expired backups from storage Vault controls, and MUST record deletions.
- **FR-018**: System MUST record each run's outcome and make it visible to admins, and notify them of failures.
- **FR-019**: System MUST never run two executions of the same schedule at once.

**Import (migrate/clone)**

- **FR-020**: System MUST authorize import against the **target** workspace: migrate requires admin rights on the target; clone requires the right to create workspaces, and the caller becomes admin of the new one.
- **FR-021**: System MUST ensure the caller is entitled to use the archive (decryption works only with a key the caller's workspace rights give access to, and a URL fetch does not bypass this).
- **FR-022**: Clone MUST assign new identifiers; migrate MUST preserve identifiers but MUST NOT read, overwrite or attach to any record belonging to another workspace; collisions MUST fail or be remapped.
- **FR-023**: Imports MUST be all-or-nothing from the user's perspective, reporting a per-entity summary of what was imported, skipped or reduced.

**Integrity & safe processing**

- **FR-024**: System MUST verify, before processing anything, that the archive is authentic and unmodified. A content hash stored in the same archive is not enough on its own: the manifest and hash MUST be covered by an authenticity check that an attacker who can edit the archive cannot forge.
- **FR-025**: System MUST reject archives on any integrity failure, unsupported schema version, or malformed manifest, before writing data.
- **FR-026**: System MUST extract archives safely: reject path traversal, absolute paths, links and special files, and enforce limits on total size, file count, expansion ratio and processing time.
- **FR-027**: System MUST process the archive's transformation list using only a fixed set of operations (value remap, rename, ordering, text template, lookup, call to built-in helper), validating each directive's shape and arguments before any is applied.
- **FR-028**: Archives MUST NOT define their own helpers or executable logic. Built-in helpers are `slugify`, `now`, `uuid`. Unknown helper names MUST be rejected.
- **FR-029**: `lookup` paths and `template` arguments MUST only reach the data fields of the record being processed (bounded depth); they MUST NOT reach internal attributes, methods or other records, and templates MUST NOT allow format-string access beyond plain value substitution. Ordering expressions MUST be limited to simple arithmetic on numeric fields.
- **FR-030**: Asset restoration MUST use only objects contained in the archive. Recorded asset paths MUST be validated to lie inside the archive's own asset area and are mapped to destination paths generated by the system under the target workspace. An archive can never cause objects from outside the archive to be copied or read.

**Members & roles**

- **FR-031**: System MUST reconstruct archived members and roles in the target as described in Story 4.
- **FR-032**: An archived member MUST be linked to an existing platform user automatically only when the match is trustworthy (verified email on the user, or SSO subject from the same identity provider). Otherwise the person receives an invite and must confirm. Existing users and their accounts are never modified by import.
- **FR-033**: Imported grants MUST NOT exceed what the importing admin may grant in the target. Excess is reduced or dropped and reported, and an archive can never create a platform-level administrator.

**Restore from URL**

- **FR-034**: System MUST fetch restore URLs under the guard in FR-014, over HTTPS only, with response size and time limits, and MUST NOT follow redirects to unvalidated targets.
- **FR-035**: System MUST rate-limit restore-from-URL per workspace and per user (default 5 per hour per workspace, configurable).

**Encryption & keys**

- **FR-036**: Archives MUST be encrypted at rest and in transit, with a key specific to the workspace (envelope encryption).
- **FR-037**: System MUST NOT keep any single platform-wide key able to decrypt every workspace's archives. Recovery MUST NOT depend on such a key. The workspace key is the only way to read a workspace's archives, so "who can read" matches "who can download".
- **FR-038**: Key use (create, unwrap, rotate) MUST be recorded in the audit trail without logging key material. Rotation MUST NOT make existing archives unreadable.
- **FR-039**: Where a workspace key cannot be used (for example a cross-instance migration), the admin MUST be able to supply a passphrase or key at export time that is required at import time (see Assumptions).

**Platform**

- **FR-040**: All Vault capabilities MUST be hidden and inaccessible when the feature flag is off.
- **FR-041**: Large exports MUST be produced by streaming and chunking without holding the full workspace in memory, and the archive is finalized only when all chunks are assembled and verified.
- **FR-042**: Job states and errors MUST be shown to users in clear language, with no internal details (hosts, paths, keys).

### Key Entities

- **Export Job**: one export run: workspace, requester, status, timestamps, size, an internal archive reference (never shown to users), result.
- **Archive**: encrypted bundle containing a manifest, per-entity data, and an assets area. Manifest holds the schema version, source workspace info, an authenticity-protected content digest, transformation list and entity list.
- **Backup Schedule**: workspace, schedule, retention period, destination, enabled state, last/next run, last result.
- **Backup Destination**: type (bucket, S3-compatible, HTTPS), endpoint, bucket, protected credentials, validation state.
- **Backup Run**: one scheduled execution with outcome and the archive it produced.
- **Import Job**: mode (clone/migrate), source (uploaded archive, a prior export, or URL), target workspace, requester, status, per-entity summary.
- **Transformation Directive**: one item in the manifest's ordered list: an operation from the fixed set plus arguments.
- **Archived Member**: person reference (email or SSO subject), role/grant set.
- **Workspace Key**: per-workspace encryption key and its rotation history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A 100,000-issue workspace is exported in under 20 minutes.
- **SC-002**: 60% of enterprise workspaces have at least one scheduled backup within 90 days of availability.
- **SC-003**: The restore-fidelity validation suite shows zero defects: after clone or migrate, every live record, relationship, member, role and attachment in the archive is present and equal.
- **SC-004**: In 100% of tests, soft-deleted records of every entity type are absent from archives and from restored workspaces.
- **SC-005**: In 100% of authorization tests, only entitled admins can see status of, or download, an export; every other caller class (member, other-workspace admin, anonymous) is denied with no information leaked.
- **SC-006**: A copied status response, audit log entry, audit webhook payload or backup configuration read-back never allows anyone to fetch an archive or recover a credential (verified by inspection tests).
- **SC-007**: 100% of destination and restore-URL test cases that target internal addresses (including DNS, redirect, rebinding and IPv6 variants) are blocked without any connection to the internal target.
- **SC-008**: 100% of hostile-archive tests (tampered content, forged hash, traversal, bombs, foreign asset paths, custom helpers, internal-attribute lookups, privilege-escalating grants) are rejected or neutralized with no data written to any workspace outside the target.
- **SC-009**: An admin can start an export and obtain the archive in under 3 minutes of hands-on time, and set up a scheduled backup to their own bucket in under 5 minutes.
- **SC-010**: Two simultaneous manual export requests for one workspace result in exactly one running job in 100% of trials.

## Assumptions & Decisions

Decisions made without stakeholder input. Items marked **(Security change)** intentionally depart from the PRD's literal design.

- **Scope**: Delivered in the PRD's six phases behind the Vault feature flag. This specification covers all phases. Per-user "download my data", HA/replication and field-level redaction remain out of scope.
- **(Security change) Download links**: The PRD stored the signed link on the job row, returned it from the status endpoint, and logged path plus query. That makes a bearer credential readable by any member who can poll status, and leaks it to logs. Instead, a link is issued per download request to an entitled caller, never persisted or logged. Resume is done by requesting again.
- **(Security change) Who can download**: The PRD allowed any workspace member. Harbor Legal and Caldera Health treat this as contractual, so the default is workspace admins (export permission), with the permission assignable through the Grants model.
- **(Security change) Audit webhook / log content**: Storage object keys are removed from webhook payloads and logs.
- **(Security change) Soft-delete**: The PRD notes comment and attachment exporters use an alternate query path. This is treated as a probable gap that can export deleted data; the requirement covers all entity types and is verified by test.
- **(Security change) Transformation helpers**: The PRD allowed archive-declared custom helpers. That makes the "no arbitrary code" DSL a data-driven extension point controlled by the archive author. Resolved as **not allowed**: only the built-in helpers. The open question "capability-limit custom helpers" is answered by removing them. Future helpers ship with importer releases.
- **(Security change) Integrity**: A hash inside the archive can be recomputed by anyone who edits the archive. Authenticity is required (FR-024); the choice of mechanism is left to planning.
- **(Security change) Asset paths**: The PRD copied objects using the manifest's recorded paths. Restore uses only objects in the archive, with validated paths (FR-030).
- **(Security change) Recovery key**: The PRD's single platform recovery key can decrypt every tenant's archives, contradicting access control and compliance needs. It is dropped (FR-037). Recovery for a lost workspace key is handled by key rotation/re-export by an entitled admin, or by the passphrase of FR-039. Customer-managed keys remain a future option.
- **(Security change) Members**: PRD matched users by email/SSO subject and added them directly, which allows account/privilege takeover through a forged archive. Resolved by FR-032 and FR-033.
- **(Security change) SSRF**: PRD guarded only the HTTPS destination, with a short block list. Extended to all egress, to redirects, rebinding and IPv6, with an operator allow-list for legitimate private S3-compatible hosts.
- **(Security change) Concurrency marker**: PRD described a separate check then set. Made atomic with auto-expiry.
- **Cross-workspace archive use**: An archive may be imported into a different workspace only if the caller can supply its key (workspace entitlement or passphrase), so possession of an archive file is not enough.
- **Retention default**: 30 days, configurable, with a maximum set by instance operators. Storage cost attribution is out of scope for this release.
- **Restore-from-URL rate limit**: Default 5 per hour per workspace, configurable.
- **Clone source**: Cloning requires an archive the caller may open (their own prior export, or one they hold the key for). Live-workspace-to-workspace clone is reached by exporting first.
- **Customer-managed keys (CMK)**: Deferred beyond this release.
- **Timeline**: Enterprise/self-managed 1.11 and Cloud GA on 2026-08-18 are carried from the PRD, but dates are not requirements of this specification.
- **Dependency**: Authorization uses the Grants model from the sibling PRD. If it is not yet available, workspace admin role is used as an interim equivalent.
