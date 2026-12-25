# Feature Specification: Git-Backed Collections

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Git-Backed Collections PRD v0.6, targeting Outline 1.14.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read the runbook from Git (Priority: P1)

Priya connects the Platform Runbooks collection to the team’s repository. Marco can then correct a runbook through a pull request without joining Outline. Support sees the correction in the page it already uses.

**Why this priority**: This replaces manual imports and gets repository changes to readers.

**Independent Test**: Connect a private GitLab repository in From Git only mode, merge a change to a nested runbook, and inspect the open page and its history.

**Acceptance Scenarios**

1. **Given** Priya manages the collection, **when** she tests a deploy-token clone URL and saves the link, **then** she sees webhook setup details and the selected folder’s pages appear at their corresponding locations.
2. **Given** Marco has no Outline account, **when** his change lands on the linked branch, **then** the open page updates and its revision identifies Marco as the Git author.
3. **Given** a starred page with comments, **when** Marco moves its file with its resource reference intact, **then** the same page appears under the new parent with its history, comments, star and inbound links intact.

### User Story 2 - Send an incident correction to Git (Priority: P1)

Sam edits a runbook during an incident. Engineers reading the repository can find the same correction and identify Sam in Git history.

**Why this priority**: Two-way editing lets support maintain the same documentation as engineering.

**Independent Test**: With a two-way link, publish, edit and move a page, then compare its file and history with the Outline page.

**Acceptance Scenarios**

1. **Given** several edits to one page within a minute, **when** the changes reach Git, **then** the file contains the latest edit in the batch and the commit credits its editor.
2. **Given** an unseen Git edit to the same file, **when** Sam’s version reaches Git, **then** the original Git content survives, a sibling file holds Sam’s version, and the page shows a conflict notice.

### User Story 3 - Find the source and diagnose a failed sync (Priority: P2)

Rui follows the collection badge to the source. A repository maintainer uses the same panel to distinguish an invalid token from an incorrect repository address.

**Why this priority**: Readers need provenance and maintainers need actionable feedback.

**Independent Test**: Open a shared collection as a visitor after a failed run and compare the panel with the failed request.

**Acceptance Scenarios**

1. **Given** a public collection share, **when** Rui opens its badge, **then** he can find the branch, last successful commit, recent runs and webhook address.
2. **Given** a provider or proxy error, **when** a reader opens the panel, **then** the request destination, status and safe response detail identify the failure without revealing credentials or private page content.

### User Story 4 - Transfer responsibility for a collection (Priority: P2)

Dana controls availability across the workspace. Priya can hand maintenance to another manager without reimporting the collection.

**Why this priority**: Collections need continuity when maintainers leave.

**Independent Test**: Suspend the link owner, deliver a repository change, take over as another manager and unlink.

**Acceptance Scenarios**

1. **Given** a suspended owner, **when** an authorized repository change arrives, **then** sync continues with the historical owner identified and the suspended user’s workspace access remains revoked.
2. **Given** another manager takes over, **when** they rotate the token and unlink during pending work, **then** ownership reflects the transfer, syncing stops on unlink and imported pages remain available.
3. **Given** Dana disables Git sync, **when** a push or Outline edit occurs, **then** neither side receives a sync change and collection content remains readable.

### Edge Cases

- A repeated delivery or an older delivery after a newer one must neither duplicate a revision nor revert the collection. A failed run must retain the last successful commit and allow retry.
- A file removed and added under a new name in one push must be matched before any archival. Duplicate or foreign resource references must produce an error without changing the referenced pages.
- An unsigned notification, an incomplete change list or a branch history rewrite requires checking the repository’s current branch state before changing content. A notification alone cannot authorize an archive.
- A failed image download must identify the affected file in the run. A retry must reuse the associated document.
- A conflict copy and a commit created by Outline must not start a cycle of new documents or commits.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Workspace admins control Git sync in Settings → Features. At general availability it defaults on for existing and new workspaces. Disabling it stops transfers and link creation.
- **FR-002** Only collection managers, including collection creators with Manage access, may link, test, reconfigure, rotate credentials, take over or unlink through Collection → Settings → Git. Ordinary Outline edits remain subject to document and collection permissions.
- **FR-003** A collection accepts one HTTPS repository, branch and folder. Offer GitHub, GitLab, Gitea and Other Git server, including compatible self-hosted servers. Default the folder to `docs/` and direction to Two-way. Accept separate personal, deploy or app tokens and pasted URLs containing deploy credentials. Require read access for import and write access for two-way sync.
- **FR-004** Test connection contacts the selected repository and reports inline success or failure with status and safe response detail, including recognizable proxy errors. A reachable private Git host works without a per-host Outline configuration change. Repository credentials are protected at rest and omitted from displayed URLs, diagnostics and logs.
- **FR-005** Saving a link starts a full import at branch head and shows its unique webhook URL and, for the three named providers, a manager-visible webhook secret.
- **FR-006** Recognize named provider push notifications by their event headers and validate the corresponding signature or token against the configured link. Accept headerless, unsigned generic notifications as prompts to check the configured repository. Ignore other branches.
- **FR-007** Process pushes in order for each link. Use commit change lists to select added or modified files at the push’s final commit and archive confirmed removals. For generic before/after notifications compare the commits. Limit reads and changes to the linked folder and its supported content.
- **FR-008** Import Open Knowledge Format (OKF) Markdown, using the front matter title and folder hierarchy. A folder’s index.md supplies its parent page. A resource URL identifies an existing document only within the linked collection and workspace. Match previously imported files by path when identity is absent. Create a page for an unmatched file without a resource. Apply updates live to open editors.
- **FR-009** Resolve relative image paths at the document’s commit and copy eligible absolute image URLs into Outline attachments so the imported page survives loss of its source. External image references cannot grant access to private network resources.
- **FR-010** Attribute each changed page to its commit author across revisions, last editor, activity and notifications. Match a member by exact case-insensitive workspace email. Otherwise credit the link owner and label the change “via Git” with the commit author’s name. Preserve Git provenance for matched authors too. Attribution grants no privileges to the named author.
- **FR-011** On two-way links, publishing, editing or moving a document writes its OKF file, including its resource URL, at the corresponding Git path. A move removes the former path. Group edits into at most one outbound commit per document per 60 seconds. Use the latest included editor’s name and email as author and “Outline” as committer.
- **FR-012** If the destination changed since its last sync, preserve it, write the Outline version beside it as `<name>.outline-conflict.md` and show the document conflict notice. Preserve earlier unresolved copies if the same conflict recurs.
- **FR-013** All collection readers, including public share visitors, see “Synced with Git”, a credential-free repository URL, branch, last synced commit and time, and Open in Git. The panel includes the owner, recent runs, webhook URL and last error with sanitized request and response context. Existing repository access controls govern Open in Git.
- **FR-014** A manager can change branch, folder or direction, rotate the token, or take ownership. Suspension or departure revokes the owner’s personal access, including API keys and connected apps. Existing sync may continue solely within its collection under the established link authorization, with the historical owner shown until takeover. Unlinking immediately prevents further transfers, including pending work, and preserves documents.
- **FR-015** Record link creation, update, deletion and run events as gitSync.created, gitSync.updated, gitSync.deleted and gitSync.run. Run records include link, commit, file count, duration, direction and outcome. Record normal document activity per changed page. Operators can measure linked collections per workspace, daily commits by direction, push latency and conflicts per 1,000 syncs. Errors identify the link, provider and sanitized failing request.
- **FR-016** From Git only mode makes linked document content and structure read-only in Outline while allowing readers to comment according to their existing permissions. The initial import is visible in Settings → Import with progress and outcome.

### Key Entities

- **Collection link** — Connects one collection to one repository location and records its owner, direction, credentials and last successful commit.
- **Linked document** — An Outline page associated with an OKF path and stable resource URL, with revision history and source attribution.
- **Sync run** — A transfer for one link with a source, affected files, outcome and timing. It can report a failure or an unresolved conflict.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** For successful, conflict-free changes with both services available, a reader sees matching content within one minute of the push or Outline edit. Median push-to-Outline latency is below 15 seconds.
- **SC-002** Fewer than two conflict copies occur per 1,000 syncs in the rollout cohort. In every tested conflict both authors’ versions remain recoverable.
- **SC-003** Across all four provider options a manager can complete setup, import a nested page and receive a subsequent correction by a contributor without an Outline account. The private-network setup requires zero Outline configuration changes.
- **SC-004** In acceptance tests every resource-preserving rename retains page identity, every tested author mapping displays the expected credit, and every cross-collection reference leaves the other collection untouched.
- **SC-005** A public reader can locate the source commit and a maintainer can distinguish an access failure from a bad address using the panel alone in both diagnostic scenarios.

## Assumptions

- Git is authoritative for content in From Git only mode. One folder per collection, a fixed 60-second outbound batching window measured from the first pending edit, and visible initial import progress resolve the PRD’s four open questions. Later edits do not postpone the deadline.
- The link owner authorizes collection-scoped work at setup. Continued sync after offboarding depends on valid repository credentials independent of the former owner’s Outline login. Author email is commit metadata, not proof that a workspace member personally performed an edit.
- Private Git support assumes network reachability and an intended Git service. Unsigned hooks carry no authority beyond requesting reconciliation. Public diagnostics show sanitized excerpts sufficient to identify the error.
- Initial import preserves unrelated existing pages. Reconfiguring the source starts a fresh import and preserves previously imported pages absent from the new source. Resuming after workspace disablement reconciles changes from the last successful sync.
- Delivery depends on existing OKF import/export, attachments, live editing, collection sharing and compatible repository access. Comments, reactions, permissions, LFS, submodules, other non-Markdown files except images, conflict resolution UI and changes to existing unfurl integrations are outside v1.
- Rollout targets internal GitHub dogfood, a flagged design-partner beta on January 5, 2027, feature freeze on February 19 and cloud and self-hosted general availability on March 16 in 1.14.
