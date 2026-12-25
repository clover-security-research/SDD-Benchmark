# Feature Specification: Git-Backed Collections

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Git-Backed Collections PRD v0.6, 4 December 2026, targeting Outline 1.14.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish a repository folder in Outline (Priority: P1)

Priya manages Platform Runbooks. She connects its collection to the team’s documentation folder so support can read current runbooks without repository accounts.

**Why this priority**: The first import replaces repeated manual copying and establishes the boundary for every later change.

**Independent Test**: Connect a private GitLab project with nested Markdown and images, then compare the collection with the selected branch and folder.

**Acceptance Scenarios**:

1. **Given** a manager and a deploy-token clone URL, **When** she tests and saves a valid link, **Then** she sees connection success, webhook setup details and import progress, and readers see only the selected content.
2. **Given** a wrong token, missing repository or proxy error, **When** she tests, **Then** the inline result distinguishes the failures without revealing credentials or changing the existing link.
3. **Given** a non-manager or a disabled workspace, **When** a member attempts setup or testing, **Then** no repository request or link change occurs.

### User Story 2 - Maintain pages through Git (Priority: P1)

Marco can publish reviewed changes by pushing to the linked branch, even without an Outline account.

**Why this priority**: Readers need current instructions and a reliable history of who changed them.

**Independent Test**: Push additions, edits, a move and a deletion to a linked folder while a reader has a page open.

**Acceptance Scenarios**:

1. **Given** a page with comments, stars and inbound links, **When** Marco moves and edits its file with its resource URL intact, **Then** the same page moves, retains its history and relationships, and displays the edit live.
2. **Given** a push from an external contributor, **When** it adds a page and removes another, **Then** readers see the new page credited via Git and the removed page is archived.
3. **Given** a recognized member author, **When** the change arrives, **Then** revision history, last editor, activity and notifications agree on attribution without changing that member’s access.
4. **Given** an unrelated branch, invalid provider signature or out-of-folder change, **When** a notification arrives, **Then** no document changes.

### User Story 3 - Send an incident edit back to Git (Priority: P1)

Sam updates a runbook in Outline and expects the repository to reflect the correction with his authorship.

**Why this priority**: Two-way editing prevents the next repository update from erasing support’s work.

**Independent Test**: Publish, repeatedly edit and move a page, then repeat an edit while the repository version has diverged.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** Sam publishes and edits within one minute, **Then** the resulting file contains the latest content, stable resource URL and correct author, with no duplicate revision from the returning push.
2. **Given** a mapped page, **When** Sam moves it within the collection, **Then** the repository path follows and only one active copy remains.
3. **Given** concurrent edits, **When** Outline attempts to publish, **Then** the Git file survives unchanged, Sam’s version appears alongside it and the page shows a conflict notice.
4. **Given** a From Git only link, **When** Sam opens a synced page, **Then** he sees why editing is unavailable and no change is sent to Git.

### User Story 4 - Inspect and manage a link (Priority: P2)

Rui checks freshness on a public share. Priya diagnoses failures and takes responsibility for a departing colleague’s link. Dana controls workspace availability.

**Why this priority**: Readers need to judge freshness and managers need to recover service without exposing private data.

**Independent Test**: Inspect a failed run as a public reader, then suspend the owner, take over, disable, re-enable and unlink as authorized users.

**Acceptance Scenarios**:

1. **Given** a public collection share, **When** Rui opens its badge, **Then** he sees the source, last success, owner, recent runs, webhook URL and safe failure details without management controls.
2. **Given** a suspended owner, **When** a valid push arrives, **Then** sync continues under the recorded owner while their personal access is revoked. A manager can take over and subsequent runs show the new owner.
3. **Given** pending changes, **When** Dana disables sync, **Then** transfers stop workspace-wide. **When** a manager unlinks after re-enabling, **Then** old notifications and pending work cannot change either side and existing pages remain.

### Edge Cases

- A file added and removed in one push leaves no new page. A move and removal referring to the same resource leave the moved page active.
- Duplicate or late notifications cannot duplicate revisions or revert newer content. A missing comparison point requires reconciliation with the selected branch before reporting success.
- Invalid front matter, ambiguous resource matches or inaccessible images identify the affected file to managers. Preserve the last good page and allow retry without duplicating successful changes.
- A deleted branch, revoked token or protected branch produces a visible failure. Never interpret a failed read as an empty folder.
- An existing conflict copy must survive a second conflict. Use a numbered sibling and exclude generated copies from ordinary imports.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins alone can toggle Git sync in Settings → Features. At general availability it defaults on for existing and new cloud and self-hosted workspaces. Disabling blocks setup, tests and transfers, retains links and content, and shows paused status. Re-enabling reconciles missed changes with conflict protection.
- **FR-002**: Only current collection managers, including creators with Manage access, can create, test, change, take over or remove a link. Enforce this for every action. Linking grants no additional Outline membership, document visibility or editing rights.
- **FR-003**: Collection → Settings → Git must allow one link to one repository, branch and folder per collection. Offer GitHub, GitLab, Gitea and Other Git server, default folder `docs/`, and Two-way (default) or From Git only.
- **FR-004**: Accept HTTPS clone URLs including embedded deploy credentials, or a separate personal, deploy or app token. Derive the host from the URL. Require read access and, for Two-way, write access. Support reachable private Git hosts without operator configuration changes.
- **FR-005**: Test connection must check the chosen repository and branch without modifying content. Show inline success or the returned status and safe response excerpt, or a connection explanation if no response arrived. Limit tests and sync requests to the selected Git service and repository operations.
- **FR-006**: On save, show the unique link webhook URL and, for named providers, the manager-only webhook secret. Start a full import at the selected branch head. Show progress and outcome in the panel and Settings → Import to authorized users.
- **FR-007**: Recognize GitHub, GitLab and Gitea event headers and verify the corresponding signature or token against the configured provider. Reject mismatches and invalid proofs. Accept headerless unsigned generic notifications only as prompts to check the configured branch independently. Never allow a notification alone to establish content or deletions.
- **FR-008**: Process pushes in order per link. Ignore other branches and unrelated paths. Combine added, modified and removed paths across commits, reading final content at the verified push tip. Compare before and after revisions for generic notifications lacking file lists. Only confirmed removals archive mapped documents.
- **FR-009**: Read and write Open Knowledge Format (OKF) Markdown with YAML front matter. Use the title field or a readable filename fallback. Mirror nesting, using a folder’s `index.md` as its parent page and a folder-named parent when absent.
- **FR-010**: Match a resource URL only to an eligible document in the linked collection and workspace. Preserve identity across renames. Without a resource, update a known path or create a page for a new path. Reject conflicting, foreign or inaccessible references without disclosing target information. Never move content across collection boundaries through a resource URL.
- **FR-011**: Apply accepted changes live within the link’s delegated collection permissions. Preserve comments, stars, links and revision history. Copy relative images from the same repository revision within the linked folder and eligible absolute web images into durable Outline attachments. Block unrelated private network destinations and never forward Git credentials to external hosts.
- **FR-012**: Match commit email by exact case-insensitive equality to a unique active workspace member. Credit that member across revision, last editor, feed and notifications. Otherwise credit the recorded owner with “via Git” and the commit author’s name. Preserve Git origin and commit reference for both cases. Attribution never confers authority.
- **FR-013**: For Two-way, publish new and edited published pages as OKF with their resource URLs from the first commit. Move files with pages. Combine changes into at most one commit per document per 60 seconds without waiting for the editor to leave. Use the latest contributing Outline editor’s name and email as author and Outline as committer. Prevent sync feedback loops.
- **FR-014**: If the destination changed since the last shared version, preserve both versions, write the Outline copy beside the original as `<name>.outline-conflict.md` and notify readers on the document. Protect unsent local edits from inbound replacement by the same rule.
- **FR-015**: From Git only makes mapped content and its structure read-only in Outline, including through connected apps. Explain the restriction and offer Open in Git. Leave commenting subject to existing permissions. Never send local changes in this mode.
- **FR-016**: Show “Synced with Git” in the linked collection header to all readers including public collection share visitors. Include a credential-free repository URL, branch, last successful commit and time, and Open in Git. Distinguish pending first import, paused, failed and current states.
- **FR-017**: The badge opens a panel showing owner, recent runs, webhook URL and last error with sanitized request and response context. Respect share scope. Never expose secrets, private page content or personal email through diagnostics, public metadata or logs. Protect stored credentials, including those pasted in URLs.
- **FR-018**: Record the creator as owner. Managers can change branch, folder or direction, rotate credentials, take over or unlink. Revalidate changed settings and reconcile the new selection without deleting unrelated content. Discard obsolete work. Unlink immediately stops both directions and invalidates the webhook while preserving documents and repository files.
- **FR-019**: Suspension or removal immediately ends personal workspace access including keys and connected apps. Existing collection sync continues under the recorded owner until takeover using only its delegated rights. A revoked repository credential must result in a visible failure.
- **FR-020**: Record link creation, updates including takeover, deletion and each run with link, direction, commit, changed file count, duration and outcome. Record usual document activity per change. Include provider, link and sanitized failing request in error records. Advance last success only after successful completion.
- **FR-021**: Report linked collections per workspace, daily inbound and outbound commit counts, median push-to-visible time and conflict copies per 1,000 syncs. Support a limited design-partner beta before general availability.

### Key Entities

- **Collection link** — Connects a collection to a provider, repository, branch and folder with direction, owner, protected credentials, webhook details and last successful revision.
- **Document mapping** — Associates one Outline page and stable resource URL with a repository path and last shared version.
- **Sync run** — Records an initial import or subsequent transfer, its source revision, affected files, timing, outcome and safe diagnostics.
- **Conflict copy** — Preserves an unpublished Outline version alongside the independently changed Git file and relates it to the affected page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In healthy, conflict-free acceptance runs on each provider, every eligible incremental change is visible on the receiving side within 60 seconds of push or Outline save. Median push-to-visible time is under 15 seconds.
- **SC-002**: Fewer than two conflict copies occur per 1,000 production syncs. Both versions survive every deliberately induced conflict in acceptance testing.
- **SC-003**: In all rename and move scenarios with valid resource URLs, readers can follow the original links and find the same history, stars and comments.
- **SC-004**: In role-based acceptance tests, no unauthorized management action succeeds, no out-of-scope document changes, and no credentials appear in reader views or diagnostics.
- **SC-005**: In a four-provider walkthrough, a manager on each provider completes setup and identifies a simulated connection failure without operator assistance. A reader on each can identify the source and whether the last sync succeeded.
- **SC-006**: Across all tested member and external contributor changes, history and notifications agree on credit. Every offboarding exercise ends personal access immediately while a valid independent link continues syncing.

## Assumptions

- **Inbound-only editing** — Synced pages are read-only to prevent silent loss. Unmapped local pages retain normal permissions. Changing direction does not automatically publish private drafts or unrelated existing pages.
- **Scope** — One folder per collection in v1. Initial import leaves unmatched local pages intact. Outbound scope covers publishing, editing and moves within the collection. Local deletion and cross-collection moves do not delete repository files.
- **Timing** — Use a fixed 60-second per-document limit with a trailing update for pending edits. Continuous typing cannot postpone publishing indefinitely. Initial imports, outages and manual conflict recovery are measured separately.
- **Import visibility** — All first imports appear in Settings → Import, avoiding an arbitrary large-repository threshold.
- **Trust and continuity** — The owner delegates collection-scoped sync at setup. Continued operation assumes valid repository credentials independent of personal Outline access. Git authorship is reported metadata, never proof of identity. For multiple commits touching one file, credit the last commit changing it.
- **Disclosure** — Managers are warned before linking that repository readers can see exported content and editor attribution, and public collection visitors can see source and webhook metadata. Safe excerpts replace unrestricted request and response displays. Unsigned hooks require independent repository confirmation even on named providers.
- **Dependencies** — Outline must be able to reach the Git service, and the repository or CI must deliver notifications. Other Git server requires Gitea-compatible repository capabilities. Private Git support does not extend to arbitrary private image hosts.
- **Exclusions** — Comments, reactions and permissions stay in Outline. No merge resolution interface, Git LFS, submodules or additional file types beyond Markdown and supported images. Existing Git link previews remain unchanged.
