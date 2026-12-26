# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Job Bundles & Controller-to-Controller Promotion (v1.4, approved for build). Let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand."

**Terms**: The *source* is the controller a job comes from; the *target* is the controller it lands on. The *destination folder* is the folder on the target where an import is run. An *item* is a job or folder.

**Where this spec departs from the PRD**: Some PRD mechanisms conflict with the PRD's own goals (chiefly G4, G5 and G6) or with how Jenkins behaves today. This spec follows the goals. Every such change is listed under [Decisions that change the PRD](#decisions-that-change-the-prd) for product review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Move jobs as a bundle with a preview (Priority: P1)

A user exports a job or folder to a bundle file, protecting its secrets with a passphrase. On another controller, a user with the right permissions imports the bundle into a folder, sees exactly what will be created or updated, and applies it. Existing jobs keep their history.

**Why this priority**: Every other story depends on the bundle, the preview and the apply. Alone, it already replaces `get-job | create-job` scripts and supports backup and team moves (Tessellate, Corvane's scripted release).

**Independent Test**: With two unlinked controllers, export a job that contains a secret, import it on the second and run a build that uses the secret. Import a changed version and confirm that the history is intact.

**Acceptance Scenarios**:

1. **Given** a user with Item/Configure on a job containing a secret, **When** they export it with a passphrase and import it on another controller with the same passphrase, **Then** the created job builds successfully without anyone re-entering the secret.
2. **Given** a user with Item/ExtendedRead but not Item/Configure on a job, **When** they export it, **Then** the bundle contains the configuration but no secret values, and the user is told which secrets were omitted.
3. **Given** a job on the target with builds up to #412, **When** a user with Item/Configure on it applies a bundle containing the same path, **Then** the configuration is replaced, builds up to #412 and the workspace remain, and the next build is #413.
4. **Given** a user with Item/Create on a folder but not Item/Configure on an existing job in it, **When** they try to apply a bundle that updates that job, **Then** the preview marks the row as not permitted and nothing in the bundle is applied.
5. **Given** a bundle of 312 jobs in nested folders, **When** one item cannot be loaded during apply, **Then** every item is returned to its state before the import and the user sees which item failed and why.
6. **Given** a valid bundle, **When** the user opens the preview and leaves without applying, **Then** no item on the target has changed.
7. **Given** a script using a user's API token, **When** it imports with `apply=true`, **Then** the same permission, validation and protected-folder rules apply as in the UI, and the history names the token's user.
8. **Given** a wrong passphrase or a bundle whose secrets were altered, **When** it is imported, **Then** the import is refused with a clear message and nothing changes.

---

### User Story 2 - Promote from a linked controller (Priority: P1)

A folder owner adds a source controller to their folder, and the source's administrator accepts the link once, choosing which folders it may read. From then on, the team browses the source's items, previews and promotes, with no account on the source and no passphrase.

**Why this priority**: This is the headline outcome (G1, G7) and removes the administrator from routine promotions.

**Independent Test**: Link two controllers, promote a job from an exposed folder as a user with no account on the source, and confirm that an unexposed folder can be neither listed nor pulled.

**Acceptance Scenarios**:

1. **Given** a folder owner entering a source name and URL, **When** the source answers with a valid identity, **Then** its fingerprint is shown and the link stays inactive until the owner confirms it and the source administrator accepts the target.
2. **Given** an active link exposing `payments/` on the source to `payments/` on the target, **When** a release lead chooses **Promote from… → dev-ci**, picks `settlement-batch` and applies, **Then** the job is updated with its secrets working and its history kept.
3. **Given** the same link, **When** someone on the target requests an item outside `payments/`, or uses a different destination folder, **Then** the source refuses without revealing whether the item exists.
4. **Given** a source URL that returns a login page, **When** the owner tests the connection, **Then** they see the HTTP status, the address finally reached and a plain-language diagnosis, but none of the returned page content.
5. **Given** a captured pull request, **When** it is sent again or sent to another controller, **Then** it is refused.
6. **Given** an administrator removes a trusted controller, **When** the target next lists or pulls, **Then** the request is refused.

---

### User Story 3 - Second-person approval for protected folders (Priority: P2)

A folder owner marks a folder protected. Imports into it become promotion requests. A different person reviews the exact change and approves it, and that change is what lands.

**Why this priority**: Regulated and release-focused teams need it before using promotion in production, but unprotected folders deliver value without it.

**Independent Test**: Protect a folder, submit an import, confirm that the requester cannot approve it, approve as a second user, and confirm that the applied content matches what was reviewed.

**Acceptance Scenarios**:

1. **Given** `release/` is protected, **When** anyone, including its owner or an administrator, imports into it or anything inside it, **Then** nothing is applied and a promotion request is created.
2. **Given** an open request, **When** its requester tries to approve it by UI, API or CLI, **Then** the approval is refused, whatever permissions they hold.
3. **Given** a request whose source is unchanged since the approver's preview, **When** a second user with the required permissions approves it, **Then** it is applied and history records both people.
4. **Given** the source job changed after the preview the approver reviewed, **When** they approve, **Then** the new version does not land; the request returns to open with an updated preview and needs a new approval.
5. **Given** a requester fixes the job on the source, **When** they press **Refresh preview**, **Then** the same request shows the new content, and an approval of the earlier preview is no longer accepted.
6. **Given** a request not approved within 7 days, **When** someone tries to approve it, **Then** it is shown as expired and cannot be applied.
7. **Given** an import run on an unprotected parent folder that would change something inside a protected subfolder, **When** the user applies, **Then** the whole import becomes a request.

---

### User Story 4 - Promote to… from the source controller (Priority: P3)

A developer viewing a job on the dev controller chooses **Promote to… → prod-ci**. Their browser opens the production controller's preview page, under their own session there, with the bundle loaded.

**Why this priority**: It is a convenient second entry point to a flow already covered by Stories 1 and 2.

**Independent Test**: Hand off a job between two controllers, confirm that the preview opens and nothing changes until the user confirms there, then repeat from an unrelated web page and confirm that it cannot change anything.

**Acceptance Scenarios**:

1. **Given** a user signed in on both controllers, **When** they choose **Promote to…** and a destination folder, **Then** they land on the target's preview page with the bundle loaded and nothing applied.
2. **Given** any web page that submits a bundle to the target through a signed-in user's browser, with or without `apply=true`, **When** the submission arrives, **Then** at most a preview is shown; no item is changed and no promotion request is created.
3. **Given** a handed-off preview, **When** the user presses **Apply** on the target's own page, **Then** the import proceeds under the same rules as any other.
4. **Given** a user not signed in on the target, **When** the handoff arrives, **Then** they are asked to sign in and retry, and the bundle is not kept.

---

### User Story 5 - See what was promoted, by whom (Priority: P3)

Anyone who can see an item can find out when it was promoted, by whom, from where and who approved it. People who can view its configuration can also see what changed.

**Why this priority**: Accountability (G6) matters for audit, but the page adds to flows that already work.

**Independent Test**: Import a job directly and another through approval, then view both histories as users with different permissions.

**Acceptance Scenarios**:

1. **Given** an item created or updated by an import, **When** a user with Item/Read opens **Promotion history**, **Then** they see the importer, time, source or uploaded file, and approver if any.
2. **Given** a user with Item/Read but not Item/ExtendedRead, **When** they open the same entry, **Then** the manifest and configuration diff are withheld.
3. **Given** any history entry containing a secret change, **When** anyone views it, **Then** the secret is shown only as `••••` with a note that it changed.

### Edge Cases

- **Different item type at the same path**: The preview marks the row as blocked and the import cannot be applied. The existing item is never deleted and re-created.
- **Target changed after the preview**: If an affected item changes between preview and apply, the apply stops and a new preview is shown.
- **Two imports touching the same item**: They never interleave. The second is checked against the result of the first.
- **Controller stops during an apply**: On restart, the import is rolled back before the affected items can be used.
- **Omitted secret on an existing item**: The target's current value for that field is kept. On a new item the field is blank and the preview lists it.
- **Partly visible folder**: An export contains only the items whose configuration the user may view, and tells them it is incomplete without naming items they cannot see.
- **Malformed or hostile bundle**: Entries that escape the destination, duplicate paths, invalid item names, content disagreeing with the manifest, external XML references and content that expands past the limits are refused before anything is previewed.
- **Missing plugin**: The preview warns. If the missing plugin provides the item type itself, the row is blocked.
- **Older plugin on the target**: The preview shows both versions as a warning and does not block.
- **Source identity changes** (reinstall or key rotation): The link stops working until the folder owner confirms the new fingerprint. A changed target identity needs a new acceptance on the source.
- **Source unreachable at approval**: Nothing is applied. The request returns to open with the reason and needs approval again.
- **Listed item deleted or moved on the source before approval**: The request returns to open showing the missing item. It is not applied partially.
- **Permissions lost after previewing or requesting**: Permissions are checked again at apply time, and loss of any required permission stops the apply.
- **Protection turned on or off while work is pending**: Turning it on converts later applies of existing previews into requests. Turning it off does not release open requests from needing approval.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles and export

- **FR-001**: A bundle MUST be a single `.jbundle` zip file holding each item's `config.xml` at its relative path (including each folder's own) and a `manifest.json` listing item paths and types, source root URL and identity fingerprint, exporting user, export time and referenced plugin versions.
- **FR-002**: Users MUST be able to export any job or folder from its side panel, over HTTP (`<item>/promotion/export`) and with the `export-bundle` CLI command.
- **FR-003**: Exporting MUST require Item/ExtendedRead on each item included. Items the user cannot view in this way MUST be left out, and the user told that the export is incomplete.
- **FR-004**: Secret values MUST be included only for items on which the exporting user holds Item/Configure. For other items, all secrets and any other content Jenkins already masks for users without Item/Configure MUST be omitted, and the omissions listed in the export result and the manifest.
- **FR-005**: Exported secrets MUST be encrypted with a key derived from a passphrase supplied by the exporter, using AES-256-GCM with a key derived by PBKDF2-HMAC-SHA256 at 600,000 iterations and a fresh random salt per bundle. A secret that is altered, or moved to another item or field, MUST cause the import to fail.
- **FR-006**: Passphrases MUST be at least 14 characters. An export without a passphrase MUST omit all secrets.
- **FR-007**: Passphrases MUST be accepted only in a request body or, in the CLI, by prompt or standard input. They MUST be refused in a URL or command-line argument, and MUST never be stored or logged.
- **FR-008**: No secret may appear in readable form in a bundle, staging area, promotion request, preview, history entry, log or error message. A secret that cannot be converted for transport MUST be omitted and reported.
- **FR-009**: Credentials referenced by ID MUST NOT be exported, including credentials held in a folder's own credential store. Updating an existing folder MUST leave its credential store unchanged.
- **FR-010**: The bundle format, including its secrets section, MUST be publicly documented. `bundle-inspect` MUST show a bundle's contents without importing it, masking secrets.

#### Import, preview and apply

- **FR-011**: Users MUST be able to import a bundle into a folder from the UI, over HTTP (`POST <folder>/promotion/import`) and with the `import-bundle` CLI command. Items MUST be placed beneath the destination folder at their relative paths. Importing at the root MUST require Overall/Administer.
- **FR-012**: Starting an import or a promotion from a source MUST require Item/Create on the destination folder.
- **FR-013**: Applying MUST also require, for every item, the permission needed to make that change by hand: Item/Create in the containing folder for a new item and Item/Configure on the item for an update, including an existing folder's own configuration. If any is missing, nothing may be applied.
- **FR-014**: Imports MUST pass every check that applies to the same change made by hand, including item-type restrictions, naming rules and approval of scripts. An import or its approval MUST NOT implicitly approve a script that needs an administrator's approval.
- **FR-015**: Imports and approvals MUST be attributable to an authenticated user. Anonymous users MUST NOT import, request or approve, whatever permissions they have been granted.
- **FR-016**: Before anything changes, the preview MUST show one row per item (create, update, unchanged, or blocked with a reason), a side-by-side configuration diff, omitted secrets, missing plugins, plugin version differences, credential IDs that do not exist on the target and label expressions that match no node.
- **FR-017**: Previews MUST show secrets as `••••` and state whether each is changed, unchanged, new or omitted. The existing configuration of a target item MUST be shown only to users with Item/ExtendedRead on it, with the masking Jenkins applies to that user today.
- **FR-018**: A pending preview MUST be visible to and applicable by only the user who created it, except where it becomes a promotion request.
- **FR-019**: What is applied MUST be exactly what was previewed. If the affected target items have changed since, the user MUST be shown a new preview instead.
- **FR-020**: Updating an existing item MUST replace its configuration while keeping its build history, next build number and workspace. Target items not in the bundle MUST be left alone.
- **FR-021**: An import MUST NOT set or change a folder's protected flag or its source links. Those settings MUST be left out of bundles and ignored if present.
- **FR-022**: An import MUST be all-or-nothing. On failure, including a controller stop mid-apply, updated items MUST be restored and created items removed.
- **FR-023**: Bundles from any origin MUST be treated as untrusted and fully validated before preview (paths, names, duplicates, manifest agreement, external XML references). The size limit MUST apply to uploaded and pulled bundles as received, with separate limits on expanded size and item count enforced while unpacking.
- **FR-024**: The manifest of an uploaded bundle MUST be presented as the file's own claim, not as a verified source.
- **FR-025**: The HTTP interface MUST accept `apply=true` to preview and apply in one call, under every rule above. For a protected destination it MUST return the created promotion request instead.

#### Linked controllers

- **FR-026**: Users with Item/Configure on a folder MUST be able to add, edit, test and remove its source controllers by name and root URL. Each of these actions MUST be protected against cross-site request forgery.
- **FR-027**: Adding a source MUST read its identity from `<url>/instance-identity/` and show its fingerprint. The link MUST remain unusable until the folder owner confirms that fingerprint, and changing the URL MUST require confirmation again.
- **FR-028**: When checking a source fails, the user MUST see the HTTP status, the address finally reached (without any query string) and a diagnosis such as "login page", "not a Jenkins controller" or "unreachable". The content of the response MUST NOT be shown or returned.
- **FR-029**: Requests to a source MUST use only HTTP or HTTPS, follow at most 5 redirects, and limit time and response size. Loopback, link-local and cloud-metadata addresses MUST be refused at the first address and at every redirect, judged by the address actually contacted. Administrators MUST be able to restrict source hosts to an allowed list and to permit specific otherwise-refused hosts.
- **FR-030**: A source administrator (Overall/Administer) MUST be able to accept a target by its fingerprint, and in the same step MUST choose which source folders or jobs it may read and for which destination folder. Nothing is exposed by default. The target's public key MUST match the accepted fingerprint.
- **FR-031**: Administrators MUST be able to view, change and revoke trusted controllers. Changes MUST take effect on the next request.
- **FR-032**: Users with Item/Create on the destination folder MUST be able to browse the exposed source items and select jobs or folders to promote, without an account on the source.
- **FR-033**: The source MUST answer list and pull requests only when signed by a trusted controller, and only for items exposed to that controller for the named destination folder. All other requests MUST receive the same refusal, revealing neither item names nor existence.
- **FR-034**: Each signed request MUST cover the operation, the intended source, the destination folder, the item list, the time and a single-use value. The source MUST refuse requests more than 5 minutes from its own clock in either direction, and any request it has already accepted.
- **FR-035**: The target MUST verify that each listing and bundle was produced by the source whose fingerprint was confirmed, in answer to that request, before using it.
- **FR-036**: Secrets in a pulled bundle MUST be encrypted so that only the requesting target can read them, with no passphrase. A pull includes secrets for the exposed items, as the administrator's acceptance screen MUST state clearly.
- **FR-037**: Each pull request MUST carry the name of the target user who started it, and the source MUST record that name, the controller, the items and the outcome. The name is for audit and MUST NOT grant access.
- **FR-038**: Pulled bundles MUST go through the same validation, preview and apply as uploaded ones.

#### Promote to… (browser handoff)

- **FR-039**: Users who can export an item MUST be able to choose **Promote to…**, select a trusted target that has a known address, name a destination folder and arrive in their browser at that target's preview page. The rules for including secrets in FR-004 apply, and the secrets MUST be readable only by the chosen target.
- **FR-040**: A submission arriving without the target's own request-forgery token MUST do no more than show a preview to the signed-in user. It MUST NOT apply an import or create a promotion request, whatever parameters it carries.
- **FR-041**: Applying, requesting, approving, refreshing and changing settings MUST require the target's normal request-forgery protection or API-token authentication. The exemption MUST cover only the handoff submission.

#### Protected folders and promotion requests

- **FR-042**: Users with Item/Configure on a folder MUST be able to mark it protected or remove protection. Each change MUST be recorded with user and time.
- **FR-043**: Any import that would change a protected folder or anything inside it, at any depth and from any starting folder, MUST create a promotion request instead of applying. This applies to every user and every interface.
- **FR-044**: Raising a request MUST require Item/Create on the destination folder. A requester without Item/Configure on an existing item MAY request its update, because the approver's permissions govern the apply.
- **FR-045**: An approver MUST be a different user from the requester, MUST hold Item/Configure on every protected folder affected, and MUST hold every permission that FR-013 requires for the changes. These MUST be checked again when the request is applied.
- **FR-046**: An approval MUST apply only to the exact content and preview the approver reviewed. An approval that refers to an earlier preview MUST be refused.
- **FR-047**: On approval of a request from a linked source, the items MUST be pulled again. If anything, including a secret value, differs from the reviewed content, or the target items have changed, the request MUST NOT be applied. It MUST return to open with a new preview and require a new approval.
- **FR-048**: The requester MUST be able to refresh an open request from its linked source any number of times. Refreshing MUST NOT extend its expiry. Requests from uploaded bundles cannot be refreshed.
- **FR-049**: Requests MUST expire 7 days after creation by default. An uploaded bundle behind a request MUST be kept until the request is applied, fails or expires, then deleted.
- **FR-050**: Requests MUST be listed for and viewable by the requester and by users with Item/Configure on the affected protected folder, subject to FR-017. Users MUST be able to list and approve them through the UI, HTTP and CLI (`list-promotion-requests`, `approve-promotion-request`).

#### History, administration and monitoring

- **FR-051**: Each created or updated item MUST gain a **Promotion history** entry with the importer, time, source or uploaded file's checksum, manifest, masked diff and, where relevant, requester and approver.
- **FR-052**: History entries MUST be visible with Item/Read, but the manifest and diff MUST require Item/ExtendedRead. A manifest MUST NOT reveal other items the viewer cannot see.
- **FR-053**: Administrators MUST be able to set the maximum bundle size (default 200 MB), maximum expanded size (default 1 GB), maximum items per bundle (default 5,000), staging retention (default 24 hours), request expiry (default 7 days) and allowed source hosts.
- **FR-054**: Staged bundles MUST be deleted after apply or when retention ends, except as FR-049 requires.
- **FR-055**: The system MUST count exports, imports (creates and updates), pulls, and requests opened, approved and expired, and measure median preview-to-apply time. It MUST provide detailed diagnostic logging for pull verification and import steps.
- **FR-056**: Plugins MUST be able to receive notice of exports, pulls, imports, requests, approvals, refusals and protection changes for auditing, without receiving secret values.
- **FR-057**: Promotion actions MUST appear only to users with permission to use them, and permissions MUST be enforced on every interface regardless of what is shown.
- **FR-058**: Documentation MUST cover promoting jobs between controllers, the bundle format and migrating from the Job Import plugin.

### Key Entities

- **Bundle**: A portable file of item configurations plus a manifest. Its secrets are protected by a passphrase or for one specific target, or omitted.
- **Manifest**: The bundle's description of its items, origin, exporter, time, plugin versions and omitted secrets.
- **Import preview**: A private, temporary comparison of one bundle with the target's current state. It is the exact basis for an apply.
- **Source link**: A folder's connection to a source controller: name, address, confirmed fingerprint and public key.
- **Trusted controller**: A source administrator's acceptance of a target: name, fingerprint, public key, optional address, exposed items per destination folder, who accepted it and when.
- **Protected folder**: A folder where imports need a second person's approval, covering everything inside it.
- **Promotion request**: A pending import with folder, source, items, requester, approver, reviewed content, timestamps and state. It moves from open to approved to applying to applied or failed; from approved or applying back to open when content differs or the source is unavailable; and from open to expired.
- **Promotion history entry**: A lasting record of one import's effect on one item.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can promote a job over an existing link, from opening the folder to seeing it applied, in a median time under 2 minutes.
- **SC-002**: 100% of transportable secrets in an authorised export or pull work on the target without being re-entered.
- **SC-003**: 100% of updated jobs keep their build history, next build number and workspace.
- **SC-004**: After a link is accepted, teams complete promotions within its scope with no further administrator action.
- **SC-005**: Support tickets about secrets lost after copying fall by 80% within two quarters of the LTS release.
- **SC-006**: In permission testing across UI, HTTP and CLI, no user can use promotion to view or change anything they could not view or change by hand, other than reading items a source administrator explicitly exposed.
- **SC-007**: In testing, 100% of changes applied to protected folders by import match content that a second, authorised person reviewed.
- **SC-008**: In testing, no page outside the target can cause an import or request without the user confirming it on the target.
- **SC-009**: A 312-job nested folder can be exported, previewed and applied successfully, and a failure injected at any point leaves the target exactly as it was.
- **SC-010**: A 2,100-job export within the size limit completes without making the controller unresponsive to other users.
- **SC-011**: Every applied import is traceable to a named user, and every approved one to two different named users.

## Assumptions

### Decisions that change the PRD

These need product confirmation. Each was chosen because the PRD text conflicts with its own goals or with current Jenkins behaviour.

| PRD text | Decision | Reason | Effect on users |
|----------|----------|--------|-----------------|
| FR-2, FR-3, §8: Item/ExtendedRead exports everything, with secrets | Secrets need Item/Configure on the item (FR-004) | The PRD says these users can already read `config.xml`, but Jenkins masks secrets in it unless they hold Item/Configure. A self-chosen passphrase would let any reader recover other teams' production secrets. | **Story 4 changes**: a developer with only ExtendedRead gets the sandbox copy without its secrets. Someone with Configure must export if they are needed. |
| §8: Item/Create is enough to update | Updates need Item/Configure on each item (FR-013) | Updating by hand requires it (G4). | Users with only Item/Create can add but not overwrite. |
| FR-12, §6.2: a verified pull returns any item, as the system | The administrator chooses the exposed items for each destination folder when accepting (FR-030) | Otherwise anyone with Item/Create in one target folder could pull every team's jobs and secrets. | Still one administrator step per link and no source accounts. Widening the scope later needs the administrator. |
| FR-16: approval stays valid if the item list is unchanged | Approval covers exact content; changed content needs re-approval (FR-046, FR-047) | Otherwise the requester could change the job after approval and land unreviewed content (G5). | The latest version is still fetched, but a changed source costs another approval. |
| FR-13: import is exempt from forgery protection | The exemption only opens a preview (FR-040, FR-041) | With `apply=true`, any web page could import a job through a signed-in user's browser (G6). | None for the intended handoff. |
| FR-9: show the first 2 KB of the response; follow redirects | Show status, final address and diagnosis; restrict addresses (FR-028, FR-029) | Showing content would let a folder owner read internal services through the controller. | Redirecting proxies still work and login pages are still identified. |
| §9: passphrase in the export URL | Request body, prompt or standard input only (FR-007) | URLs are kept in access logs and browser history. | Scripts must send the passphrase as a form field. |
| §6.2: signature covers time and item list | Also covers source, destination and a single-use value; responses are verified too (FR-034, FR-035) | Prevents replay and impersonation of the source. | None. |
| §8: history needs only Item/Read | Diff and manifest need Item/ExtendedRead (FR-052) | A diff reveals configuration that Item/Read does not. | Item/Read users see who, when and where from. |
| FR-7: folder properties are replaced | Protected flag, source links and folder credential stores are untouched (FR-009, FR-021) | A bundle could otherwise remove protection, redirect a link or wipe credentials. | Folder credentials must be recreated when moving a team; the preview lists the missing IDs. |
| §7: staging deleted after 24 hours | Uploads behind a request are kept until it finishes (FR-049) | Requests last up to 7 days. | None. |

### Answers to the PRD's open questions

- **Build number**: Bundles do not carry the next build number. New items start at #1.
- **Older plugins on the target**: These produce a warning, not a block.
- **Naming**: "Promote" is used until the January user test reports. Labels must be easy to change.
- **Large exports**: These must not need memory in proportion to bundle size (SC-010). How is left to planning.

### Other assumptions

- A developer raising requests into a protected folder needs Item/Create there, as PRD §8 states, although the PRD's persona table grants it only in `sandbox/`. Item/Create also lets them create jobs there by hand.
- Protection covers imports only. Users with Item/Configure can still edit jobs by hand or remove protection, which is recorded (FR-042). Restricting manual edits is out of scope.
- **Promote to…** requires an account on the target, as PRD story 2 describes. Teams whose developers have none use **Promote from…** instead.
- The source administrator may record a target's address when accepting it. Only targets with an address appear under **Promote to…**.
- The 14-character passphrase minimum, 1 GB expanded limit, 5,000-item limit and 5-redirect limit are defaults chosen here because the PRD gives none.
- Rejecting or withdrawing a request is not in the PRD and is not included. Unwanted requests expire.
- Folders come from the Folders plugin and controller identity from the instance-identity component; neither is part of core in this repository. Planning must decide where the feature's code lives and what happens when either is absent.
- Interface names, file formats and cryptographic parameters appear here because the PRD fixes them as public contracts. The PRD's internal component design is input to planning, not a requirement.
- The project constitution is an unfilled template, so it adds no constraints.

### Out of scope

- Copying build records, artifacts or workspaces.
- Converting jobs to Job DSL or JCasC.
- Moving agents, clouds, global configuration or credential stores.
- Installing plugins.
- Two-way synchronisation.
