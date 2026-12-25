# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Detached checkout; feature directory `001-job-bundle-promotion`

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Job Bundles & Controller-to-Controller Promotion PRD v1.4

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote a release from production (Priority: P1)

A release lead opens the production payments folder, chooses **Promote from… → dev-ci**, selects settlement-batch and reviews what will change before applying it.

**Why this priority**: This replaces the administrator ticket for a routine release.

**Independent Test**: Start with linked controllers and a production job whose latest build is #412. Change its development configuration and one embedded secret.

**Acceptance Scenarios**:

1. **Given** the lead can update the production job, **when** they select it from the linked tree, **then** one update row shows the configuration difference and one masked secret change. Production still has its original configuration.
2. **Given** that preview, **when** the lead applies it, **then** the next build uses the promoted settings and secret, starts at the previously scheduled number and retains access to build #412 and the workspace.

### User Story 2 - Try a job in a sandbox (Priority: P1)

A developer exports a job, carries the file to another controller and imports it under sandbox.

**Why this priority**: File transfer serves teams without a persistent link.

**Independent Test**: Transfer a job containing a password parameter and a credential reference between two disconnected controllers.

**Acceptance Scenarios**:

1. **Given** authority to export the embedded secret, **when** the developer supplies the passphrase on import, **then** the preview identifies the new job and its missing credential reference, and applying preserves the usable password default.
2. **Given** configuration viewing rights alone, **when** the developer exports, **then** they receive the readable configuration with protected fields redacted and the omissions identified.

### User Story 3 - Review a protected release (Priority: P1)

A requester proposes a change to release/ and a second team member reviews it the next morning.

**Why this priority**: Production owners need an enforceable review before a change lands.

**Independent Test**: Submit a bundle to a nested production folder as one user and inspect the request as another.

**Acceptance Scenarios**:

1. **Given** a protected ancestor, **when** the requester chooses Apply, **then** an open request records the preview and production stays unchanged. The requester cannot approve it.
2. **Given** an eligible reviewer and an unexpired request, **when** they approve the current preview, **then** Jenkins applies the reviewed changes and records both people.
3. **Given** a linked job changed overnight, **when** approval triggers a fresh pull, **then** a changed preview requires fresh approval. The requester can also refresh the existing request before review.

### User Story 4 - Start on the development controller (Priority: P2)

**Promote to…** takes a developer directly from the source job to a destination preview.

**Why this priority**: Teams can begin a release where they edit the job.

**Independent Test**: Start on dev and open an accepted production destination in a browser.

**Acceptance Scenarios**:

1. **Given** a signed-in target user, **when** the handoff completes, **then** the selected item is loaded in the intended folder's preview. Applying requires an intentional action on production.
2. **Given** no target session, **when** the browser arrives, **then** the target requires sign-in before granting access. A target-side release lead can separately pull on behalf of a developer who lacks a production account.

### User Story 5 - Move a whole team folder (Priority: P2)

**Why this priority**: A controller split must preserve the hierarchy without hundreds of manual copies.

**Independent Test**: Export games/arcade with 312 jobs and nested folders, then import it under a new parent.

**Acceptance Scenarios**:

1. **Given** all items are exportable and within the size limit, **when** imported, **then** the folder itself, its settings and all nested items appear at their previewed paths.
2. **Given** one item fails to load during apply, **when** the operation ends, **then** existing configurations are restored and no new item from the operation remains.

### User Story 6 - Release from a script (Priority: P2)

**Why this priority**: Release tooling needs the same guarantees as the interactive workflow.

**Independent Test**: Submit the same bundle using a release identity's API token to protected and unprotected destinations.

**Acceptance Scenarios**:

1. **Given** an authorized token, **when** the script selects preview-and-apply, **then** the unprotected destination returns the applied result and the protected destination returns a pending request. Both name the token owner.
2. **Given** insufficient rights on one existing job, **when** the script submits the batch, **then** the whole operation is denied without disclosing that job's configuration.

### Edge Cases

- Reject malformed, tampered, oversized or incorrectly unlocked bundles, duplicate destinations, paths escaping the chosen folder and incompatible item types before committing changes.
- If the destination changes after preview, require a current preview before applying. Concurrent operations must never roll back another user's successful edit.
- A missing dependency produces a warning. A configuration that cannot load fails the entire apply.
- An expired request cannot be refreshed or approved. Repeating approval of an applied request cannot apply it twice.
- If source identity changes or a fresh pull fails, stop the linked operation and report the reason. A cached copy cannot stand in for the required fresh pull.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — A documented ZIP-format `.jbundle` must contain each selected item's relative config.xml, including folder configurations and eligible descendants. Its manifest.json must identify paths, types, source root URL and identity fingerprint, exporter, export time and referenced plugin versions.
- **FR-002** — Offer Export bundle on jobs and folders, through remote export and through export-bundle. Check Item/ExtendedRead on every included item and respect visibility throughout traversal. Preserve the same redaction users see when reading configurations.
- **FR-003** — Authorized portable secrets must survive a file round trip using a single import passphrase, or a linked transfer bound to the intended target's identity. The target must protect imported values as its own secrets. Document the interoperable passphrase profile (AES-256-GCM, PBKDF2-HMAC-SHA256, 600,000 iterations). Support inspection with bundle-inspect and independent archive tools. Keep passphrases out of URLs and logs.
- **FR-004** — Preserve credential IDs as references and identify unresolved IDs visible in the destination context. Exclude credential-store contents.
- **FR-005** — Offer Import bundle on folders and at root for administrators, through multipart remote import and import-bundle. Place items under the chosen destination using previewed relative paths. Require Item/Create on the destination and applicable parent for creates, and Item/Configure on every existing item to update. Recheck authority at apply.
- **FR-006** — Preview every item as create, update or unchanged with a side-by-side configuration diff. Mask secrets as •••• while identifying changes. List missing plugins, older target plugin versions, unresolved credential IDs and labels matching no node. A preview alone must leave items untouched. An authenticated script may request preview and apply in one call using apply=true.
- **FR-007** — Update existing jobs and folder settings in place. Preserve target history, next build number, workspace and unlisted items. Preserve existing protected values omitted from a redacted export and flag required missing values on create. Imported settings must respect separate authority for protection, controller links and other security-sensitive folder properties.
- **FR-008** — Apply the whole batch or restore the pre-import state, including removal of newly created items. Return a failure identifying the affected authorized item.
- **FR-009** — Folder owners with Item/Configure can add, edit and test named source URLs. Display the identity fingerprint for comparison. Support corporate proxies and redirects within permitted destinations, checking each hop. On failure show status and up to 2 KB of sanitized, non-sensitive diagnostic text for permitted endpoints.
- **FR-010** — Activate a link only after the source administrator with Overall/Administer accepts the verified target fingerprint and the scope shared with the destination folder. Record who accepted and when. Subsequent in-scope promotions require no administrator action.
- **FR-011** — Promote from… must browse the shared tree by path and type and pull selected jobs or folders. Authenticate tree and pull requests, bind them to their operation, scope and intended participants, and reject stale requests outside a five-minute window.
- **FR-012** — Pulls use the accepted controller identity and its delegated source scope, including explicit authority for secret transfer. Users need destination permissions and no personal source account. Use the same preview and apply rules as file imports.
- **FR-013** — Promote to… must hand the selected bundle to the linked target's preview in the browser. Authenticate the target user there and retain target-side request-forgery protections for all state-changing actions.
- **FR-014** — Item/Configure on a folder permits setting its protected status. Check protection on every affected path and ancestor, including when an import starts higher in the tree. Any protected change holds the entire batch for review.
- **FR-015** — Approval requires a different signed-in person with Item/Configure on every governing protected folder. Approval must identify the requester and reviewer and cannot grant missing import permissions.
- **FR-016** — Record open, approved, applying, applied, failed and expired states. Re-pull linked items immediately before apply. Compare item membership, configuration (including secret changes) and target impact to the approved preview. Changes require review again. Uploaded requests use the exact submitted bundle. Expire unapproved requests after the configured lifetime.
- **FR-017** — The requester may refresh an open linked request repeatedly under the same ID. Show the updated preview and retain its original expiry.
- **FR-018** — Item/Read grants access to Promotion history showing who imported, source link or uploaded file identity, manifest, redacted diff and approver if applicable. Limit detail to the reader's configuration and item visibility. Record history for each created or updated item and expose completed imports to audit extensions.
- **FR-019** — Support remote preview, import, pull, browse, refresh and approval, plus list-promotion-requests and approve-promotion-request alongside the bundle commands. Enforce the same authorization, approval and attribution across interfaces.
- **FR-020** — Overall/Administer controls maximum bundle size (default 200 MB), staging retention (24 hours) and request expiry (7 days). Delete ordinary staging after apply or retention expiry. Retain pending review material separately until the request resolves.
- **FR-021** — Report exports, imported creates and updates, pulls, requests opened, approved and expired, and median preview-to-apply time. Provide fine-grained promotion diagnostics for identity verification and import steps without revealing secrets.
- **FR-022** — Ship permission-filtered actions in the weekly release without a feature flag. Publish guides for promoting between controllers, inspecting the bundle format and migrating from Job Import.

### Key Entities

- **Bundle and manifest** — A portable selection of item configurations with origin, dependencies, item hierarchy and protected fields.
- **Folder promotion settings and trust record** — Destination folder, protection status, named sources, controller identities, permitted scope and source administrator's acceptance.
- **Preview** — Proposed destination paths, operations, masked differences and compatibility warnings for one transfer.
- **Promotion request** — Unique ID, destination, source link or uploaded file digest, selected items, requester, approver, lifecycle state, timestamps and reviewed preview.
- **Promotion history entry** — Item-specific record of a committed change, its participants and review evidence.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Median elapsed time from starting a single-job linked promotion to completed unprotected apply is under two minutes.
- **SC-002** — Within two quarters of the LTS release, the rate of secrets/lost-after-copy tickets falls at least 80% against the pre-release rate of 54 per year, comparing equal-duration periods.
- **SC-003** — In acceptance trials, all authorized embedded secrets work on the target without re-entry, and every updated job retains its pre-import builds, next number and workspace.
- **SC-004** — A folder owner can complete a subsequent in-scope promotion without an administrator ticket. A migration trial transfers all 312 jobs and their nested folder settings in one batch within the configured size limit.
- **SC-005** — Every applied protected change can be traced to a distinct requester and approver and the content reviewed. Failed batch trials leave zero partially applied items.

## Assumptions

- New jobs start with the target's normal initial build number. Older target plugins produce warnings, with apply conditional on successful loading. Use **Promote** as the action name. Stream large transfers so the 312-job case does not require keeping the entire archive in memory.
- Where detailed mechanics conflict with goals G2, G4, G5 or G6, preserve Jenkins authorization and deliberate review. ExtendedRead alone permits redacted export. Including recoverable secrets requires explicit authority to disclose those secrets to the recipient. A passphrase protects transport and does not confer that authority.
- Controller acceptance grants a bounded source subtree to a particular destination team. A folder owner cannot expand that grant by editing a link or importing folder settings. Identity discovery follows administrator-permitted network destinations and returns only safe diagnostics.
- Create rights permit creating items. Existing-item changes require the same authority as manual configuration. Requesters need those rights at apply even when a reviewer acts later. A cross-controller browser handoff carries preview intent only. Token-based direct apply represents the token owner's explicit destination action.
- Approval covers the reviewed change. A fresh pull with the same paths but different contents returns the request to review. A protection-policy change during review is evaluated before apply.
- Dependencies include compatible item types, reachable linked controllers with verifiable identities, and target-side plugins, credentials and nodes for operational builds. Bundles cover job and folder configurations only. Build records, artifacts, workspaces, agents, clouds, global settings, credential stores, plugin installation, DSL conversion and bidirectional synchronization are outside transfer scope.
- Release planning uses the PRD's 2 March 2027 code-freeze target, 9 March weekly target and June 2027 LTS target.
