# Feature Specification: Git-Backed Collections

**Feature Branch**: Existing checkout (detached HEAD)

**Created**: 2026-12-11

**Status**: Draft

**Input**: Git-Backed Collections PRD v0.6

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import documentation (Priority: P1)

A collection manager connects a repository folder so readers can use the project's documentation in Outline.

**Why this priority**: A successful first import replaces manual copying and establishes the linked collection.

**Independent Test**: Link a reachable private Git repository with nested docs and images, then verify the imported tree and initial sync status.

**Acceptance Scenarios**:

1. **Given** a manager and valid repository credentials, **When** they test and save a link, **Then** the test succeeds inline, setup details appear, and the branch head imports into the collection.
2. **Given** an invalid credential or a failing server, **When** the manager tests the connection, **Then** the panel shows the status when available and a safe diagnostic.
3. **Given** a reader without Manage access, **When** they try to configure the link, **Then** permission is denied.

---

### User Story 2 - Publish documentation from Git (Priority: P1)

A repository contributor updates shared documentation by pushing to the linked branch, even without an Outline account.

**Why this priority**: Engineers and community contributors can keep their existing review process.

**Independent Test**: Push a file addition, a move with a preserved resource URL, and a removal, then verify the resulting documents, live editor state, and history.

**Acceptance Scenarios**:

1. **Given** an active link, **When** verified pushes arrive in succession, **Then** the collection reflects them in order and reads changed files at their respective commits.
2. **Given** a file rename with the same valid resource URL, **When** the change syncs, **Then** the same document moves and retains its history, comments, stars, and inbound links.
3. **Given** a commit from an external contributor, **When** it syncs, **Then** history credits their name via Git. A verified workspace identity is credited as that member.
4. **Given** an unauthenticated notification, an unrelated branch, or a resource reference outside the linked collection, **When** the change is evaluated, **Then** it cannot mutate documents outside its authorized scope.

---

### User Story 3 - Publish Outline edits to Git (Priority: P1)

An Outline editor makes a documentation change and sees it reach the repository with their name on the commit.

**Why this priority**: Support and other teams can contribute through Outline during their normal work.

**Independent Test**: Publish, edit repeatedly, and move a document on a two-way link, then simulate a concurrent edit to its Git file.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** an editor publishes, edits, or moves a document, **Then** Git receives its current OKF content and path with editor attribution.
2. **Given** a concurrent Git change, **When** Outline sends its edit, **Then** the Git version survives, a conflict copy is committed, and the editor sees a notice.
3. **Given** a From Git only link, **When** an Outline user attempts to edit synced content, **Then** the edit is blocked and Git remains the editing source.

---

### User Story 4 - See sync status and manage ownership (Priority: P2)

Readers see where docs come from, managers can fix sync problems, and workspace admins can stop sync.

**Why this priority**: Visible status and ownership give teams a way to diagnose failures and resume work after offboarding.

**Independent Test**: View a shared collection as a visitor, diagnose a failed run as a manager, and suspend and replace the link owner.

**Acceptance Scenarios**:

1. **Given** a publicly shared collection, **When** a visitor opens it, **Then** they see safe repository and sync information with an Open in Git link.
2. **Given** a failed run, **When** a reader opens sync status, **Then** they see a safe summary. A manager can open sanitized diagnostics and view webhook setup details.
3. **Given** a suspended or removed owner, **When** another manager takes over and validates the link, **Then** the link resumes under the new owner. Unlinking leaves the imported documents available.

### Edge Cases

- A replayed push or retry must not duplicate documents, revisions, or outbound commits. Git-originated writes must not echo back to Git.
- A file touched several times in one push uses its final state at the push head. A renamed file is matched before processing removals. Files outside the linked folder are ignored.
- A missing push range or force push that cannot be applied safely produces a visible sync failure and leaves the last successful position intact. A manager can retry from the current branch head.
- Duplicate resource identities, an invalid resource URL, and paths that resolve outside the linked folder must be rejected without changing unrelated documents.
- Rapid repeated conflicts retain earlier copies if the default conflict filename is occupied. Failed runs must not claim the relevant changes were synced.
- Disabling the workspace feature, unlinking, or losing the owner's active Manage permission prevents queued and in-flight work from making further changes once the revocation takes effect.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to enable or disable Git sync in Settings → Features. At general availability the setting defaults to enabled for new and existing workspaces.
- **FR-002**: A collection manager MUST be able to link one HTTPS repository, branch, and folder in Collection → Settings → Git. Supported choices are GitHub, GitLab, Gitea, and Other Git server with a compatible service. The folder defaults to `docs/` and the direction defaults to Two-way. Outline MUST accept personal, deploy, or app credentials with the permissions required for the selected direction, including credentials supplied in a clone URL.
- **FR-003**: Managers MUST be able to test access before saving. The test MUST show success or a failure summary with status when available and sanitized, bounded response details. Connections to approved private Git hosts MUST work from Outline deployments that can reach them, within an administrator-authorized destination scope. Repository and image requests MUST stay within their authorized destinations, including redirects. Credentials MUST be protected at rest and excluded from displayed URLs, run history, diagnostics, and logs.
- **FR-004**: Saving MUST provide manager-only webhook setup details and start a full import from the branch head. An initial import MUST show progress and outcome in the sync panel, including for large repositories.
- **FR-005**: The collection header and public share MUST show a “Synced with Git” badge with a safe repository URL, branch, last successful commit and time, and Open in Git link. The badge MUST open a panel with recent runs and a safe last-error summary. Only managers can view webhook setup details and sanitized request and response diagnostics. Webhook secrets are available only to managers for setup or rotation.
- **FR-006**: Each link MUST accept push notifications authenticated for its configured provider or with a link-specific credential for generic hooks. The link identifier alone grants no authority. Outline MUST ignore other branches and apply verified pushes in order per link. Before changing documents it MUST confirm that the commit belongs to the configured repository and branch history and use repository-verified file changes for that commit range. With no file list, Outline MUST determine changes from the verified before and after commits. Incremental runs MUST process only changed files within the configured folder.
- **FR-007**: Inbound sync MUST interpret OKF title and Markdown content, use folders to determine nesting, and use `index.md` as the folder's parent document. Files without a resource URL are matched by existing path or added as new documents. A valid resource URL for an existing document in the linked collection MUST preserve its identity on updates and moves. Removed tracked files MUST archive their documents, except when the same document moved in that change.
- **FR-008**: Inbound changes MUST appear in open editors and honor the link owner's current collection authority. Relative images MUST be imported from the same repository commit. Absolute images MUST be copied as attachments when their destinations are permitted. If an image cannot be imported, the document text MUST still sync and the run MUST report the attachment failure.
- **FR-009**: Revisions, last-edited attribution, activity, and notifications MUST identify the commit author as a workspace member only when the author's identity is verified and matches that member's email. Otherwise they MUST show the link owner as the acting account and the supplied author name labelled via Git. Attribution never grants permissions.
- **FR-010**: For two-way links, publishing, editing, or moving a document MUST send its current OKF content and path to Git. Each file written MUST carry the document's resource URL. The commit MUST credit the Outline editor by name and email and identify Outline as committer. Multiple changes MUST be batched to at most one outbound commit per document per 60 seconds. From Git only links MUST block Outline edits to synced content while preserving existing reading and commenting permissions.
- **FR-011**: If Git changed the target file after the last sync, Outline MUST retain the Git version, commit the Outline version beside it as `<name>.outline-conflict.md` or a unique variant, and show a document notice. The copy MUST never reimport as an update to the original. Conflict merging is outside v1.
- **FR-012**: The panel MUST show the link owner. A manager MUST be able to edit branch, folder, and direction, rotate credentials, take over, or unlink. Unlinking MUST stop sync immediately and retain documents. Suspension, removal, or loss of Manage permission MUST pause syncing until an active manager takes over and validates the connection. Collection access and public sharing continue to follow Outline permissions.
- **FR-013**: Outline MUST record link creation, updates, deletion, and sync runs with link, commit, changed-file count, duration, and outcome where applicable. It MUST preserve normal document activity and record safe failure context with link and provider. Workspace reporting MUST support linked collection counts, inbound and outbound commit counts per day, latency, and conflict rate.
- **FR-014**: Git sync MUST cover Markdown documents and images only. Comments, reactions, permissions, Git LFS, and submodules are excluded. Existing Git unfurl integrations continue their current behavior. Design-partner availability precedes the planned cloud and self-hosted 1.14 release.

### Key Entities *(include if feature involves data)*

- **Git link** — One collection's relationship to a repository, branch, and folder, with direction, owner, protected credentials, and sync status.
- **Sync run** — Initial import, inbound push, or outbound change with commit, timing, affected files, result, and safe diagnostics.
- **Synced document** — Outline document associated with an OKF path and a stable resource identity.
- **Conflict copy** — Preserved Outline version associated with the affected document and Git file.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from a verified push to the changed document appearing in Outline is under 15 seconds. Routine incremental changes in either direction converge within 60 seconds of the push or first pending Outline edit under normal service conditions.
- **SC-002**: Fewer than two conflict copies are created per 1,000 completed syncs during the design-partner beta. Every deliberately induced concurrent-edit test preserves both versions.
- **SC-003**: At least 90% of design-partner managers with working credentials and a reachable repository can complete link setup and see their first import without staff assistance.
- **SC-004**: In acceptance testing, every valid rename retains document identity and history, every verified Git contributor can publish without an Outline account, and every tested public view or revoked-owner path preserves its expected access boundary.

## Assumptions

- From Git only is read-only for synced document content. V1 supports one folder per collection. Initial import progress lives in the sync panel rather than Settings → Import.
- The 60-second debounce is a maximum batching window measured from the first pending change. Flush early enough to meet the convergence target in normal conditions.
- For an existing collection, the first import updates verified matches and adds new documents. Archiving is limited to files previously tracked by the link. Branch or folder changes revalidate and reconcile from the new head without archiving unrelated documents.
- Offboarding takes precedence over continuing sync under a former owner's identity. Only active managers can own a running link, and unverified commit emails do not establish member identity. Private hosting assumes network reachability and administrator approval of the intended destinations.
- Generic hooks require authentication. Public and reader views receive safe status and diagnostic summaries. Managers receive sanitized diagnostic detail and webhook setup information.
- The PRD targets a flagged beta on 5 January 2027 and general availability on 16 March 2027. Existing OKF round-trip behavior, live editor updates, attachment handling, and collection sharing are dependencies.
