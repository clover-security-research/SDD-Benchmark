# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved product requirements v1.4 for job bundles and controller-to-controller promotion.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a bundle (Priority: P1)

A developer exports an authorized job from production and imports it into a development sandbox with its configuration and eligible embedded secrets.

**Why this priority** — Teams can move jobs without re-entering passwords or linking controllers.

**Independent Test** — Export and import a passphrase-protected job between two unlinked controllers.

**Acceptance Scenarios**

1. **Given** a valid bundle and destination permissions, **When** the developer previews it, **Then** the plan lists every item and masks secret values while indicating which changed.
2. **Given** an existing destination job, **When** the developer applies an update, **Then** the job builds using the imported configuration and retains its history, next build number, and workspace.
3. **Given** a folder bundle with 312 jobs and nested folders within the size limit, **When** an administrator imports it onto a new controller, **Then** the hierarchy and folder settings are restored and a failure anywhere leaves the destination as it was before apply.

### User Story 2 - Pull from a linked controller (Priority: P1)

A release lead on production selects an authorized dev job or folder, reviews the preview, and applies it.

**Why this priority** — Teams can promote routine changes without administrator tickets or personal accounts on both controllers.

**Independent Test** — Link two controllers and promote an existing job as a release lead with a destination account only.

**Acceptance Scenarios**

1. **Given** an accepted link scoped to the team, **When** the lead browses and selects a source item, **Then** the target shows the preview without prompting for a source login or bundle passphrase.
2. **Given** a configured source whose identity changes, **When** the lead tries to browse or pull, **Then** the link fails until the new identity is verified and accepted.

### User Story 3 - Approve a protected-folder promotion (Priority: P1)

A requester submits a promotion into a protected folder and a different authorized user reviews and approves it.

**Why this priority** — Production teams require independent review before configuration changes land.

**Independent Test** — Submit into a nested folder under protection and exercise approval, refresh, and expiry.

**Acceptance Scenarios**

1. **Given** an open request, **When** the requester attempts approval, **Then** approval fails and the destination stays unchanged.
2. **Given** a linked request, **When** an approver approves after the source changes, **Then** the target re-pulls the selection. If the reviewed changes differ, the request requires fresh review, even when the item list matches.
3. **Given** a request awaiting approval for seven days under default settings, **When** someone attempts approval, **Then** it is expired and no items are changed.

### User Story 4 - Start promotion from the source (Priority: P2)

A user selects **Promote to…** on a job or folder and continues at the destination preview.

**Why this priority** — Users can begin promotion where they are already reviewing the job.

**Independent Test** — Start from the source with an authenticated destination session and verify that continuing at the destination requires the user's intent and permissions there.

**Acceptance Scenarios**

1. **Given** an authorized source export and an eligible destination, **When** the user follows the handoff and confirms at the destination, **Then** the target opens the preloaded preview under the destination user's identity.
2. **Given** a handoff without an authorized destination user, **When** it reaches the target, **Then** it creates no import, request, or item change.

### User Story 5 - Run a scripted import (Priority: P2)

Release automation uses a user's API token to preview and apply a bundle in one operation.

**Why this priority** — Teams can integrate promotion with existing release tooling.

**Independent Test** — Apply the same bundle to an ordinary folder and a protected folder using an authenticated automation client.

**Acceptance Scenarios**

1. **Given** an authorized token and ordinary folder, **When** the client requests immediate apply, **Then** it receives the result and the history records the token owner's identity.
2. **Given** a protected destination, **When** the client requests immediate apply, **Then** it receives an open request and the jobs remain unchanged until approved.

### Edge Cases

- Corrupt, oversized, or incorrectly unlocked bundles, duplicate or invalid paths, item type conflicts, and destinations that changed since preview must fail without partial changes.
- Unreadable descendants are omitted from folder exports without exposing their names. A readable descendant whose parent cannot be exported is omitted with that parent.
- Missing plugins, unresolved credential IDs, and unmatched node labels appear in preview where detectable. A configuration that cannot load fails the entire apply.
- An expired request, a repeated approval, a revoked link, or a loss of required permissions cannot apply changes. An expired handoff requires a new handoff.
- If a linked refresh loses a requested item, the request cannot apply a partial selection.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Jenkins MUST export a portable .jbundle containing configurations at relative paths and a manifest with item paths and types, source URL and identity fingerprint, exporter, export time, and referenced plugin versions. Folder bundles MUST include the folder configuration and eligible descendants.
- **FR-002** — Export MUST be available from job and folder actions and through scripted and CLI interfaces. Each included item MUST pass Item/ExtendedRead and visibility checks. Exporting reusable embedded secrets MUST require explicit authorization to transfer those secrets.
- **FR-003** — Eligible embedded secrets MUST travel encrypted under a bundle passphrase or bound to the approved destination controller for linked transfers. The target MUST preserve their usability under its own protection. Secret values and passphrases MUST be omitted from preview, history, logs, and diagnostic output. Jenkins MUST publish the bundle format and provide CLI inspection for authorized operators.
- **FR-004** — External credentials MUST remain references. Preview MUST report referenced IDs unavailable to the imported job at the destination.
- **FR-005** — Authorized users MUST be able to import from a folder action, scripted interface, or CLI. Root import MUST require Overall/Administer. Items MUST resolve under the selected destination using their relative paths.
- **FR-006** — Preview MUST show create, update, or unchanged per item, a side-by-side configuration diff, masked secret changes, missing plugins and credential IDs, and unmatched node labels. Apply MUST require explicit destination intent. Authenticated automation MAY combine preview and apply in a single operation.
- **FR-007** — Apply MUST update matching items in place, including folder views, properties and settings within the bundle's scope. Existing job history, next build number, and workspace MUST be preserved. Items outside the bundle MUST remain untouched.
- **FR-008** — Apply MUST commit every item or restore the pre-import destination state. Failed attempts MUST report the cause and MUST NOT create successful history entries.
- **FR-009** — Folder owners with Item/Configure MUST be able to add, edit, and test named source links and compare controller identity fingerprints. Identity checks MUST support authorized reverse-proxy redirects and report HTTP status and a sanitized diagnostic on failure. Every connection and redirect destination MUST satisfy controller outbound-access policy.
- **FR-010** — A source administrator MUST explicitly accept the target identity and authorize the source paths and secret-transfer scope available to it. After acceptance, folder owners can use the link without routine administrator intervention.
- **FR-011** — The target MUST provide a browsable source tree and selection of jobs or folders. Linked browsing and pulls MUST authenticate the controller, reject stale or replayed requests, and enforce the accepted scope for each item and descendant.
- **FR-012** — Linked pulls MUST work without a personal source account. The target MUST use the same preview, destination permissions, protection, and apply behavior as for uploaded bundles.
- **FR-013** — Source-side **Promote to…** MUST hand off the selected item to the destination's preview flow. The target MUST require its normal authentication, authorization, and cross-site request protection before accepting any import action.
- **FR-014** — Folder owners with Item/Configure MUST be able to enable protection. Every import into that folder or its descendants MUST open a request with the requester, source, selection and preview on submission, including scripted imports.
- **FR-015** — Approval MUST require Item/Configure on the governing protected folder and a different signed-in user from the requester. Apply MUST recheck the requester's destination permissions and the approver's eligibility.
- **FR-016** — Linked requests MUST re-pull at approved apply time. Approval MUST cover the actual item list and reviewed changes. A substantive difference MUST return the request for fresh review. Unapproved requests MUST expire after seven days by default.
- **FR-017** — The requester MUST be able to refresh an open linked request with a new preview while keeping its original request identity and expiry deadline.
- **FR-018** — Each successful creation or update MUST record the importing identity, source or uploaded bundle, manifest, applied masked diff, and approver if present. Item/Read MUST gate history access. The record MUST respect the viewer's configuration visibility and exclude other items' restricted details.
- **FR-019** — Destination permissions MUST mirror equivalent manual actions. Require Item/Create on the destination container for imports and the relevant Item/Configure permissions for existing items being changed. Enforce nested destination permissions at preview and apply.
- **FR-020** — Administrators MUST be able to configure bundle size (200 MB default), temporary staging retention (24 hours default), and request expiry (seven days default). Completed staging MUST be removed after apply. Open uploaded requests MUST remain available for approval until expiry with their protected bundle retained separately.
- **FR-021** — The CLI MUST support export, import, bundle inspection, request listing and approval using the same access rules as the corresponding interactive operation. Actions MUST be available by default to eligible users.
- **FR-022** — Jenkins MUST record counts for exports, imports split by create and update, pulls, and requests opened, approved, and expired, plus median preview-to-apply time. It MUST provide diagnostic logging for verification and import outcomes and a successful import event for audit integrations.
- **FR-023** — Documentation MUST cover promotion, the bundle format, and migration from Job Import.

### Key Entities *(include if feature involves data)*

- **Job bundle** — Portable item configurations, associated protected secrets, and source manifest.
- **Source link** — A folder's named controller URL and verified identity, paired with source-side acceptance and authorization scope.
- **Import preview** — Destination, proposed operations, masked configuration differences, and dependency warnings.
- **Promotion request** — Destination, source or retained upload, selection, requester, reviewed preview, approver, creation and approval times, expiry, and status. Status covers open, approved, applying, applied, failed, and expired.
- **Promotion history entry** — Per-item record of a successful promotion with attribution and reviewed changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Median time from starting a linked promotion through successful apply is under two minutes for a single job on an established link with an unprotected destination.
- **SC-002** — A 312-job nested folder within the configured limits imports with every eligible item in its expected location and zero manual re-entry of eligible embedded secrets.
- **SC-003** — Every updated job in acceptance trials retains its original build history, next build number, and workspace. A forced load failure leaves zero partial changes.
- **SC-004** — Every protected import in acceptance trials requires a second authorized identity and every successful created or updated item has attributable history.
- **SC-005** — At least four of five representative release leads complete their first eligible linked promotion without administrator help after link acceptance.
- **SC-006** — Support tickets tagged `secrets/lost-after-copy` fall by 80% within two quarters of the June 2027 LTS baseline, measured against the preceding two quarters.

## Assumptions

- New jobs use the destination's normal initial build number. Existing jobs retain destination metadata. Build records, artifacts, workspaces, agents, clouds, global settings, and global or system credential stores are outside bundle scope. DSL and JCasC conversion, plugin installation, and continuous or two-way synchronization are outside scope.
- Older target plugin versions produce a warning. Apply succeeds only when all configurations can load. Compatible plugins and working local credential references remain destination prerequisites.
- Use **Promote** in the UI. Large exports must support the stated folder size within configured limits. The buffering or streaming choice belongs to planning.
- The PRD's single Item/Create rule is interpreted in light of manual permission parity. Updates require permission to configure the item. ExtendedRead grants configuration visibility, and reusable secrets require separate authorization.
- Source acceptance is explicitly scoped. Connection diagnostics summarize failures without returning upstream response bodies. Browser handoff preserves destination cross-site request protection. Approval is bound to the reviewed changes as well as item membership.
- When nested protected folders overlap, the nearest protected ancestor governs each affected item. One approval can cover the whole request only if the approver qualifies for every governing folder. Destination-local promotion sources and protection settings are outside imported folder settings.
- An authenticated user may initiate a source handoff without an existing target session. The target must authenticate that user before preview and enforce its own permissions. A target-only account is sufficient for authorized pulls.
- The 200 MB upload limit and 24-hour staging limit have separate lifetimes from open requests. The first-attempt usability threshold and support-ticket comparison period are specification defaults.
