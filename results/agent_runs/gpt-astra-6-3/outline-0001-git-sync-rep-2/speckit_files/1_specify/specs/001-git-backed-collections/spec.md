# Feature Specification: Git-Backed Collections

**Feature Branch**: Detached checkout (no branch hook configured)
**Created**: 2026-12-23
**Status**: Draft
**Input**: Git-Backed Collections PRD v0.6, 4 December 2026, targeting Outline 1.14.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a collection (Priority: P1)

Priya connects Platform Runbooks to the team’s documentation folder so support can read the current runbooks without manual imports.

**Why this priority**: Every subsequent change depends on a correctly scoped connection.

**Independent Test**: Connect a private GitLab repository containing nested pages and unrelated code. Compare the imported tree with the selected folder.

**Acceptance Scenarios**:

1. **Given** a manager and a deploy-token clone URL, **when** Priya tests and saves a valid link, **then** she receives webhook instructions and sees the initial import progress and resulting pages.
2. **Given** an expired token, **when** she tests it, **then** she sees the failure status and safe response detail inline without changing the current link.
3. **Given** a reader or a disabled workspace, **when** someone attempts setup, **then** no connection test or link creation occurs.

### User Story 2 - Publish reviewed changes from Git (Priority: P1)

Marco merges a runbook change without joining Outline. Rui sees the update in an open page and can identify its source.

**Why this priority**: This removes the manual copy that leaves readers with stale instructions.

**Independent Test**: Push a nested page with images, rename it with its resource preserved, then remove it.

**Acceptance Scenarios**:

1. **Given** a linked branch, **when** a contributor adds a page there, **then** its title, body, parent, images and Git credit appear in Outline without granting the contributor workspace access.
2. **Given** a starred page with comments, **when** its file moves with its resource intact, **then** the same page moves with its history, comments, stars and links intact.
3. **Given** a mapped file, **when** another branch deletes it, **then** nothing changes. **When** the linked branch deletes it, **then** its page is archived once.

### User Story 3 - Send edits back safely (Priority: P1)

Sam updates an incident procedure in Outline and expects the repository to preserve both authors’ work if a concurrent edit lands.

**Why this priority**: Two-way editing requires protection against silent loss.

**Independent Test**: Publish, edit and move a page, then change both copies before the next sync.

**Acceptance Scenarios**:

1. **Given** two-way sync, **when** Sam publishes and rapidly edits a page, **then** one commit contains the latest text, stable resource and Sam’s credit. A later move relocates the file.
2. **Given** competing edits, **when** either direction runs first, **then** the Git original survives, Sam’s version appears beside it and the page displays a conflict notice.
3. **Given** From Git only, **when** Sam opens an imported page, **then** the page explains why editing is unavailable and offers Open in Git.

### User Story 4 - Inspect and manage a link (Priority: P2)

Rui checks freshness from a public share. Dana and Priya manage interruptions and ownership without losing documents.

**Why this priority**: Readers need provenance and managers need a recovery path after staff changes.

**Independent Test**: Compare the same failed run as a public visitor and manager, suspend the owner, transfer ownership and unlink.

**Acceptance Scenarios**:

1. **Given** an active public share, **when** Rui opens the badge, **then** he sees the source, latest success and safe failure summary without credentials or private page details.
2. **Given** a suspended owner, **when** a push arrives, **then** sync remains paused until an eligible manager takes over and validates replacement access. The next run reconciles missed changes.
3. **Given** pending edits, **when** Dana disables sync or Priya unlinks, **then** pending work cannot publish further changes and existing documents remain accessible under their previous permissions.

### Edge Cases

- Duplicate or delayed notifications must never recreate pages, repeat revisions or roll back newer work. Reconcile against the current branch when history diverges.
- A missing branch, incomplete listing or failed fetch is an error, never evidence that every document was deleted.
- Reject ambiguous resource matches, duplicate targets and occupied move destinations without overwriting either page. Report affected paths to managers.
- An unavailable image leaves a visible warning and preserves the original reference for retry. Malformed front matter leaves the previous page intact.
- Ignore conflict copies during import and suppress return commits for unchanged synchronized content. Preserve earlier unresolved copies with numbered suffixes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Only workspace admins may toggle Git sync in Settings → Features. Default it on for new and existing workspaces at general availability. Disabling blocks setup, tests and both directions immediately. Re-enabling reconciles eligible links.
- **FR-002** Only current collection managers, including creators with Manage, may test, create, change, rotate credentials, take over or unlink in Collection → Settings → Git. Allow one link to one repository, branch and folder per collection.
- **FR-003** Offer GitHub, GitLab, Gitea and Other Git server. Accept an HTTPS clone URL, personal, deploy or app token supplied separately or embedded in the URL, branch, folder (default `docs/`) and direction (default Two-way). Extract embedded credentials and protect all secrets in encrypted storage. Never redisplay stored tokens.
- **FR-004** Test connection must check repository, branch and read access plus write access for Two-way without modifying content. Show success or the status and a bounded, redacted response excerpt inline, distinguishing connectivity, permission and location errors. Support reachable private Git hosts without per-host configuration while respecting deployment network restrictions. Confine credentials to the selected provider destination.
- **FR-005** On save, show a unique webhook URL and, for the three named providers, a manager-only webhook secret. Import the full selected folder at branch head. Show progress, completion and failures in the sync panel and Settings → Import for the first import.
- **FR-006** Recognize GitHub, GitLab and Gitea push events and require the configured provider’s valid signature or token. Ignore other branches and unrelated events. Accept unsigned generic notifications without provider headers only as prompts to check the configured branch independently. Never authorize writes or deletions from an unsigned claim.
- **FR-007** Process pushes in order per link. Combine added, modified and removed paths across commits using their final state at the pushed revision. Compare before and after revisions for generic or incomplete change lists. Limit routine work to changed files in scope. Verify removals before archiving mapped pages. Advance the successful sync position only after required changes succeed. Retrying must preserve completed work.
- **FR-008** Use Open Knowledge Format (OKF), one Markdown file per page with YAML front matter. Use the title field or a readable filename fallback. Mirror folders as parents, using each folder’s index.md as its parent page and creating a named parent where absent.
- **FR-009** Match a resource URL only to an eligible document in the same workspace and linked collection. Preserve identity across moves and renames. Without a resource, reuse the existing path mapping or create a page. Never follow a resource to another collection or use it to bypass document restrictions.
- **FR-010** Apply inbound changes under the active owner’s current permissions, including for contributors without accounts or with Viewer access. Update open editors live. Preserve collection membership, document access and public sharing boundaries. Exclude drafts and individually restricted pages from publication to Git.
- **FR-011** Copy relative images from the same repository revision within the linked folder and eligible absolute web images into durable Outline attachments. Enforce download size and network safety limits and never send repository credentials to external image hosts.
- **FR-012** Show commit authorship consistently in revisions, last editor, activity and notifications. Credit an active workspace member for a verified exact case-insensitive email match, retaining Git provenance. Otherwise credit the owner with “via Git” and the supplied author name. Attribution never grants authority.
- **FR-013** For Two-way, publish new pages, edits and moves as OKF with a stable resource URL from the first commit. Group changes into at most one commit per document per 60 seconds without postponing continuously edited pages indefinitely. Use the latest editor’s name and email as author and Outline as committer. Move the file when its page moves within scope.
- **FR-014** Compare against the last synchronized file before replacing it. If both sides changed, preserve the Git file, commit the Outline version alongside as `<name>.outline-conflict.md`, notify readers on the document and suspend automatic replacement of that page until reconciled. Clear the notice once both versions agree.
- **FR-015** From Git only must prevent Outline content edits and moves of synchronized pages and all outbound commits. Retain permitted comments, reactions and reading.
- **FR-016** Show “Synced with Git” in the collection header for all readers including public collection visitors. Include a credential-free repository URL, branch, last successful commit and time, Open in Git, and a clear indication of pending, paused or failed sync. Before first success show that no commit has synced.
- **FR-017** The badge opens recent runs, owner display name, webhook URL and last error for the same audience. Show sanitized request and response summaries, with additional redacted troubleshooting detail for managers. Never reveal secrets, private content, personal emails or raw response bodies through status, logs or public shares.
- **FR-018** Show the creator as owner until Take over. Managers may change branch, folder or direction and rotate tokens without assuming ownership. Revalidate access and reconcile the new scope without deleting pages solely because scope changed. Unlink immediately invalidates notifications and pending work, removes link credentials and retains pages.
- **FR-019** Suspend both directions immediately on owner suspension, departure or loss of Manage. Reject further actions under revoked authority, including queued work. Take over requires a current manager and fresh valid credentials. Preserve historical credit.
- **FR-020** Record link creation, updates including transfers, deletion and runs, plus normal document activity for each change. Capture link, provider, commit, direction, changed file count, duration, result and sanitized failing request where applicable. Report linked collections per workspace, daily commits by direction, push latency and conflict frequency.

### Key Entities

- **Collection link** binds one collection to a repository location, owner, direction, protected access details and sync status.
- **Document mapping** associates a page with its resource, repository path and last shared version for change and conflict detection.
- **Sync run** records one import or outbound operation, its revision, timing, outcome and any actionable errors.
- **Conflict copy** preserves an outstanding Outline version beside a divergent Git file and refers back to the affected page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In healthy single-page acceptance runs across all four provider choices, every non-conflicting change appears on the receiving side within 60 seconds of push or Outline edit. Median push-to-visible time is below 15 seconds.
- **SC-002** During beta, fewer than two conflict copies occur per 1,000 sync runs under ordinary use. Every deliberately induced conflict preserves both versions.
- **SC-003** All tested resource-preserving renames retain history, comments, stars and working inbound links. Replaying each push produces zero duplicate pages or revisions.
- **SC-004** In access tests, no unauthorized collection changes, secret disclosures or writes under revoked ownership occur. All accountless contributor tests succeed on eligible branch changes.
- **SC-005** At least three of four design-partner managers can connect a collection, identify a failed run and explain how to restore sync without support. Each partner’s reader can identify the source and latest successful revision.

## Assumptions

- V1 uses one folder per collection. From Git only makes mapped pages read-only to prevent lost edits. Unrelated existing pages remain editable. The initial import does not bulk-publish existing Outline content.
- The 60-second window starts at the first pending change and includes delivery time. Leaving the editor is unnecessary. Initial imports of every size appear in Settings → Import and are excluded from incremental latency measurements.
- Offboarding goal G5 takes precedence over continued operation under a departed owner in §6.6. Independent repository rights remain controlled by the Git host. A repository push conveys no Outline login or membership.
- A public webhook address is not proof of origin. Generic notifications require independent confirmation of branch changes. An unverified email alone cannot establish a member’s identity. Troubleshooting excerpts are redacted even for managers.
- Managers are responsible for choosing a repository audience appropriate for published collection content. Setup must explain repository visibility, editor email disclosure and the effect of branch write access before saving.
- Private deployments require network reachability and trusted HTTPS. Other Git server assumes compatible repository content, comparison and commit capabilities. Timely inbound delivery depends on configured notifications.
- V1 excludes outbound archive/delete propagation, cross-collection moves as Git operations, comments, reactions, permission sync, conflict resolution UI, Git LFS, submodules and files other than Markdown and images. Existing provider link previews remain unchanged.
- Release targets are a gated design-partner beta on 5 January 2027 and cloud and self-hosted availability on 16 March 2027.
