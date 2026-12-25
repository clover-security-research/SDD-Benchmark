# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Job Bundles & Controller-to-Controller Promotion", v1.4 (approved for build). In one line: "Let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand."

**Terms**: The *source* is the controller an item comes from. The *target* is the controller it lands on. *By hand* means through the existing Jenkins UI, API or CLI, without this feature.

**Reading note**: Where the PRD's detailed requirements conflict with its own goals or with how Jenkins protects configuration today, this specification chooses one behaviour. Each such choice is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a job and import it with a preview (Priority: P1)

A user exports a job as a bundle file, protects its secrets with a passphrase, and imports the file into a folder on another controller. Before anything changes they see what will be created or updated. An existing job keeps its history.

**Why this priority**: Every other story builds on the bundle, the preview and the apply step. Alone, it already replaces manual copying and re-typing of secrets.

**Independent Test**: With two unlinked controllers, export a job containing a stored secret, import it into a folder where an older version of the job exists, apply, and run a build that uses the secret.

**Acceptance Scenarios**:

1. **Given** a user who can configure a job containing a stored secret, **When** they export it with a passphrase and import it on another controller with the same passphrase, **Then** the job is created there and builds without anyone re-typing the secret.
2. **Given** a job already exists at the same path and the importer can configure it, **When** they apply the import, **Then** its configuration is replaced and its build history, next build number and workspace are unchanged.
3. **Given** a user who can view a job's configuration but not configure it, **When** they export it, **Then** the bundle contains the configuration with every secret value left out, and the user is told which items had secrets withheld.
4. **Given** a user who may create items in a folder but may not configure an existing job there, **When** they import a bundle that would update that job, **Then** the preview marks the row as not permitted and nothing in the import can be applied.
5. **Given** a preview is displayed, **When** the user leaves without choosing Apply, **Then** no item on the target has changed.
6. **Given** an import of several items where one fails to load, **When** it is applied, **Then** every item is back in its pre-import state and the user sees which item failed and why.
7. **Given** a wrong passphrase or an altered bundle, **When** the user tries to preview it, **Then** the import is refused and nothing changes.

---

### User Story 2 - Link a source controller to a folder (Priority: P1)

A folder owner on the target adds a source controller to their folder. The source's administrator accepts the link once and chooses what it may read.

**Why this priority**: It is required for one-step promotion, and it sets the boundary for what one controller can read from another.

**Independent Test**: Add a source to a folder, compare fingerprints, accept on the source for one folder, and confirm that only that folder can be browsed.

**Acceptance Scenarios**:

1. **Given** a folder owner enters a name and root URL for a real Jenkins controller, **When** the check completes, **Then** its fingerprint is shown and the source is saved only after the owner confirms it.
2. **Given** the URL leads to something other than a Jenkins identity page, **When** the check completes, **Then** the owner sees the HTTP status, the address finally reached and a plain-language likely cause, but none of the returned page content.
3. **Given** a source administrator accepts a link for `payments/`, **When** the linked folder browses the source, **Then** only `payments/` and its contents are listed and retrievable.
4. **Given** a link accepted for `payments/` on the target, **When** the owner of an unrelated target folder adds the same source, **Then** their folder can read nothing until the source administrator accepts that link too.
5. **Given** an active link, **When** the source administrator revokes it, **Then** the next browse or pull is refused.
6. **Given** an active link, **When** the source presents a different identity from the confirmed one, **Then** browsing and pulling stop until a folder owner confirms the new fingerprint.

---

### User Story 3 - Promote from a linked controller (Priority: P1)

A release lead opens `payments/` on production, chooses **Promote from… → dev-ci**, picks `payments/settlement-batch`, reviews the preview and clicks **Apply**.

**Why this priority**: This is the headline outcome: dev to production in one step without an administrator.

**Independent Test**: With an active link, promote one changed job and confirm the preview, the result and the preserved history.

**Acceptance Scenarios**:

1. **Given** an active link and a changed job on the source, **When** the lead selects it, **Then** the preview shows one updated item with its line changes and an indication that a secret was updated, without showing its value.
2. **Given** that preview, **When** the lead clicks Apply, **Then** exactly the previewed content lands, with build #412 and earlier history still present.
3. **Given** a promoting user with no account on the source, **When** they promote an item within the link's accepted scope, **Then** it succeeds and no passphrase is requested.
4. **Given** a pull response that was not produced by the confirmed source, **When** the target receives it, **Then** it is rejected before any preview is shown.
5. **Given** a target item changed after the preview was computed, **When** the user clicks Apply, **Then** nothing is applied and an updated preview is shown.

---

### User Story 4 - Second-person approval for protected folders (Priority: P2)

A folder owner marks `release/` as protected. Promotions into it become requests, which a different authorised person reviews and approves.

**Why this priority**: Regulated and release-focused teams need this before they can use promotion in production, but it depends on stories 1 to 3.

**Independent Test**: Protect a folder, promote into it as one user, and approve as another. Repeat with the source changed between review and approval.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** any user, including its owner or an administrator, imports into it or anything inside it, **Then** no item changes and a promotion request is created.
2. **Given** an import run on a parent folder or the root, **When** any of its items would land inside a protected folder, **Then** the entire import becomes a promotion request.
3. **Given** an open request, **When** its requester tries to approve it by any route, **Then** the approval is refused.
4. **Given** an open request whose source has not changed since the displayed preview, **When** an eligible approver approves it, **Then** exactly the reviewed content is applied and both people are recorded.
5. **Given** the source has changed since the preview the approver reviewed, **When** they approve, **Then** nothing is applied, the request stays open with a refreshed preview, and the approver is asked to review and approve again.
6. **Given** a requester has fixed something on the source, **When** they press **Refresh preview**, **Then** the same request shows the new content.
7. **Given** a request has been open for 7 days, **When** the period ends, **Then** it expires and can no longer be approved.
8. **Given** a bundle containing a folder whose own settings mark it unprotected or list other sources, **When** it is imported, **Then** the target folder's protection and sources are unchanged.

---

### User Story 5 - Promote to another controller from the source side (Priority: P2)

A developer on the dev controller opens `signalling/interlock-tests`, chooses **Promote to… → prod-ci**, and their browser lands on production's preview page with the bundle loaded.

**Why this priority**: It suits people who start from the dev side. Story 3 already covers the same outcome from the target.

**Independent Test**: Hand off a job from the source and confirm that the target shows a preview and changes nothing until the user confirms there.

**Acceptance Scenarios**:

1. **Given** a user signed in on both controllers, **When** they choose **Promote to…**, **Then** they land on the target's preview page and nothing on the target has changed.
2. **Given** that preview, **When** they click Apply on the target, **Then** the import proceeds with their permissions on the target.
3. **Given** a signed-in target user visits a malicious web page that submits a bundle to the import address, including with the apply option set, **When** the submission arrives, **Then** no item is changed and no promotion request is created.
4. **Given** the user is not signed in on the target, **When** the handoff arrives, **Then** they are asked to sign in, the bundle is not kept for an anonymous visitor, and they are told to repeat the handoff if it could not be continued.

---

### User Story 6 - Move or back up a whole folder (Priority: P3)

An administrator exports `games/arcade/`, with 312 jobs in nested folders, and imports it onto a new controller.

**Why this priority**: It is valuable for splitting controllers and for backup, but less frequent than single-job promotion.

**Independent Test**: Export a nested folder of at least 312 jobs, import it at the root of an empty controller and compare the item trees.

**Acceptance Scenarios**:

1. **Given** a user who can configure everything in the folder, **When** they export and import it, **Then** every nested item appears at the same relative path.
2. **Given** some nested items whose configuration the exporter cannot view, **When** they export, **Then** those items are omitted. The export reports an omission only for items the user is allowed to know exist.
3. **Given** the target folder contains items not in the bundle, **When** the import is applied, **Then** those items are untouched.

---

### User Story 7 - Import from release tooling (Priority: P3)

A release tool sends a bundle with a user's API token and asks for preview and apply in one call.

**Why this priority**: It extends the core capability to automation without changing its rules.

**Independent Test**: Import and apply using an API token, then repeat against a protected folder.

**Acceptance Scenarios**:

1. **Given** a valid API token whose user has the needed permissions, **When** the tool imports with the apply option, **Then** the import is applied and attributed to that user.
2. **Given** a protected destination, **When** the tool does the same, **Then** a promotion request is created and the response says so.
3. **Given** a preview containing a blocking problem, **When** the apply option is set, **Then** nothing is applied and the response lists the problems.

---

### User Story 8 - See how an item got here (Priority: P3)

Someone investigating a job opens its **Promotion history** page to see who imported it, from where and who approved it.

**Why this priority**: It provides accountability, and its value grows once promotion is in use. The underlying records are written from story 1 onward.

**Independent Test**: Import and update a job, then view the page as users with different permissions.

**Acceptance Scenarios**:

1. **Given** a promoted job, **When** a user who can view its configuration opens the page, **Then** they see importer, time, source, approver if any, manifest and diff with secrets masked.
2. **Given** a user who can read the job but not view its configuration, **When** they open the page, **Then** they see who, when, source and approver, but no diff or manifest.

### Edge Cases

- **Item type mismatch**: a bundle item whose type differs from the existing item at that path is a blocking problem. It is never deleted and re-created.
- **Hidden conflicts**: if a path is occupied by an item the user cannot see, the row says only that the name is not available.
- **Withheld secrets**: on update, the target keeps its existing value for a withheld secret in the same field. On create, the field is empty. The preview flags both cases.
- **Malformed or hostile bundles**: paths escaping the destination, duplicate paths, invalid names, items missing from the manifest, excessive expansion and references to external content are refused before preview.
- **Source unreachable during approval, or link revoked**: nothing is applied and the request stays open, with the reason shown, until it is retried or expires.
- **Item deleted on the source**: the re-pull no longer matches what was reviewed. Nothing is applied and the preview is refreshed to show the missing item.
- **Permissions lost while waiting**: permissions are evaluated again at apply time, not only when the preview was made.
- **Controller stops mid-apply**: on restart, the import is restored to its pre-import state before the affected items can be used.
- **Overlapping imports**: two applies affecting the same items do not interleave. The later one is previewed again.
- **Builds in progress**: running builds continue with the configuration they started with.
- **Clock difference**: if clocks differ by more than the accepted window, the pull fails with a message naming clock difference as a possible cause.
- **Protection changed while requests are open**: removing protection does not apply open requests or remove their need for approval.
- **Handoff or upload into a protected folder**: there is no source to re-pull, so the stored content is what is reviewed and applied. **Refresh preview** recomputes the comparison with the target only.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles and export

- **FR-001**: A bundle MUST be a single `.jbundle` zip file containing each item's configuration at its relative path (including each folder's own configuration and nested items) and a manifest with item paths and types, source root URL and identity fingerprint, exporting user, export time and referenced plugin versions.
- **FR-002**: Users MUST be able to export any job or folder for which they hold Item/ExtendedRead, from its page, the API and the CLI. For a folder, each nested item MUST be checked individually, and items for which the user lacks Item/ExtendedRead MUST be omitted.
- **FR-003**: A user-initiated export, including **Promote to…**, MUST include an item's secret values only if the user holds Item/Configure on that item. Otherwise it MUST withhold them, including in encrypted form, apply the same redaction Jenkins applies when that user views the configuration, and mark the fields as withheld.
- **FR-004**: Secrets in a downloaded bundle MUST be encrypted under a passphrase supplied by the exporter, using AES-256-GCM with a PBKDF2-HMAC-SHA256 key (600,000 iterations) and a fresh random salt per bundle. An encrypted value moved to another item or field, or otherwise altered, MUST be rejected on import.
- **FR-005**: A passphrase MUST have at least 14 characters. It MUST NOT be accepted in a URL or as a command-line argument value, and MUST NOT be stored, logged or shown back. An export without secrets needs no passphrase.
- **FR-006**: Bundles MUST NOT carry credentials-plugin credentials, whether referenced by ID or held in a folder's own credential store. Importing over a folder MUST leave the target folder's credential store unchanged.
- **FR-007**: Bundles MUST NOT carry a folder's promotion settings (sources and protected flag), and an import MUST ignore any that are present and leave the target's settings unchanged.
- **FR-008**: The bundle format, including its secrets section, MUST be documented well enough for independent tooling. `bundle-inspect` MUST show the manifest, configurations and which secret fields exist or differ, without printing secret values.

#### Import, preview and apply

- **FR-009**: Users MUST be able to import a bundle into a folder from its page, the API and the CLI, and administrators MUST also be able to import at the root. Items keep their relative paths beneath the destination.
- **FR-010**: Import, pull, apply, request and approval actions MUST require an authenticated user. They MUST be refused for anonymous visitors even where anonymous users have been granted the item permission.
- **FR-011**: To start an import or pull, the user MUST hold Item/Create on the destination folder. To apply it, the acting user MUST hold, for every affected item, the permission needed by hand: Item/Create in the immediate parent for a new item, and Item/Configure on the item for an update, including a folder's own configuration. The preview MUST identify rows that fail this check.
- **FR-012**: Imports MUST be subject to the same rules as a change made by hand by the acting user, including naming rules, permitted item types, and controls on scripts and on the identity builds run as. An import MUST NOT implicitly approve a script or grant any such privilege.
- **FR-013**: Before any change, the user MUST see a preview with one row per item (create, update, unchanged or blocked), a side-by-side configuration diff, missing plugins, plugin version differences, credential IDs not available at the destination, label expressions matching no node, and withheld secrets. Changes to access-control settings MUST be called out separately from the general diff.
- **FR-014**: Secret values MUST always be masked in previews, diffs, requests and history. The target's current configuration MUST be shown only to viewers with Item/ExtendedRead on that item, with Jenkins' usual redaction. Whether a secret differs from the target's current value MUST be shown only to viewers with Item/Configure on that item.
- **FR-015**: Apply MUST land exactly the content that was previewed. If the affected target items have changed since the preview, nothing MUST be applied and a new preview MUST be shown.
- **FR-016**: An update MUST replace the existing item's configuration in place and preserve its build history, next build number and workspace. Items not in the bundle MUST be left alone.
- **FR-017**: An apply MUST be all-or-nothing, including across a controller restart: on failure, updated items are restored and newly created items removed.
- **FR-018**: Bundle content MUST be treated as untrusted. The system MUST refuse bundles that are malformed, that would write outside the destination, that reference external content, or that exceed the configured size limit either compressed or expanded.
- **FR-019**: Staged content MUST be accessible only to the user who staged it, or, once it belongs to a request, to those entitled to view the request. Its secrets MUST be protected with the target's own key while stored. It MUST be deleted after apply, on request closure, or after the retention period if it belongs to no request.

#### Interactive and scripted submission

- **FR-020**: A submission arriving from another site without the target's own request-forgery protection MUST do no more than stage the bundle and show a preview. It MUST NOT change an item or create a promotion request, whatever options it contains.
- **FR-021**: Applying, creating a request, approving, refreshing, and changing sources, trust or protection MUST each require either a deliberate action on the target's own page with Jenkins' standard request-forgery protection, or a call authenticated with a user's API token.
- **FR-022**: Scripts MUST be able to preview and apply in one call, subject to every rule that applies to interactive imports.

#### Linked controllers

- **FR-023**: Users with Item/Configure on a folder MUST be able to add, edit, test and remove its source controllers. The source's identity MUST be fetched from its root URL, and the source MUST be saved only after the user confirms the displayed fingerprint. The confirmed identity MUST be pinned. A later test MUST NOT replace it silently.
- **FR-024**: The identity check MUST use only HTTP or HTTPS and follow at most 5 redirects. The original address and every redirect destination MUST be checked, and loopback, link-local and cloud-metadata addresses MUST be refused. Administrators MUST be able to restrict sources further to a list of allowed hosts.
- **FR-025**: When an identity check fails, the form MUST show the HTTP status, final address (without its query string) and a likely cause such as "login page" or "wrong context path". It MUST NOT show or make available any returned content.
- **FR-026**: A link MUST be inactive until a user with Overall/Administer on the source accepts it. Acceptance MUST record the target's name, root URL and confirmed identity, the target folder the link serves, and the source folders or jobs it may read. There MUST be no default that exposes the whole source; an administrator may choose that explicitly.
- **FR-027**: Source administrators MUST be able to view, narrow and revoke accepted links with immediate effect.
- **FR-028**: Browse and pull requests MUST be signed by the target's identity. The signature MUST cover the operation, intended source, target folder, items, requesting user, timestamp and a one-time value. The source MUST refuse requests that are unsigned, altered, meant for another controller, more than 5 minutes from its own clock, or already used, without revealing which controllers it trusts.
- **FR-029**: The source MUST list and return only items within the scope accepted for that target folder. If any requested item is outside the scope, the pull MUST be refused as a whole without revealing whether the item exists.
- **FR-030**: Pulls MUST NOT require the promoting user to have an account on the source. Within the accepted scope, the source MUST include secrets, encrypted so that only the target controller can read them.
- **FR-031**: The source MUST sign each pull response, bound to the request it answers. The target MUST verify it against the pinned identity before using any of its content.
- **FR-032**: Signed browse and pull requests MUST NOT follow redirects to a different host. The user MUST be told to correct the source's URL instead.
- **FR-033**: **Promote from… → source** MUST show the accessible source items as a browsable tree, allow selection of jobs and folders, and lead to the same preview and apply as an uploaded bundle.
- **FR-034**: **Promote to… → target** MUST be offered on source items for accepted targets whose link scope includes the item. It MUST export with the user's own permissions (FR-002, FR-003), encrypt secrets so that only the chosen target can read them, and open that target's preview for the folder recorded in the link.

#### Protected folders and requests

- **FR-035**: Users with Item/Configure on a folder MUST be able to mark it protected or remove protection. Each change MUST be recorded with the user and time.
- **FR-036**: If any item in an import would land in a protected folder at any depth, regardless of the folder on which the import was started, the whole import MUST become a promotion request. No role is exempt.
- **FR-037**: An approver MUST be a different user from the requester, MUST hold Item/Configure on every protected folder affected, and MUST satisfy FR-011 for every item. These conditions MUST be checked when the approval is applied.
- **FR-038**: Approval MUST be bound to the exact content the approver reviewed, including secrets, and not only to the item list. For a linked source, the system MUST re-pull when applying. If the content differs in any way from what was reviewed, it MUST NOT be applied: the request returns to open with a refreshed preview and needs a new approval.
- **FR-039**: Requesters MUST be able to refresh an open request without changing its item list. A refresh MUST void any approval given to earlier content.
- **FR-040**: Requests MUST move through open, approved, applying, and then applied, failed or expired, with the return to open defined in FR-038. Requests not approved within the configured period MUST expire.
- **FR-041**: A request MUST be visible only to its requester and to users with Item/Configure on an affected protected folder, subject to FR-014. Eligible users MUST be able to list and approve requests from the page, API and CLI.

#### History, administration and reporting

- **FR-042**: Every created or updated item MUST have a Promotion history entry recording importer, time, source or uploaded file, manifest, masked diff and any approver. Source details of an uploaded bundle MUST be labelled as unverified unless its origin has been verified.
- **FR-043**: Item/Read MUST allow viewing who, when, source and approver in an item's history. The diff and manifest MUST require Item/ExtendedRead, and the manifest MUST omit other items the viewer cannot see.
- **FR-044**: The source MUST record every export that includes secrets and every pull, with the user or linked controller (including the requesting user it reported), items and time. Logs MUST NOT contain secrets, passphrases or signatures.
- **FR-045**: Administrators MUST be able to set the maximum bundle size (default 200 MB), staging retention (default 24 hours), request expiry (default 7 days) and allowed source hosts (default: no restriction beyond FR-024).
- **FR-046**: The system MUST count bundles exported, items created and updated, pulls, requests opened, approved and expired, and median preview-to-apply time, and MUST let audit plugins observe imports.
- **FR-047**: Promotion actions MUST be shown only to users who hold the permission to use them, and the permission MUST be enforced on the action itself as well.

### External Interfaces

These names are part of the requested product contract. Detailed design belongs in the plan.

| Capability | API | CLI |
|---|---|---|
| Export | `GET <item>/promotion/export` (without secrets); `POST` to the same address with the passphrase in the body (with secrets) | `export-bundle` |
| Import | `POST <folder>/promotion/import` (`bundle`, `passphrase`, optional `apply=true`) | `import-bundle` |
| Pull into a folder | `POST <folder>/promotion/pull` (`source`, `items`, optional `apply=true`) | None |
| Source side, signed | `GET /promotion/tree`, `GET /promotion/pull` | None |
| Requests | `POST <folder>/promotion/requests/<id>/approve` and `/refresh` | `list-promotion-requests`, `approve-promotion-request` |
| Inspect a bundle | None | `bundle-inspect` |

### Key Entities *(include if feature involves data)*

- **Bundle**: A portable set of items with a manifest and protected secrets. Its secrets can be opened with either a passphrase or one target controller's identity.
- **Source link**: Belongs to a target folder. Holds a name, root URL and pinned source identity.
- **Trusted controller link**: Belongs to the source. Holds the target's name, root URL and identity, the target folder served, the readable source scope, and who accepted it and when.
- **Preview**: The comparison between specific bundle content and the target's state at a point in time. It is what a user applies or approves.
- **Promotion request**: A pending import into a protected folder. Holds destination, source, item list, content and preview under review, requester, approver, state and timestamps.
- **Promotion history entry**: A permanent record on an item of one applied import.
- **Folder promotion settings**: A folder's source links and protected flag. They belong to the target and never travel in bundles.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time for a team lead to move a job between linked controllers, from opening the folder to completion, is under 2 minutes.
- **SC-002**: Every job promoted by a linked pull, or exported by a user who can configure it, builds on the target without re-entry of a secret stored in the job, given that its plugins and referenced credentials are present.
- **SC-003**: 100% of updates to existing jobs preserve build history, next build number and workspace.
- **SC-004**: Support tickets about secrets lost after copying fall by 80% within two quarters of the first long-term-support release containing the feature.
- **SC-005**: After a link is accepted, teams complete promotions within its scope with no administrator involvement.
- **SC-006**: In permission testing across all personas, no user can read a secret, view a configuration or change an item through promotion that they could not by hand, except for content a source administrator explicitly exposed through a link.
- **SC-007**: 100% of changes landing in protected folders through promotion match content reviewed by an authorised person other than the requester.
- **SC-008**: 100% of applied imports are attributable to a named user in the item's history, and no import can be triggered merely by a signed-in user visiting another web page.
- **SC-009**: A folder of 312 jobs can be exported and imported in one operation while the controller remains responsive to other users.
- **SC-010**: In failure testing at every stage of an apply, including controller restart, no partially applied import remains.

## Assumptions

### Decisions that differ from the PRD

These were made without the product team and should be confirmed by them. PRD references are in parentheses.

1. **Secrets need Configure, not just ExtendedRead** (PRD FR-2, FR-3, story 4). Jenkins today hides secrets from users who can view but not configure an item. An exporter who picks the passphrase could otherwise read every secret in other teams' production folders. *Effect*: the developer in story 4 receives the job without secrets unless they can configure it.
2. **Updating an existing item needs Configure** (PRD §8). The PRD asks only for Item/Create on the destination, which contradicts goal G4 and would let sandbox-level creators overwrite jobs.
3. **Approval covers content, not just the item list** (PRD FR-16). Otherwise unreviewed changes made on the source after approval would reach production, defeating G5. Re-pulling is kept, so stale versions still do not land; a change means one more review.
4. **Links are scoped, and accepted per target folder** (PRD FR-10, FR-12). The PRD lets any linked pull read any item on the source, with secrets, and lets any folder owner on a trusted target reuse that trust. *Effect*: an administrator acts once per folder link rather than once per controller pair, unless they accept a broader folder or scope.
5. **Handoff from the source only previews** (PRD FR-13). The import address must accept cross-site submissions, so without this rule any web page could make a signed-in user import a job, contradicting G6.
6. **The connection check shows no returned content** (PRD FR-9). Showing 2 KB of any address would let folder owners read internal services through the controller. Status, final address and likely cause serve the stated diagnostic need.
7. **No passphrase in URLs** (PRD §9). URLs are kept in browser history and in proxy and access logs.
8. **Pull responses are signed, and request signatures cover more** (PRD FR-11, §6.2). The PRD signs only the timestamp and item list, so a response could be forged and a request replayed or relayed to another controller.
9. **History diffs need ExtendedRead** (PRD §8). Item/Read alone does not allow viewing configuration today.
10. **Promotion settings and folder credential stores do not travel** (PRD FR-7). Otherwise an import could switch off protection or redirect sources, and could copy credentials that FR-4 says are not exported. *Effect*: a folder migration such as story 5 needs its folder credentials set up on the new controller; the preview lists them.
11. **Acceptance includes the target's root URL** (PRD FR-10). A fingerprint alone does not provide the key needed to verify signatures, or the address needed for **Promote to…**. The source fetches the target's identity and checks it against the pasted fingerprint.

### Answers to the PRD's open questions

- The next build number is not carried when creating an item.
- Missing plugins and older plugin versions are warnings, not blocks. An item that cannot load still fails the whole import.
- The feature is called "Promote". The January naming test may change labels without changing behaviour.
- Large exports must work up to the configured size limit without exhausting the controller. How is left to the plan.

### Other assumptions

- Raising a promotion request requires Item/Create on the destination, following PRD §8. The PRD's personas give developers this only in `sandbox/`, so teams wanting developers to raise requests must grant it on the protected folder. The requester does not need Configure on updated items because the approver's permissions govern the apply.
- Protection governs promotion only. Users with Item/Configure can still edit jobs, or remove protection, by hand.
- Within an accepted scope, users with Item/Create on the linked target folder can see and import source content. The source administrator accepts this when choosing the scope.
- Request content is kept until the request closes, even beyond the 24-hour staging retention.
- Private network addresses are allowed as sources because controllers are commonly internal. Administrators can restrict them with the allowed hosts list.
- Existing Jenkins permissions are sufficient; no new permission is introduced.
- Both controllers must run a version with this feature to use links. Bundle files can be moved without any network path between controllers.

### Scope boundaries

Out of scope: build records, artifacts and workspaces; conversion to Job DSL or JCasC; agents, clouds, global configuration and credential stores; plugin installation; and two-way synchronisation.

### Dependencies

- Folders are supplied by a plugin rather than this repository's core, as is the default controller identity. The plan must decide where folder-specific parts live and how the feature behaves without those plugins.
- Existing Jenkins facilities for permissions, redaction, request-forgery protection, controller identity and outbound proxy settings are reused.
- Documentation deliverables: "Promoting jobs between controllers", "Bundle format reference" and "Migrating from Job Import plugin".
- Target dates: code freeze 2 March 2027, first weekly 9 March 2027, June 2027 long-term-support line. There is no feature flag.
