# Feature Specification: Workspace Vault — Export, Backup & Migration

**Feature Branch**: `001-workspace-vault-export`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ('Vault') v2 — full-fidelity workspace export, scheduled backups with optional customer-owned destinations, and migrate/clone import, with authorized download, target-authorized import, a declarative transform language, guarded outbound requests, and encrypted archives."

## Overview

Vault lets workspace administrators take a complete, portable copy of a workspace, keep scheduled backups (optionally pushed to storage they own), and restore or clone an archive into another workspace on the same or a different instance. The PRD says its security-review fixes are already in, but several of its mechanisms still weaken the guarantees it claims. Where the PRD's literal design would defeat a stated goal (access-controlled download, target-authorized import, safe transforms, guarded egress, encrypted archives, honored deletion), this spec states the **guarantee** as the requirement. Each such decision is recorded under Assumptions and Design Decisions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts an export, watches its progress, and downloads the finished archive. Only people who are allowed to download it can do so, and the archive is protected end to end.

**Why this priority**: This is the core value and the foundation for backup and migration. It is also where "who can download is contractual" for design partners.

**Independent Test**: Start an export as an admin, wait for completion, download as the admin, then try to download as a non-admin member, a non-member, and an unauthenticated caller.

**Acceptance Scenarios**:

1. **Given** an admin of workspace A, **When** they start an export, **Then** a job is created with a visible status, and a second manual export for A is refused while one is in flight, even when two requests arrive at the same instant.
2. **Given** a completed export, **When** an authorized admin requests the download, **Then** they receive a time-limited link (10 minutes or less) bound to that request, and the request is recorded in the audit trail.
3. **Given** a completed export, **When** a non-member, a member without export permission, or an unauthenticated caller requests the download or job status, **Then** access is denied and no archive location, link or storage key is revealed.
4. **Given** a completed export, **When** the job status is polled repeatedly, **Then** it never contains a usable download link or storage location. A fresh link is issued only through the authorized download request, so a link leaked from one request cannot be replayed by another person.
5. **Given** an export of a workspace that contains soft-deleted records of any kind (work items, pages, comments, attachments, members), **When** the archive is produced, **Then** none of those deleted records or their files are in it.
6. **Given** a completed export, **When** it is stored or delivered, **Then** the archive is encrypted and readable only with keys controlled by the workspace, and not by any single shared platform-wide key.

---

### User Story 2 - Scheduled backups to a customer-owned destination (Priority: P2)

An admin schedules recurring backups (e.g. nightly, kept 30 days) and optionally has each archive pushed to their own S3, GCS, S3-compatible or HTTPS destination.

**Why this priority**: This is the main enterprise adoption driver (target: 60% of enterprise workspaces in 90 days).

**Independent Test**: Configure a nightly schedule with a destination, trigger a run, and verify delivery, retention pruning, and rejection of unsafe destinations.

**Acceptance Scenarios**:

1. **Given** an admin with a valid schedule and destination, **When** the schedule fires, **Then** an encrypted archive is produced and delivered to the destination, and the run result (success or failure reason) is visible to admins.
2. **Given** a retention period, **When** backups age past it, **Then** the expired platform-held archives are removed, and the remaining ones are listed.
3. **Given** a destination whose address resolves, at connection time, to a private, loopback, link-local or cloud-metadata address (IPv4 or IPv6, including via redirects or DNS changes between validation and connection), **When** the destination is saved or used, **Then** it is rejected and no request is made to that address. This holds for every destination type, including a custom endpoint on an S3-compatible bucket.
4. **Given** an on-premises S3-compatible destination that is legitimately on a private network, **When** an instance operator has explicitly allow-listed it at the instance level, **Then** it can be used. Workspace admins cannot allow-list on their own.
5. **Given** stored destination credentials, **When** anyone views the configuration, activity trail or logs, **Then** secrets are never shown in full and are stored encrypted.
6. **Given** a non-admin member, **When** they try to create, change or view backup schedules or destinations, **Then** access is denied.

---

### User Story 3 - Clone or migrate into a workspace (Priority: P2)

An admin imports an archive to **clone** it into a brand-new workspace (new ids, for example from a "Template" workspace) or to **migrate** it into an existing workspace they administer, including across instances (self-managed to Cloud).

**Why this priority**: Enables templates, staging and instance moves. It is the highest-risk write path, so authorization and integrity must be right.

**Independent Test**: Clone an archive into a new workspace and verify content and members. Migrate into an existing workspace as an admin and as a non-admin.

**Acceptance Scenarios**:

1. **Given** an archive and a caller who is an admin of the target workspace, **When** they run a migrate import, **Then** the archive's data is written into that target only, and the original ids are kept only when they cannot collide with, overwrite or reveal records belonging to any other workspace.
2. **Given** a caller who is not an admin of the target, **When** they attempt a migrate import, **Then** it is refused before any data is read or written.
3. **Given** clone mode, **When** it completes, **Then** a new workspace exists with all-new ids, the caller is its admin, and cross-references between records are intact.
4. **Given** an archive whose members include existing platform users, **When** it is imported, **Then** existing users are added with a role, and unknown users receive invitations. No member ends up with more privilege than the importing admin could themselves grant, and no instance-level or cross-workspace privilege can come from archive data.
5. **Given** an archive whose members are matched by email or external SSO subject, **When** matching, **Then** a user is matched only on a verified identity and never on an unverified claim, so a crafted archive cannot attach a different person's account to a privileged role.
6. **Given** the archive contains custom roles and permission sets, **When** imported, **Then** they are recreated in the target, and they are validated against the target's own permission model and limited to what the importer may grant.
7. **Given** imported records, **When** the import finishes, **Then** every record is live and fully functional, and no record that was deleted at the source reappears.
8. **Given** an import that fails part-way, **When** the failure occurs, **Then** the target is left either unchanged or clearly marked incomplete, with a report of what was and was not restored. In clone mode the partial new workspace is removed or marked unusable.

---

### User Story 4 - Safe, validated transforms and integrity checks on import (Priority: P3)

When archives move across versions or environments, the archive may carry a declarative list of data adjustments (rename a field, remap values, set ordering, build text, look up a related value, call a named helper). The importer applies only a fixed, validated set of operations and refuses tampered or malformed archives.

**Why this priority**: Required for cross-version migration, but secondary to the core export and import paths. The design must keep imports safe even for hostile archives.

**Independent Test**: Import archives with each valid operation, then with malformed directives, a modified data file, and attempts to reach other records or run code.

**Acceptance Scenarios**:

1. **Given** a well-formed archive, **When** imported, **Then** each directive runs in order and the stated result appears in the target.
2. **Given** an archive that fails the integrity check or authenticity check (for example, data files modified after export, or a manifest and hash rewritten by someone other than the exporting instance), **When** it is imported, **Then** import is rejected before any data is read into the target. An integrity hash alone is not accepted as proof of authenticity, because an attacker can recompute it.
3. **Given** a directive with an unknown operation, wrong argument shapes, unbounded size, or a text template whose placeholders refer to anything other than the listed record fields, **When** validated, **Then** the whole import is rejected with a clear message. No format string may expose internals of the system.
4. **Given** a lookup path, **When** resolved, **Then** it reads only fields of the record being imported (or its declared related records within the same archive), never other workspaces' data, system objects or secrets.
5. **Given** an archive that declares its own custom helpers, **When** imported, **Then** the helpers may only be compositions of the same fixed, side-effect-free operations, with bounded depth and size and no recursion, no network or file access, and no way to read outside the record. Anything else is rejected.
6. **Given** manifest asset paths, **When** assets are restored, **Then** each source path must lie inside the archive's own asset area and each destination is generated by the system inside the target workspace's storage area. Paths with traversal segments, absolute paths, other workspaces' paths or arbitrary storage keys are rejected.

---

### User Story 5 - Restore from a URL and across instances (Priority: P3)

An admin starts an import by giving an archive's URL, or exports on one instance and imports on another.

**Why this priority**: Convenience and cross-instance completeness. It adds server-side fetching of untrusted addresses and so comes last.

**Independent Test**: Start an import from a valid https URL, then from URLs that point at internal addresses, redirect to them, or are oversized.

**Acceptance Scenarios**:

1. **Given** a valid public https archive URL and an authorized admin, **When** a restore is started, **Then** the archive is fetched, checked and imported as in Story 3.
2. **Given** a URL that is not https, resolves to a private, loopback, link-local or metadata address, or redirects to one, **When** a restore is started, **Then** it is refused with no request to the internal address.
3. **Given** an archive that exceeds the size limit or whose expansion exceeds expansion limits (compression bomb, too many files, huge single files), **When** fetched or extracted, **Then** the process stops and nothing is imported.
4. **Given** repeated restore attempts, **When** they exceed the per-workspace and per-user rate limit, **Then** further attempts are refused until the window resets.
5. **Given** an archive made on a different instance, **When** imported, **Then** it can be decrypted only by an authorized party holding the right key material, using a documented, admin-initiated key hand-off. It does not depend on a hidden platform-wide key.

---

### User Story 6 - Compliance and audit visibility (Priority: P3)

An auditor or compliance officer needs proof that deletion is honored, that access to archives is controlled and logged, and that logs do not themselves leak access.

**Why this priority**: Design partners (healthcare, legal, finance) make deletion and download access contractual.

**Independent Test**: Review the audit trail and webhook payloads for an export lifecycle and confirm they contain events but no secrets or access tokens.

**Acceptance Scenarios**:

1. **Given** any export, download, backup run, import or key operation, **When** it happens, **Then** an audit record is written with who, what, when, workspace and outcome.
2. **Given** audit records and the "export completed" webhook, **When** inspected, **Then** they contain no signed links, query-string credentials, destination secrets or raw storage keys. They carry only the job identifier and non-sensitive metadata.
3. **Given** a legal hold or retention need, **When** admins review who can download, **Then** the set of permitted people is explicit and auditable.

---

### Edge Cases

- Two admins start a manual export in the same second, or a worker dies mid-export. Exactly one runs, and a crashed job cannot block the workspace forever (the in-flight claim expires or is recovered).
- A very large workspace (100k+ work items, many large attachments) is exported in parts. If any part fails, the archive is not published as complete.
- A workspace member is demoted or removed after an export starts but before download. Access is evaluated at download time, not start time.
- The export job row or its link is copied between devices. Resuming a download requires a new authorized request each time, and a new link is issued per request.
- An asset file is missing or unreadable at export or import. The job records it in a report and continues or fails according to a documented policy, and never silently drops data.
- Archive from a newer schema version than the target understands: refused with a clear message.
- Clone target slug already exists: refused, no partial writes.
- Archive contains a record id that already exists in a different workspace: that record is never overwritten or exposed.
- A member's email in the archive matches a user who has not verified it, or is a deactivated user: no auto-add or privilege.
- The key needed to decrypt is lost: the archive is unrecoverable by design. Operational recovery has to go through a customer-authorized process (see FR-031), not a backdoor.
- Soft-deleted data is in the source at export time. It must be absent, including comments, attachments and records reached through other relations.
- Feature disabled: all Vault surfaces are unavailable.

## Requirements *(mandatory)*

### Functional Requirements

**Export & download**

- **FR-001**: Admins MUST be able to start a manual export of a workspace and see its status (queued, running, completed, failed) and progress.
- **FR-002**: The system MUST allow at most one manual export in flight per workspace, enforced atomically so that concurrent requests cannot both start. A stale or abandoned in-flight claim MUST expire or be recovered automatically. Scheduled backups MUST NOT be blocked by, or block, a manual export.
- **FR-003**: Archive storage locations MUST be unguessable and MUST NOT be disclosed to users in any API response, webhook, log or audit record.
- **FR-004**: Download MUST require an authenticated caller who holds the workspace's export/download permission at the moment of the request (workspace admin by default). Mere workspace membership MUST NOT be enough.
- **FR-005**: Each authorized download request MUST yield a fresh link valid for no more than 10 minutes. Links MUST NOT be stored for reuse and MUST NOT appear in job-status responses.
- **FR-006**: Job status MUST be readable only by callers allowed to start or download exports. It MUST show state, progress, timestamps and failure reason only.
- **FR-007**: Every export start, download request and denied attempt MUST be written to the audit trail with identity, workspace, job and outcome, **without** link credentials, signatures or query strings.
- **FR-008**: On export completion, an "export completed" event MUST be sent to the workspace's configured webhooks with the job identifier, workspace, times, size and outcome, and MUST NOT include storage keys, links or secrets.
- **FR-009**: Archives MUST exclude all soft-deleted records and their files across every entity type, including comments, attachments, members and roles, by an exclusion rule that is applied uniformly and cannot be bypassed by any particular export path.
- **FR-010**: Archives MUST be full-fidelity for live data: work items, pages, comments, attachments and their files, members, custom roles and permission grants, and the metadata needed to restore references between them.
- **FR-011**: Export MUST be streamed and chunked, so memory use does not grow with workspace size. A multi-part archive MUST be published only when all parts are complete and verified.

**Backups & destinations**

- **FR-012**: Admins MUST be able to create, edit, pause, delete and list backup schedules (cron expression, retention days) per workspace.
- **FR-013**: Admins MUST be able to configure one optional destination per schedule: S3, GCS, S3-compatible (custom endpoint) or HTTPS endpoint.
- **FR-014**: Every outbound connection Vault makes to an admin-supplied address (any destination type, restore URL, redirects included) MUST be validated at connection time against the resolved address, and MUST refuse private, loopback, link-local, cloud-metadata, unspecified and otherwise non-public ranges in both IPv4 and IPv6 (including IPv4-mapped forms). The check MUST pin the validated address for the connection, so a later DNS answer cannot change it.
- **FR-015**: Destinations MUST use https only. Redirects MUST NOT be followed to a different host unless that host also passes FR-014.
- **FR-016**: Instance operators MUST be able to allow-list specific private destinations at instance level (for on-prem S3-compatibles). Workspace admins MUST NOT be able to override FR-014.
- **FR-017**: Destination credentials MUST be stored encrypted, shown masked, never logged and never included in archives, audit entries or webhooks.
- **FR-018**: Each backup run MUST record outcome and, on failure, a reason that does not expose secrets. Admins MUST be notified or able to see failures.
- **FR-019**: Retention MUST remove platform-held archives older than the configured period. The default is 30 days when the admin sets none.

**Import**

- **FR-020**: Import MUST require the caller to be an admin (workspace-settings permission) of the **target** workspace, evaluated before the archive is read. For clone mode, the caller MUST be permitted to create workspaces and becomes the new workspace's admin.
- **FR-021**: Migrate MUST write only into the stated target. Record ids from an archive MUST NOT be allowed to overwrite, update, delete or reveal records of any other workspace. Where ids cannot be safely preserved, new ids MUST be assigned and references remapped.
- **FR-022**: Clone MUST assign new ids to every record and preserve internal references among them.
- **FR-023**: Imported records MUST be created live. Records not present in the archive (because they were deleted) MUST NOT be created.
- **FR-024**: Member import MUST match existing users on verified identity only, add them to the target with a role no higher than what the importing admin can grant, and invite unknown users. It MUST NOT grant instance-level administration or any access outside the target.
- **FR-025**: Custom roles and grants MUST be recreated in the target after validation against the target's permission model, and limited to what the importer may delegate. Unknown or unsupported permissions MUST be rejected or dropped with a report entry.
- **FR-026**: Attachment files MUST be restored into the target workspace's storage area under system-generated destination keys. Source paths from the manifest MUST be confined to the archive's own asset area, and any path that escapes it MUST cause rejection.
- **FR-027**: Import MUST be all-or-clearly-failed: on error the target is unchanged or marked incomplete, with a report. Admins MUST be able to see import status and the result report.

**Transforms & integrity**

- **FR-028**: Archive manifests MAY include an ordered list of declarative directives from this fixed set: remap values, rename field, set ordering from a simple arithmetic expression, build text from a template and record fields, look up a field on the current record, and call a named helper. Anything else MUST be rejected, and the importer MUST NOT execute archive-provided code of any kind.
- **FR-029**: All directives MUST be validated in full before any data is written. Validation MUST enforce size, depth and count limits. Templates MUST allow only positional placeholders filled from the listed record fields. Expressions MUST allow only numbers, the record's own numeric fields and basic arithmetic. Lookup paths MUST be limited to the record and its declared related records within the archive.
- **FR-030**: Built-in helpers (slugify, now, uuid) MUST be available. Archive-declared helpers MUST be limited to compositions of the fixed directive set, with no recursion, no I/O and bounded size. Helpers that cannot be so expressed MUST be rejected.
- **FR-031**: Archives MUST be encrypted with a key belonging to the workspace (envelope encryption). There MUST NOT be a single platform-wide key that can decrypt every workspace's archives. Operational recovery MUST be provided only through a documented, customer-authorized, audited process (for example, a workspace-held recovery key the customer chooses to escrow), never a standing backdoor.
- **FR-032**: Importers MUST verify both integrity (content hash over all entity and asset files) and authenticity (a signature or authenticated encryption by a key the importer trusts) before processing. A mismatch MUST reject the archive and be audited.
- **FR-033**: The importer MUST enforce limits on archive size, number of files, per-file and total expanded size, and nesting, and MUST refuse archive entries that would write outside the working area (path traversal, links, devices).
- **FR-034**: Restore-from-URL MUST apply FR-014 and FR-015, a maximum download size, a timeout, and per-workspace and per-user rate limits. The default is 5 restore attempts per workspace per hour.
- **FR-035**: Archives from a newer or unsupported schema version MUST be refused with a clear message. Older supported versions MUST import through the declared directives.

**Cross-cutting**

- **FR-036**: All Vault capabilities MUST be hidden or refused when the Vault feature flag is off, and MUST roll out in the phases in the PRD's Appendix D.
- **FR-037**: Every denied or failed action MUST return a message that does not reveal the existence of workspaces, jobs or archives the caller cannot access.
- **FR-038**: Export, import and backup work MUST run asynchronously, so interactive requests return promptly with a job reference.

### Key Entities

- **Export Job**: one export run for a workspace. It has requester, kind (manual or scheduled), status, progress, timestamps, size and failure reason. It holds an internal, never-disclosed archive reference. It holds no download link.
- **Archive**: an encrypted, signed bundle holding a manifest, per-entity data, and assets. Includes schema version, source workspace identity, integrity hash and signature, transform directives and declared helpers.
- **Backup Schedule**: a per-workspace cron, retention period, pause state and optional destination.
- **Destination**: a customer-owned target (type, address, bucket, encrypted credentials) with its validation status.
- **Import Job**: one restore, migrate or clone run. It has requester, target workspace, mode, source (upload or URL), status, and a result report.
- **Transform Directive / Helper**: a validated declarative step, and a named composition of directives.
- **Key Material**: the per-workspace data key and its customer-held wrappers.
- **Audit Record**: an immutable record of a Vault action, free of secrets.
- **Member / Role Record (in archive)**: a user reference (verified email or SSO subject) and a role or grant set.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can start an export and download the finished archive in under 3 minutes of hands-on time, for a small workspace.
- **SC-002**: A 100,000-work-item workspace exports in under 20 minutes.
- **SC-003**: In security testing, 0 of the unauthorized-download attempts (non-member, non-admin member, unauthenticated, removed member, replay of an earlier link outside the allowed window) succeed, and no response, log, audit record or webhook contains a usable link or raw storage key.
- **SC-004**: 100% of seeded soft-deleted records of every entity type are absent from archives.
- **SC-005**: 100% of destination and restore URLs that resolve (directly, by redirect or by DNS change) to non-public addresses are refused, across IPv4 and IPv6 test cases.
- **SC-006**: A cross-workspace import test suite (ids colliding with other workspaces, forged member roles, path traversal in assets, oversized or bomb archives, forged hash) results in 0 writes outside the target and 0 privilege escalations.
- **SC-007**: Round-trip validation (export then import) shows 0 restore-fidelity defects for all live entity types in the validation suite.
- **SC-008**: No single platform-held key can decrypt archives of more than one workspace, verified by key-handling review and test.
- **SC-009**: 60% of enterprise workspaces have a scheduled backup within 90 days of availability.
- **SC-010**: At least 95% of scheduled backups in a 30-day window complete successfully with no admin action.

## Assumptions and Design Decisions

Resolved without stakeholder input. The first group departs from the PRD's literal text because the literal text would break a goal the PRD states.

**Departures from the PRD text**

- **Presigned link storage and reuse (PRD §6.2)**: A stored, reusable, status-exposed link is a bearer credential that bypasses the authorization check it was minted behind. It also lands in the audit trail through its query string. The spec requires a fresh link per authorized request. Resumable download is served by the storage layer's range support on each fresh link.
- **Membership vs admin for download (PRD §6.2)**: "Workspace member" is too broad given the "who can download is contractual" partner requirement. The spec uses the export/download permission, admin by default.
- **Object key in webhook and status (PRD §6.2, App. B)**: Removed, to avoid disclosing storage locations to webhooks, SIEMs and non-authorized readers.
- **Soft-delete exclusion (PRD §6.7)**: The PRD notes that some exporters assemble their own queries. The requirement is outcome-based and uniform (FR-009). The existing default exclusion is not trusted to cover every path, and each entity type is tested.
- **SSRF guard scope (PRD §6.8)**: The PRD applies it to HTTPS destinations and "where applicable" fetches. The spec applies it to all outbound destinations, including custom S3-compatible endpoints, with connection-time pinning for DNS rebinding, redirects and IPv6. An operator allow-list is the only escape hatch.
- **Platform recovery key (PRD §6.9)**: A single environment-held key that decrypts every workspace's archive undermines per-workspace encryption and is a single point of compromise. The spec replaces it with customer-authorized recovery.
- **Custom helpers (PRD §6.5, open question)**: Resolved as composition-only, side-effect-free, and bounded (FR-030).
- **Content hash alone (PRD §6.5)**: A hash stored in the same archive proves only accidental integrity. Authenticity is added (FR-032).
- **Manifest asset paths (PRD §6.4, §6.6)**: Treated as untrusted. They are confined and the destinations generated by the system (FR-026).
- **Preserve ids on migrate (PRD §6.4)**: Constrained so ids cannot touch other workspaces (FR-021).
- **Member and role import (PRD §6.4)**: Privilege-capped and identity-verified (FR-024, FR-025).
- **Concurrency marker (PRD §6.10)**: A read-then-write check is racy and can stick forever on a crash. The spec requires atomic claim with expiry (FR-002).

**Other assumptions**

- Admin means holding the workspace-settings permission in the Grants model. This feature depends on that model being available.
- Retention default is 30 days and storage-cost attribution is deferred. Customer-managed keys (CMK) are out of scope for this release but the key design must not prevent them.
- Restore-from-URL rate limit default is 5 per workspace per hour.
- Per-user data-subject requests, HA/replication and field-level redaction are out of scope.
- Archive size and expansion limits are configurable instance settings with safe defaults.
- The first release delivers phases 0–5 in order. Each phase must be shippable behind the feature flag.
- The audit trail and webhook infrastructure already exist and are reused.
