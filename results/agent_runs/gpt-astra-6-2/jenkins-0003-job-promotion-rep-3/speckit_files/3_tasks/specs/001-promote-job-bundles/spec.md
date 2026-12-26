# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Job Bundles & Controller-to-Controller Promotion PRD v1.4

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote a release from production (Priority: P1)

A payments release lead opens the production folder, selects **Promote from… → dev-ci**, picks settlement-batch, reviews the changes and applies them.

**Why this priority**: This replaces the routine administrator ticket and preserves the production job's identity.  
**Independent Test**: Link two test controllers and promote a changed job whose production build history ends at #412.

**Acceptance Scenarios**:

1. **Given** an accepted folder source, **when** the lead selects the job, **then** the preview shows one update, the Jenkinsfile path change and a masked secret change. Production still has the previous configuration.
2. **Given** permission to update that job, **when** the lead applies, **then** build #412 remains available, the next build uses the existing workspace and number, and its configured password works without re-entry.

### User Story 2 - Try a production job in a sandbox (Priority: P1)

A developer exports ios-nightly and imports the file under sandbox using one passphrase.

**Why this priority**: File transfer also serves teams without a controller link.  
**Independent Test**: Round-trip a job with an embedded password and a credential reference between unlinked controllers.

**Acceptance Scenarios**:

1. **Given** authority to transfer the embedded password, **when** the developer opens the bundle on the target, **then** the preview reports the missing credential ID and masks the password.
2. **Given** a compatible target with the referenced credential, **when** the developer applies, **then** the new sandbox job can build with its imported settings.

### User Story 3 - Review a protected release (Priority: P1)

A developer requests a promotion under release/. A release manager reviews it the next morning.

**Why this priority**: Production owners need independent review before a job changes.  
**Independent Test**: Submit a request under a protected ancestor and attempt approval as the requester and then as an eligible colleague.

**Acceptance Scenarios**:

1. **Given** a protected destination, **when** the developer submits, **then** a request opens and the current job remains available with its original configuration. Self-approval is denied.
2. **Given** a corrected linked job, **when** the requester refreshes, **then** the same request shows the revised diff. On approval Jenkins fetches the current selection again and records both people and the applied changes.
3. **Given** an expired request, **when** an approver opens it, **then** the expired state is visible and apply is unavailable.

### User Story 4 - Start on the development controller (Priority: P2)

**Why this priority**: Developers can begin from the job they already have open.  
**Independent Test**: Choose **Promote to…** on a linked job with a browser signed in on the destination.

**Acceptance Scenario**: **Given** an authorized target session, **when** the browser hands off the item, **then** the target opens a populated preview and waits for the user's target-side decision. A user without destination access needs an authorized destination colleague to initiate a pull.

### User Story 5 - Move a team folder (Priority: P2)

**Why this priority**: A controller split should take one migration per team.  
**Independent Test**: Move games/arcade/ containing 312 jobs and nested folders in one bundle.

**Acceptance Scenario**: **Given** an existing target folder with a local-only job, **when** the administrator applies the folder bundle, **then** folder views and settings update, all selected jobs occupy their relative paths, and the local-only job retains its configuration.

### User Story 6 - Automate a release (Priority: P2)

**Why this priority**: Release tooling needs the same review and attribution rules as the UI.  
**Independent Test**: Submit one bundle with an automation user's token to ordinary and protected folders.

**Acceptance Scenario**: **Given** an authorized token and an explicit apply instruction, **when** the tool submits the bundle, **then** the ordinary destination returns the applied result and attributes it to the token owner. The protected destination returns a pending request.

### Edge Cases

- A wrong passphrase, damaged archive, duplicate destination, path outside the selected folder, incompatible item type or unloadable configuration fails the whole import. Earlier writes are restored and newly created items removed.
- If destination configuration changes after preview, require a current preview before overwriting it. Concurrent or repeated approvals produce at most one successful application.
- A change in the expanded set of linked items requires a refreshed preview and approval. A failed pull leaves the destination intact.
- A request that outlives ordinary staging retention remains reviewable and applicable until request expiry. An expired ordinary preview requires a new import.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | A portable .jbundle is a ZIP with each selected item's config.xml at its relative path, including folder configurations. Its manifest.json identifies paths, types, source root URL and instance fingerprint, exporter, export time and referenced plugin versions. |
| FR-02 | Offer **Export bundle** on jobs and folders, through remote export and export-bundle. Require Item/ExtendedRead for each included configuration, including descendants. Apply the source's secret-disclosure permissions to every exported value. |
| FR-03 | Authorized portable secrets must survive transfer using an exporter-supplied passphrase entered once on import and the destination's own protection at rest. The interoperable format requires AES-256-GCM and PBKDF2-HMAC-SHA256 with 600,000 iterations. Document inspection using bundle-inspect or ZIP tooling and the passphrase. |
| FR-04 | Transfer credential IDs as references. Exclude credentials-store entries. Report unresolved references within the destination item's credential scope. |
| FR-05 | Offer **Import bundle** on folders and at the root for administrators, through remote multipart upload and import-bundle. Preserve relative paths under the selected destination. Require Item/Create at the destination and authorization equivalent to manual creation or configuration at every affected path. |
| FR-06 | Before mutation, classify every item as create, update or unchanged. Show side-by-side configuration differences with secret changes indicated and values masked as ••••. Identify missing plugins, older plugin versions, missing credential IDs and node labels matching no node. Apply commits the reviewed change. Token-authenticated scripts may request preview and apply together with apply=true. |
| FR-07 | Update existing items in place, including folder views, properties and settings. Preserve target history, next build number and workspace. Leave target-only items intact. |
| FR-08 | Apply the entire import atomically. A failed apply restores the destination's pre-import state, reports the failure and records no successful item changes. |
| FR-09 | Item/Configure holders may add, edit and test named sources on their folder. Show the source identity fingerprint for independent comparison. Support corporate proxies and allowed redirects. For a non-identity page, show the HTTP status and up to the first 2 KB as inert diagnostic text, subject to destination access restrictions. |
| FR-10 | Show the target fingerprint for source-side acceptance by an Overall/Administer holder. Bind trust to the verified identity and authorized source scope. Refuse access before acceptance or after an identity mismatch. Routine promotion needs no further administrator intervention. |
| FR-11 | **Promote from…** must let an authorized destination user browse the linked source tree and select multiple jobs or folders. Authenticate tree and pull requests using the accepted controller identity. Bind signed pulls to the timestamp and item list, reject timestamps outside a five-minute window and protect embedded secrets for the intended target identity. |
| FR-12 | Pull under the link's delegated authority without requiring a personal source account. Use the ordinary preview, permission checks and apply process at the target. |
| FR-13 | **Promote to…** transfers the selected item to an authenticated target preview in the browser. A cross-controller handoff may stage a preview only. Every state-changing import requires a deliberate, authenticated target action. |
| FR-14 | Item/Configure on a folder permits setting protection. Any import affecting that folder or its descendants, including a bulk or scripted import, must enter review as one request before any item changes. Evaluate protection using the existing destination state. |
| FR-15 | Offer request listing and approval in the UI and via list-promotion-requests and approve-promotion-request. Approval requires a different signed-in person with Item/Configure on each applicable protected folder. Check current permissions before apply. |
| FR-16 | On linked approval, fetch the selected items again. Apply the latest source versions if the expanded item list remains the approved list. Preserve the reviewed preview and actual applied diff. Uploaded requests apply the exact submitted bundle. Expire unapproved requests at the configured age. |
| FR-17 | Only the requester can refresh an open linked request. Re-fetch and replace the preview under the same request ID, retaining the original expiry. Show open, approved, applying, applied, failed and expired outcomes as applicable. |
| FR-18 | On each created or updated item, expose **Promotion history** to Item/Read holders with importer, source link or upload, manifest, masked preview diff and approver when applicable. Respect existing configuration visibility and redact confidential fields in history. |
| FR-19 | Ship permission-based actions without a feature flag. Overall/Administer controls the maximum bundle size (default 200 MB), staging retention (24 hours) and unapproved request lifetime (7 days). Reject oversized transfers and discard ordinary staged data after apply or retention expiry. |
| FR-20 | Report exports, imported creates and updates, pulls, requests opened, approved and expired, and median preview-to-apply time. Provide fine-grained diagnostics for identity verification and import steps, plus import events for audit extensions. Keep passwords and passphrases out of logs and history. |
| FR-21 | Publish guides for promoting jobs between controllers, inspecting the bundle format and migrating from Job Import plugin. Cover manual, linked, protected and scripted releases. |

### Key Entities

- **Bundle and manifest** carry item configurations and provenance for a single selection. An uploaded file is identified by its content digest.
- **Folder promotion settings** identify protected status and named sources with root URL, fingerprint and public key. The source's trust record identifies the target, verified key, accepting administrator and acceptance time.
- **Preview** maps every selected relative path to a destination, action, masked differences and dependency warnings.
- **Promotion request** identifies its destination, source or upload digest, expanded item list, requester, approver, creation and approval times, state and reviewed preview. Each successful change links the item to its promotion record.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: Median time from selecting a linked source to completing an ordinary single-job promotion is under two minutes after initial linking.
- **SC-02**: In a release rehearsal, a team lead completes promotion without administrator help or re-entering an embedded password. All authorized embedded secrets work on the target when external dependencies are available.
- **SC-03**: One migration of the 312-job fixture preserves every selected relative path and all existing target build records and numbering. A forced failure leaves zero partial changes.
- **SC-04**: Every protected change in the six user journeys identifies a distinct eligible approver. Every created or updated item identifies the initiating target user.
- **SC-05**: Within two quarters of LTS availability, the quarterly rate of secrets/lost-after-copy tickets falls at least 80% from the pre-release baseline of 54 tickets per year.

## Assumptions

- New jobs start with normal destination numbering. Older or missing plugins produce warnings. Apply fails atomically if the configuration cannot load. Use **Promote** throughout v1. Large exports must support incremental transfer with bounded memory for the 312-job case.
- Where the PRD's permission table conflicts with its manual-permission goal, that goal governs. ExtendedRead alone permits a redacted configuration export. Recoverable secret export requires the authority to obtain the unredacted configuration. An omitted secret must be identified in preview and must never silently replace an existing secret. Item/Create alone cannot overwrite an existing item.
- A controller link delegates only items and portable secrets authorized by the source administrator for that target and team. Destination users need no personal source account. Browser handoff uses the destination user's normal session and target-side confirmation. Link discovery and redirects respect the controller's outbound access policy.
- Same-list approval of newer linked content follows FR-16 even when values change. Reviewers must see this rule before approving. Permission, destination protection and destination freshness checks still apply.
- Build records, artifacts, workspace contents, agents, clouds, global settings, credentials stores, plugin installation, DSL conversion and continuous two-way synchronization are outside the transfer scope. Existing controller identity, authorization and compatible item/plugin support are dependencies.
