# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Detached checkout

**Created**: 2026-12-25

**Status**: Draft for planning

**Input**: Approved PRD v1.4, Job Bundles & Controller-to-Controller Promotion

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote a job from production (Priority: P1)

A release lead opens the payments folder on production, chooses **Promote from… → dev-ci**, selects settlement-batch, reviews the changes and applies them. This is the routine release that currently requires an administrator.

**Independent test and acceptance scenarios**

1. Given an active link and a target job whose last build is #412, when the lead previews a Jenkinsfile path change and a changed password, then one update row shows the path diff and one masked secret change. Leaving the preview has no effect.
2. When the lead applies, the next build is #413, earlier runs and the workspace remain accessible, and the build can use the new password.

### User Story 2 - Require a second reviewer (Priority: P1)

A release manager protects release/. The team can propose changes today and review them tomorrow without keeping a browser open. Independent review is a condition of production use.

**Independent test and acceptance scenarios**

1. Given a protected parent, when a developer submits a change to a child, then a pending request records the preview and the child stays unchanged. The requester cannot approve even if they also manage the folder.
2. Given an open request, when its requester refreshes it after a source fix, then the same request shows the revised diff. When another authorized reviewer approves, the result and both identities appear in history.

### User Story 3 - Try a job in a sandbox (Priority: P1)

A developer needs an offline copy of ios-nightly to test a change independently of a controller link.

**Independent test and acceptance scenarios**

1. Given authorization to transfer the job and its embedded secret, when the developer exports it and enters its passphrase once during sandbox import, then the preview identifies a create and the applied job can use that secret.
2. Given only configuration-reading access, when the developer exports, then they can inspect the readable configuration while restricted secret fields remain redacted. The preview identifies any values requiring authorized provisioning.

### User Story 4 - Start promotion on dev (Priority: P2)

A developer working on signalling/interlock-tests can reach the production preview without saving and uploading a file.

**Independent test and acceptance scenario**

1. Given a linked destination, when the developer selects **Promote to…**, then the target authenticates them or uses their existing target session and opens a preloaded preview. A separate deliberate target action is required to submit or apply it.

### User Story 5 - Move a team folder (Priority: P2)

An administrator moving games/arcade/ needs one review for all 312 jobs and their nested folders.

**Independent test and acceptance scenario**

1. Given a destination containing one matching job and a target-only sibling, when the administrator imports the folder, then each included path appears once, folder settings move with the jobs, the matching job keeps its history and the sibling remains intact.

### User Story 6 - Release from a script (Priority: P2)

Release tooling needs a repeatable operation attributable to its token owner.

**Independent test and acceptance scenario**

1. Given an authorized release token, when the tool submits a bundle with apply=true, then it receives the applied result for an ordinary folder or an open request for a protected folder. Both paths identify the token owner.

### Edge Cases

- An incorrect passphrase, damaged bundle, duplicate or escaping path, incompatible item type, or item that fails to load leaves the complete destination in its pre-import state.
- A withdrawn permission, changed target configuration or newly protected destination invalidates any affected apply decision. The user receives the reason and can obtain a fresh preview.
- A failed refresh leaves the last successful preview available with its timestamp. An unavailable linked source at apply time produces a failed request without applying the stored preview.
- Overlapping selections include each item once. An archive cannot change its destination’s promotion trust or weaken existing protection through imported folder settings.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Each .jbundle must be an inspectable ZIP with one config.xml per included job or folder at its relative path. Its manifest.json must identify item paths and types, source root URL and identity fingerprint, exporter, export time and referenced plugin versions.
- **FR-002** Provide **Export bundle** on job and folder side panels, by remote operation and via export-bundle. Require Item/ExtendedRead or equivalent on each included item. Omit inaccessible descendants and their names from the manifest.
- **FR-003** Preserve authorized embedded Jenkins Secret values across controllers. File bundles use the exporter’s passphrase and the documented AES-256-GCM and PBKDF2-HMAC-SHA256 profile with 600,000 iterations. On import, protect values with the destination controller’s key. Accept passphrases through confidential input. Document independent inspection and comparison, including bundle-inspect.
- **FR-004** Transfer credential references by ID only. Identify missing IDs without disclosing credential contents or credentials outside the caller’s visibility.
- **FR-005** Offer **Import bundle** on folders and at the root for Overall/Administer, through multipart upload and import-bundle. Preserve relative paths under the selected destination. Require Item/Create on the destination for import, create rights on each affected parent and Item/Configure for each existing item changed.
- **FR-006** Before mutation, show one create, update or unchanged row per item, with a side-by-side configuration diff, secret changes masked as ••••, missing plugins, older plugin versions, unresolved credential IDs and label expressions matching no node. Support a machine-readable preview and deliberate Apply, including preview-and-apply in one authenticated script call.
- **FR-007** Update matching jobs and folders in place including folder views, properties and settings. Preserve target history, next build number, workspace and items absent from the bundle. Unchanged items receive no configuration write.
- **FR-008** Apply the complete selection atomically. Failure restores previous configurations and removes partial creations. Concurrent applies must not overwrite intervening changes or roll back another user’s work.
- **FR-009** Under **Folder → Promotion → Sources**, Item/Configure permits naming, editing and testing a source URL. Retrieve its identity through supported proxies and permitted redirects, display its fingerprint for independent comparison and require confirmation before use. For an unexpected response, show HTTP status and up to 2 KB of sanitized diagnostic text. Enforce administrator network restrictions at every destination and redirect.
- **FR-010** Display the target fingerprint for acceptance by a source Overall/Administer user under **Trusted controllers**. Record acceptance and activate only the verified link. A changed identity requires renewed verification and acceptance.
- **FR-011** **Promote from…** must offer a browsable tree of authorized source items and accept multiple jobs or folders. Both browsing and transfer require authenticated controller requests bound to their operation and selection. Reject unknown identities, invalid signatures and timestamps outside five minutes. Linked transfers protect secrets for the accepted target identity without a passphrase.
- **FR-012** Use the controller link without requiring a personal source account. Limit browsing, selection and secret transfer to the scope granted by the source and delegated to the destination folder. Apply the same destination preview, permission and approval rules as for file uploads.
- **FR-013** **Promote to…** must hand off the selected item through the browser to a preview on the authenticated target. A cross-controller handoff cannot authorize a change. Require target-side confirmation with normal request-forgery protections for session-based submission or apply.
- **FR-014** Item/Configure on a folder permits marking it protected. Submission affecting that folder or its descendants must create a request for the entire selection, including scripted submissions and imports started above the folder.
- **FR-015** Only a different signed-in user with Item/Configure on every affected protected folder may approve. At apply, verify authority for every item change. Show denied, expired and failed outcomes without partial changes.
- **FR-016** Keep requests open until approved or expired. Approval moves a request through approved and applying to applied or failed. For linked requests, fetch current source content at apply. For the same item list, approval covers the refreshed content under the freshness assumption below. A changed list requires a new review. Uploaded requests apply the exact reviewed upload. Repeated approval must not apply twice.
- **FR-017** Allow only the requester to refresh an open linked request in place. Retain the preview seen at approval and distinguish it from the actual applied diff.
- **FR-018** Provide **Promotion history** to holders of Item/Read for each created or updated item. Record initiating user, source link or uploaded file identity, manifest, masked diff and approver when applicable. History must respect current item visibility and never disclose secret values.
- **FR-019** Provide remote export, import, linked tree and pull, approval and refresh operations, plus list-promotion-requests and approve-promotion-request alongside the bundle commands. UI, CLI and remote operations must enforce identical authorization, attribution and protection. API-token calls use the token owner’s identity.
- **FR-020** Ship permission-visible actions in the weekly without a feature flag. Under **Manage Jenkins → System → Promotion**, Overall/Administer can set maximum bundle size (default 200 MB), unused staging lifetime (24 hours) and open request lifetime (7 days). Reject oversized bundles, discard temporary data after apply or timeout, and retain open requests independently until disposition.
- **FR-021** Count exports, imported creations and updates, pulls, and requests opened, approved and expired. Report median preview-to-apply time, provide fine-level diagnostics for verification and import steps, and expose successful imports to audit extensions with secret values masked.
- **FR-022** Publish guides titled “Promoting jobs between controllers”, “Bundle format reference” and “Migrating from Job Import plugin”. Cover linking, preview, approval, automation, secret handling and the limits of migration.

### Key Entities *(include if feature involves data)*

- **Bundle and manifest** form the portable configuration snapshot and its inventory. An uploaded file is identified by its content digest.
- **Folder promotion settings** identify protected destinations and named sources with URL, verified identity and public key. A **trusted controller** records the accepted peer, scope, accepting administrator and acceptance time.
- **Promotion request** has a unique ID, destination, source, expanded item list, requester, state, creation and approval times, approver and review snapshot.
- **Preview and history entry** associate an item path with its proposed or actual change, warnings and masked diff. History links each applied change to its origin and actors.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Median time from selecting a linked job to completing an ordinary promotion is under two minutes after link setup, with no administrator intervention.
- **SC-002** Within two quarters of the June 2027 target LTS, the rate of secrets/lost-after-copy tickets falls at least 80% against the prior 12-month rate of 54 tickets per year, using equal-duration rates.
- **SC-003** In the sandbox and linked release scenarios, every authorized embedded secret works on the first target build without manual re-entry, given equivalent build dependencies.
- **SC-004** A team can move the 312-job fixture in one operation under the configured size limit. Every selected path is accounted for and every existing target job retains its prior runs, next number and workspace.
- **SC-005** In acceptance trials, every protected change has a distinct authorized approver, every applied change identifies the initiating user, and every failed atomic import leaves zero partial item changes.

## Assumptions

- Use **Promote** for the first weekly. Newly created jobs start with the target’s normal build numbering. Missing or older plugins produce warnings; a configuration that cannot load blocks the whole import. Large transfers support streaming so a 300-plus-job export need not fit in memory.
- Resolve permission conflicts in favor of G4 and G6. ExtendedRead permits redacted export. Transferring recoverable secrets requires authority to disclose those values, including at each descendant. Item/Create alone cannot replace an existing configuration. Redacted fields must preserve existing target secrets on update and be flagged as unresolved on create.
- A developer may propose changes with destination Item/Create. For a protected request, the approver must also hold the ordinary rights to apply each change. Controller acceptance delegates an explicit source scope once. A folder owner cannot enlarge that grant. A source-side user without a target account can initiate a handoff, but an authenticated target user must take responsibility there.
- FR-016 follows the PRD’s item-list freshness rule. Approval explicitly covers the latest configurations of those same expanded paths, including content edits since review. Display this scope to the reviewer. Changed paths, types, permissions or protection require renewed review.
- For open uploads, retain the protected request payload for the request lifetime independently of disposable staging. Request expiry runs from creation, including after a refresh.
- Dependencies are Jenkins item permissions, instance identities, network reachability through supported proxies, and installed item types on the target. A linked target authorized to receive secrets is trusted within its delegated scope.
- Scope covers one-way item configuration moves. Source build records, artifacts, workspaces, agents, clouds, global configuration, credential stores, plugin installation, DSL conversion and ongoing synchronization are excluded. The release targets are the 9 March 2027 weekly (2 March freeze) and June 2027 LTS.
