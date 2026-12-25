# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections` (no branch was created; the working copy is on a detached HEAD)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD: Git-Backed Collections (draft v0.6). Link an Outline collection to a folder in a Git repository (GitHub, GitLab, Gitea or a self-hosted Git server) and keep the two in sync both ways, using the Open Knowledge Format (Markdown with YAML front matter) on the Git side."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection to a Git folder (Priority: P1)

Priya manages the "Platform Runbooks" collection. From the collection's Git settings she picks a provider, pastes the repository URL, provides an access token (or relies on a token already contained in the pasted clone URL), chooses a branch, a folder (default `docs/`) and a direction (two-way by default, or from Git only), and runs **Test connection**. After saving, she sees the link's webhook URL and, for GitHub, GitLab and Gitea, a webhook secret to paste into the repository's webhook settings. Outline then imports the folder from the branch head.

**Why this priority**: Nothing else in the feature works without a link. A linked collection that imports its folder once is already useful (a read-only mirror of runbooks for support).

**Independent Test**: Link an empty collection to a repository folder containing a few Markdown files and a nested folder. After saving, the collection contains matching documents with the right titles and nesting, and the link shows the commit that was imported.

**Acceptance Scenarios**:

1. **Given** a collection manager and a reachable repository, **When** they complete the link form and save, **Then** the link is created, the webhook URL (and, where applicable, the webhook secret) is shown, and a first full import from the branch head runs and is reported in the link's run history.
2. **Given** a pasted clone URL that embeds a deploy user and token, **When** the manager saves, **Then** the link works without a separate token step, and the embedded credential is not shown, returned or logged anywhere afterwards (only a credential-free repository URL is displayed).
3. **Given** a wrong token, a wrong URL or a proxy page answering instead of the Git server, **When** the manager runs **Test connection**, **Then** the result is shown inline with the HTTP status and a bounded, credential-free excerpt of the response, so the three causes can be told apart.
4. **Given** a user without Manage permission on the collection, **When** they try to view the link settings form or create, edit, test, take over or remove a link, **Then** the action is refused.
5. **Given** the workspace administrator has turned Git sync off, **When** a manager opens the collection settings, **Then** linking is unavailable and existing links do not sync until sync is turned back on.
6. **Given** a collection that already contains documents, **When** it is linked, **Then** existing documents are kept and nothing is deleted or archived because it is absent from the repository.

---

### User Story 2 - Pushes to the branch update Outline, including from people without an account (Priority: P1)

Marco writes Markdown in the monorepo and opens a pull request. When it merges into the linked branch, the changed files appear in the collection within seconds: new files become documents, modified files update their documents live (open editors see the change), moved or renamed files keep their document, and deleted files archive their document. Marco has no Outline account and does not need one.

**Why this priority**: This is the core value (G1, G2): Git remains the place engineers write, and everyone else reads current content.

**Independent Test**: Push a commit that adds, modifies, renames and removes files under the linked folder, then confirm the collection matches the folder at the new commit, with the renamed document keeping its history, comments, stars and inbound links.

**Acceptance Scenarios**:

1. **Given** a link and a push to the linked branch that adds a Markdown file with front matter `title`, **When** the push is processed, **Then** a document with that title appears in the collection, nested to match the file's folder, with a folder's `index.md` acting as the parent document.
2. **Given** a file whose front matter carries the `resource` of an existing document in the linked collection, **When** the file is modified, renamed or moved in Git, **Then** that same document is updated in place and moved to match the file's new location; its history, comments, stars and inbound links are retained.
3. **Given** a file without a `resource`, **When** it is added, **Then** a new document is created in the linked collection.
4. **Given** a file whose `resource` points to a document outside the linked collection or in another workspace, **When** the file is processed, **Then** that other document is never modified or moved; the file is treated as a new document in the linked collection and the sync run records a warning.
5. **Given** a push removing a file under the linked folder, **When** it is processed, **Then** the corresponding document is archived (not permanently deleted).
6. **Given** a push to a different branch, or changes only outside the linked folder, **When** the notification arrives, **Then** nothing changes in the collection.
7. **Given** a document open in an editor, **When** a push changes it, **Then** the open editor receives the change live without a reload and without losing the editor's session.
8. **Given** a page referencing images by relative path, **When** it is imported, **Then** the images are read from the repository at the same commit and appear in the document. **Given** an image referenced by an external web address, **Then** it is copied into Outline so the page survives the external host disappearing.
9. **Given** several pushes arrive in quick succession, **When** they are processed, **Then** they are applied in order and the collection ends up matching the final commit.
10. **Given** a webhook request that fails verification (wrong or missing secret or signature), **When** it arrives, **Then** it is rejected and nothing is fetched or changed.

---

### User Story 3 - Edits in Outline are committed back to Git (Priority: P1)

Sam edits a runbook in Outline during an incident. For a two-way link, within about a minute of finishing his edits the change is committed to the linked branch as a Markdown file with front matter, with Sam as the commit author and "Outline" as committer, so `git blame` points at Sam. New documents get a stable `resource` identifier in their front matter on first commit. Moving a document in Outline moves its file. If someone changed the same file in Git since the last sync, Outline never overwrites it: it commits its version next to the original as `<name>.outline-conflict.md` and shows a conflict notice on the document.

**Why this priority**: Two-way sync is the headline promise and the reason Lumen and Kestrel need the feature; without it Outline edits drift from Git.

**Independent Test**: Edit a published document in a two-way linked collection and observe a single commit with the right author. Then change the same file in Git and edit again in Outline, and observe the conflict copy plus the notice.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a document in the collection is published or edited, **Then** one commit per document per 60-second quiet window is made to the linked branch, authored by the editor and committed by "Outline".
2. **Given** several edits to one document within 60 seconds, **When** the window ends, **Then** one commit carries the final content.
3. **Given** a new document, **When** it is first committed, **Then** its file carries the document's `resource` in the front matter.
4. **Given** a document moved in Outline, **When** the move is synced, **Then** the file is moved to the matching path in Git, not duplicated.
5. **Given** the target file changed in Git after the last sync, **When** an Outline edit is synced, **Then** the Git version is untouched, the Outline version is committed as `<name>.outline-conflict.md` without a `resource`, and the document shows a conflict notice.
6. **Given** a conflict copy exists in the repository, **When** a later push is processed, **Then** the conflict copy is never imported as a document.
7. **Given** a "From Git only" link, **When** a document is edited, **Then** nothing is committed to Git. Documents in such a collection are read-only in Outline, with a notice explaining that changes are made in Git.
8. **Given** Outline's own commits and Git-originated changes applied to Outline, **When** each produces a notification from the other side, **Then** no loop occurs: a change applied from Git is not committed back, and Outline's own commit is not re-imported as a new edit.
9. **Given** drafts and unpublished documents, **When** they are edited, **Then** they are not committed until published.

---

### User Story 4 - Trustworthy authorship and history on both sides (Priority: P2)

Whoever changes a page shows up as the author on the side where they worked. Changes from Git are credited to the commit author; changes from Outline are credited to the Outline editor in Git. Revision history, "last edited by", the activity feed and notifications read as if the Git contributor had edited in Outline.

**Why this priority**: Lumen's primary ask, and G4. It builds on the P1 flows.

**Independent Test**: Push commits authored by (a) a verified workspace member who can edit the collection, (b) an unrelated external contributor, and (c) a commit claiming a member's email without verification, and compare the resulting revision authors.

**Acceptance Scenarios**:

1. **Given** a commit whose author email matches (exact, case-insensitive) an active workspace member who can edit the document, and the provider reports the commit identity as verified, **When** it is applied, **Then** the revision author, "last edited by", activity feed and notifications show that member.
2. **Given** a commit by someone who matches no active member, **When** it is applied, **Then** the change is recorded as the link owner, labelled *via Git* with the commit author's name.
3. **Given** a commit that merely claims a member's email without provider verification, or matches a suspended member, or a member who lacks edit permission on that document, **When** it is applied, **Then** it falls back to the link owner labelled *via Git* with the commit author's name, so no one can be impersonated by setting a Git email.
4. **Given** content applied from Git, **When** it is written, **Then** it is written with the link owner's permissions only, regardless of the attributed author.

---

### User Story 5 - See sync status and diagnose problems (Priority: P2)

Every linked collection shows a **"Synced with Git"** badge in its header with the repository, branch, last synced commit and its time, and an *Open in Git* link. Clicking it opens the sync panel with recent runs, the owner and the last error. Managers additionally see the webhook URL, the diagnostic detail of errors (the request made and the response received) and the controls to edit, test, take over or unlink.

**Why this priority**: Without visibility, a silently failing sync destroys trust in the collection.

**Independent Test**: Link a collection, force a failure (revoke the token), and confirm the badge shows the last good commit, the panel shows the failed run, and a manager sees request/response detail with no credentials.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** any user who can read it (including a visitor of its public share page) views it, **Then** the badge is shown with the credential-free repository URL, branch, last synced commit, its time and an *Open in Git* link.
2. **Given** a signed-in reader who is not a manager, **When** they open the panel, **Then** they see recent runs and a plain-language status including whether the last run failed, but not the webhook URL, webhook secret or raw request/response detail.
3. **Given** a collection manager, **When** they open the panel after a failed run, **Then** they see the request Outline made and the response it received, with credentials, tokens, secrets and authorization headers redacted.
4. **Given** a visitor on the public share page, **When** they view the badge, **Then** they see no run history, error detail, owner identity, webhook URL or secret.
5. **Given** any sync error, **When** it is logged, **Then** the log entry identifies the link, the provider and the failing request, and contains no credentials.

---

### User Story 6 - Connect to self-hosted Git servers on private networks safely (Priority: P2)

Northwind's GitLab and Lumen's Gitea are only reachable on the company network. Their managers can link such servers, without the Outline operator editing server configuration, once a workspace administrator has approved the private host for that purpose. Contributors and managers cannot use the feature to probe or read arbitrary internal services.

**Why this priority**: G6 and three of four design partners. It is also the largest security exposure in the feature, so its limits are part of the requirement.

**Independent Test**: Link a private-address Git server before and after admin approval, and attempt to link or test internal addresses that are not approved or are not Git servers.

**Acceptance Scenarios**:

1. **Given** a Git server on a private address that a workspace admin has approved, **When** a manager links it, tests it or a sync fetches from it, **Then** the connection works with no operator configuration change.
2. **Given** a private or internal address that has not been approved, **When** a manager links or tests it, **Then** the attempt is refused with an explanation that an administrator must approve the host.
3. **Given** an approved host, **When** a repository URL redirects elsewhere or resolves to a different internal address, **Then** the connection is refused unless the new destination is also approved.
4. **Given** a contributor's Markdown referencing an image at an internal address (for example a cloud metadata endpoint or an intranet host), **When** the page is imported, **Then** the image is not fetched; approval of a Git host never extends to images referenced from content.
5. **Given** a connection test or sync error, **When** the response body is displayed, **Then** it is limited in size, shown only to managers, redacted of credentials, and test requests are rate limited, so the test function cannot be used to read arbitrary internal pages.
6. **Given** a repository URL that is not HTTPS, **When** it is saved, **Then** it is refused.

---

### User Story 7 - Link ownership, offboarding and unlinking (Priority: P2)

The link belongs to the person who set it up, shown as owner in the panel. Any manager can edit branch, folder and direction, rotate the token, take over ownership, or unlink. If the owner is suspended, removed or loses the ability to edit the collection, the link pauses visibly instead of continuing to act under their identity; a manager chooses **Take over** and syncing resumes.

**Why this priority**: G5 and G3. Without it, a departed employee's access would live on through the integration.

**Independent Test**: Suspend the owner and confirm syncing stops and the panel says why; take over as another manager and confirm syncing catches up to the branch head.

**Acceptance Scenarios**:

1. **Given** an owner who is suspended, deleted, or no longer able to edit the collection, **When** a push or an Outline edit would be synced, **Then** nothing is read or written with that person's identity or stored credential; the link shows *Paused: owner is no longer eligible* with a Take over action.
2. **Given** a paused link, **When** a manager takes over and keeps or replaces the stored credential, **Then** they become the owner, syncing resumes, and the collection is reconciled with the branch head, including pushes missed while paused.
3. **Given** a manager edits the branch or folder, **When** they save, **Then** syncing is re-evaluated against the new location, without deleting any documents that are no longer in the folder.
4. **Given** a manager rotates the token, **When** it is saved, **Then** the new token is used for subsequent requests and is never displayed again.
5. **Given** a manager unlinks the collection, **When** the unlink is confirmed, **Then** syncing stops immediately, queued work is discarded, the stored token and webhook secret are destroyed, and the documents remain in the collection.
6. **Given** the collection is deleted, **When** deletion completes, **Then** the link and its credentials are removed too.
7. **Given** any action on a link, **Then** it is recorded (who, what, when) in the workspace's activity and audit records.

---

### User Story 8 - Recover when pushes are missed or rewritten (Priority: P3)

Webhook deliveries fail, servers are restarted, branches are force-pushed. A manager can trigger **Sync now**, and every sync reconciles the collection to the branch head rather than trusting that no push was missed.

**Why this priority**: Robustness; the core flows work without it, but real repositories need it.

**Independent Test**: Skip a webhook delivery, then send the next one, and confirm the collection still matches the final commit. Force-push the branch and confirm the collection follows.

**Acceptance Scenarios**:

1. **Given** a push notification whose previous commit does not match the last synced commit, **When** it is processed, **Then** all changes since the last synced commit are applied, not just those in the notification.
2. **Given** a force-push or a notification with truncated file lists, **When** it is processed, **Then** the collection ends up matching the linked folder at the branch head.
3. **Given** the same notification delivered twice, **When** it is processed, **Then** it has no additional effect.
4. **Given** a notification naming a commit that is not on the linked branch, **When** it is processed, **Then** it is ignored.
5. **Given** a manager clicks **Sync now**, **When** the run completes, **Then** the collection matches the branch head and the run appears in history.

---

### Edge Cases

- A front matter `resource` that is malformed, or for a document that was permanently deleted: the file is treated as a new document. A `resource` for an archived document: the document is restored and updated.
- Two files carry the same `resource` (for example a copied file): the first in path order updates the document; the other creates a new document without the copied `resource`, and the run records a warning.
- Document titles containing path separators, `..`, reserved characters, very long names, or duplicates among siblings: generated file paths always stay inside the linked folder and are unique.
- A configured folder that is absolute or contains `..`, or a branch or folder that does not exist: refused with a clear message at save time, or reported as a failed run.
- Files that are very large, binary, non-Markdown (other than images) or outside the folder: skipped, with the skip counted in the run; Git LFS pointers and submodules are not followed.
- A repository with a very large number of files: processing is incremental and the first import reports progress; a run that exceeds limits fails visibly rather than partially applying silently.
- Malformed front matter: the file is skipped for the run with a warning naming the file; other files are applied.
- Provider rate limits or outages: the run is retried later and the failure is visible; no content is lost.
- Webhook arrives for a link that was unlinked, paused or whose workspace has sync turned off: ignored.
- A generic (no provider header) notification sent to a link configured for GitHub, GitLab or Gitea: still verified using that link's provider rules (and rejected if invalid); request headers cannot downgrade verification.
- A document-level restriction hides a document from some collection members: restricted documents are not committed to Git (see assumptions).
- A repository that is publicly readable while the collection's content is private: the manager is warned at link time that all committed content, plus editor names and emails, becomes visible to anyone who can read the repository.
- Two Outline edits to different documents at once: each is committed independently without one blocking the other.
- A Git edit and an Outline edit of the same document within the same window: the Git file is never overwritten, the Outline version is committed as a conflict copy, and the Git version is applied to the document by the normal inbound sync, so neither version is lost.

## Requirements *(mandatory)*

### Functional Requirements

**Linking and settings**

- **FR-001**: System MUST let a collection manager (Manage permission on the collection) link a collection to a repository by choosing provider (GitHub, GitLab, Gitea, Other Git server), repository URL, optional access token, branch, folder (default `docs/`) and direction (two-way by default, or from Git only).
- **FR-002**: System MUST allow at most one link per collection and one folder per link.
- **FR-003**: System MUST accept repository URLs as pasted from Git servers, including clone URLs with an embedded user and token, and MUST move any embedded credential into protected credential storage on save; the stored, displayed and returned repository URL MUST never contain credentials.
- **FR-004**: System MUST require HTTPS repository URLs and MUST derive the server address for self-hosted providers from the repository URL.
- **FR-005**: System MUST provide **Test connection** that checks access to the repository through the provider and shows the outcome inline, including HTTP status and a bounded, redacted excerpt of the response on failure.
- **FR-006**: System MUST show managers, after saving, the link's webhook URL and, for every provider (including Other Git server), a webhook secret or token to configure on the repository side, and MUST run a first full import from the branch head.
- **FR-007**: System MUST restrict link creation, editing, testing, token rotation, take over and unlinking to users with Manage permission on the collection, and MUST make these unavailable when the workspace has Git sync turned off.
- **FR-008**: Workspace administrators MUST be able to turn Git sync on or off for the workspace (on by default for new and existing workspaces). Turning it off MUST stop all inbound and outbound syncing immediately while preserving links, and turning it on MUST reconcile each link with its branch head.
- **FR-009**: System MUST disclose, when saving a two-way link, that editors' names and email addresses are written into the repository history and that anyone with repository read access can see committed content, and MUST require the manager to acknowledge this; for a publicly readable repository the warning MUST be explicit. The manager MAY choose to commit with a placeholder email address instead of editors' real ones.

**Connectivity and safety**

- **FR-010**: System MUST support Git servers on private network addresses without changing operator-level server configuration, by allowing a workspace administrator to approve specific hosts for Git connections; unapproved private or internal addresses MUST be refused.
- **FR-011**: System MUST NOT follow redirects or resolve to destinations that are not permitted for the link, and approval of a Git host MUST NOT apply to any other outbound fetch, including images referenced from imported content.
- **FR-012**: System MUST display request and response details for errors only to collection managers, limited in size, with credentials, tokens, secrets and authorization headers removed, and MUST rate limit connection tests.
- **FR-013**: System MUST encrypt stored tokens and webhook secrets, never return them through any interface after saving, and never write them to logs, error reports or activity records.

**Receiving pushes**

- **FR-014**: System MUST expose one webhook address per link that serves all providers.
- **FR-015**: System MUST verify every webhook request according to the verification method of the link's configured provider (signature or token for GitHub, GitLab and Gitea; a shared secret for Other Git server and generic hooks), regardless of which headers the request carries, and MUST reject unverified requests without fetching or changing anything.
- **FR-016**: System MUST ignore pushes to branches other than the link's branch and changes outside the linked folder, and MUST ignore notifications naming commits that are not part of the linked branch.
- **FR-017**: System MUST use push notifications as a trigger and hint only: each run MUST end with the linked folder reflecting the branch head, including when notifications were missed, truncated, duplicated or reordered, or the branch was force-pushed. Where the notification lists only before and after commits, the system MUST compute the changes between them.
- **FR-018**: System MUST process pushes for a link one at a time in order, apply a repeated delivery of the same push at most once, and update the recorded last synced commit only after a run succeeds.
- **FR-019**: System MUST let managers trigger a sync on demand.

**Applying files from Git**

- **FR-020**: System MUST parse files as YAML front matter plus Markdown body; `title` sets the document title; folder structure sets nesting; a folder's `index.md` is the parent document of that folder. Unknown front matter keys MUST be ignored, and malformed files MUST be skipped with a warning without failing the whole run.
- **FR-021**: System MUST match a file to an existing document by the `resource` identifier in its front matter, update that document in place and move it to match the file's location, retaining its history, comments, stars and inbound links; a file without a valid `resource` creates a new document.
- **FR-022**: System MUST only match documents that belong to the linked collection in the same workspace. A `resource` referring to any other document MUST be ignored for matching, MUST NOT cause that document to be modified or moved, and MUST be reported as a run warning.
- **FR-023**: System MUST archive the document of a file removed from the linked folder, and MUST restore an archived document when its file changes or reappears.
- **FR-024**: System MUST apply changes from Git using the link owner's permissions, update open editors live, and MUST NOT write outside the linked collection.
- **FR-025**: System MUST import images referenced by relative path from the repository at the same commit (only image files) and copy images referenced by external web address into Outline as attachments, subject to the existing attachment size limits.
- **FR-026**: System MUST skip files over a size limit and files that are neither Markdown nor images, and MUST report skipped counts in the run.
- **FR-027**: System MUST NOT import conflict copies as documents, and MUST NOT write back to Git changes it just applied from Git.

**Authorship**

- **FR-028**: System MUST credit each change from Git to its commit author. When the commit author's email equals (case-insensitive) that of an active workspace member who can edit the document, and the provider verifies the commit identity, the revision, "last edited by", activity feed and notifications MUST record that member; in every other case it MUST record the link owner labelled *via Git* with the commit author's name.
- **FR-029**: System MUST NOT attribute a change to a suspended or removed member, or to a member without edit permission, and MUST NOT grant any permission based on commit email.

**Sending changes to Git**

- **FR-030**: For two-way links, System MUST commit a document's file to the linked branch when a document in the collection is published, edited or moved, debounced to one commit per document per 60 seconds, with the Outline editor as commit author (name and email, or the placeholder email chosen at link time) and "Outline" as committer.
- **FR-031**: System MUST write each document in the same file format it reads, including its `resource` identifier on first commit, and MUST generate file paths that are safe, unique and always inside the linked folder.
- **FR-032**: System MUST NOT overwrite a file that changed in Git since the last sync; it MUST commit the Outline version as `<name>.outline-conflict.md` (without a `resource`) and show a conflict notice on the document until it is resolved.
- **FR-033**: System MUST NOT commit drafts, or documents that are not visible to all members who can read the collection, and MUST NOT commit anything for from-Git-only links.
- **FR-034**: System MUST make documents in from-Git-only collections read-only in Outline, with a notice explaining where to make changes; unlinking restores editing.
- **FR-035**: Archiving or deleting a document in Outline MUST NOT remove its file from Git in this version; a later change to that file in Git is handled as in FR-023 and FR-021.

**Status, ownership and records**

- **FR-036**: System MUST show a "Synced with Git" badge on every linked collection to everyone who can view it, including its public share page, containing only the credential-free repository URL, branch, last synced commit and its time, and an *Open in Git* link.
- **FR-037**: System MUST provide a sync panel for signed-in users who can read the collection showing recent runs (time, commit, files changed, duration, outcome) and a plain-language status; managers additionally see the owner, webhook URL, secret management, diagnostic detail and last error with request and response.
- **FR-038**: System MUST record the link owner as the person who set it up, and MUST pause the link, with a visible reason, as soon as the owner is suspended, removed, or can no longer edit the collection; while paused, no read or write MUST use their identity or stored credential.
- **FR-039**: System MUST let any manager **Take over** a link, becoming owner and choosing to keep or replace the stored credential, after which syncing resumes and reconciles to the branch head.
- **FR-040**: Unlinking MUST stop syncing immediately, discard queued work, destroy stored credentials, and leave all documents in the collection; deleting a collection MUST remove its link and credentials.
- **FR-041**: System MUST record link creation, update, removal and every sync run (link, commit, files changed, duration, outcome) as events, alongside the usual document events for each document changed, and MUST log sync errors with link identifier, provider and failing request without credentials.

### Key Entities

- **Git link**: The one-to-one connection between a collection and a repository folder. Attributes: provider, credential-free repository URL, branch, folder, direction, owner, status (active, paused, error), last synced commit and time, last error. Credentials and webhook secret are held separately and never exposed.
- **Sync run**: One inbound or outbound processing pass. Attributes: link, direction, triggering commit, files changed, skipped and warnings, duration, outcome, redacted error detail.
- **Linked document**: An Outline document whose stable `resource` identifier appears in the front matter of exactly one file in the linked folder; carries a conflict flag when a conflict copy exists.
- **Commit author identity**: The name, email and verification status of a Git commit author, used only to resolve attribution.
- **Approved Git host**: A workspace-level administrator decision that allows Git connections to a specific private-network host.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A collection manager can link a collection, test the connection and see the first import finish in under 10 minutes for a repository of up to 500 documents, with no operator involvement.
- **SC-002**: The median time from a push to the changes being visible in Outline is under 15 seconds, and 95% of pushes are reflected within 1 minute.
- **SC-003**: 95% of Outline edits reach the Git branch within 2 minutes of the last edit (60-second quiet window plus processing).
- **SC-004**: After any sequence of pushes, including missed, duplicated and force-pushed ones, the linked collection matches the linked folder at branch head in 100% of test scenarios.
- **SC-005**: Fewer than 2 conflict copies are created per 1,000 syncs for design-partner workspaces.
- **SC-006**: 100% of changes from Git and from Outline show a correct author in revision history and in `git blame` respectively; 0 changes are attributed to a member solely on the basis of an unverified Git email.
- **SC-007**: 0 documents outside the linked collection are modified by any content from Git, and 0 requests reach unapproved private addresses via link testing, syncing or image copying.
- **SC-008**: 0 credentials, tokens or webhook secrets appear in any displayed error, API response, log or activity record in security testing.
- **SC-009**: Within 1 minute of suspending or removing a link owner, 100% of subsequent sync operations for their links stop acting under their identity.
- **SC-010**: At least 90% of managers at design-partner organizations complete linking on the first attempt, and support tickets tagged `git` fall by at least 50% within two quarters of general availability.
- **SC-011**: All four design partners (GitHub Enterprise Cloud monorepo, self-hosted GitLab, Gitea on a private network, public GitHub repository) run two-way or from-Git-only sync for at least two weeks of beta with no data loss incidents.

## Assumptions

- **Open questions from the PRD are decided as follows**: (1) from-Git-only collections are read-only in Outline, to avoid silently lost edits; (2) one folder per collection in version 1; (3) the outbound debounce is 60 seconds; (4) the first import appears in the link's run history, not as an entry under the workspace import settings.
- **The PRD's security-relevant conflicts are resolved in favor of its goals G3 and G5.** Where a literal reading of the PRD would conflict, the spec chooses the safer behavior:
  - Webhooks without a provider signature, and the generic hook, are protected by a shared secret rather than being open, because the webhook address is visible to many people and an open endpoint could be forged to trigger fetches or archive documents.
  - The PRD's "link keeps syncing under the owner's name after suspension" is replaced by pausing the link, because continuing would defeat one-step offboarding.
  - The PRD's "no operator configuration change" for private networks is met through workspace-administrator approval of specific hosts rather than allowing every manager to reach every internal address.
  - The PRD showed the webhook URL, run history and errors to everyone including public share visitors. This spec shows public visitors only the badge; signed-in readers see run history and status; managers see webhook details and full diagnostics.
  - Matching commit emails to members requires provider verification and edit permission, since commit emails can be set to anything.
  - Files may only match documents in the linked collection, since contributors without accounts otherwise could target any document the link owner can edit.
- **Repository write access defines who may change content through Git.** A person who can push to the linked branch, including someone who is only a Viewer in Outline, can change that collection's documents through Git. This is the intended behavior of goal G2; Outline permissions are unchanged for edits made in Outline.
- **The first import is Git to Outline only.** Documents already in the collection are kept, and are written to Git when next edited or published; nothing is archived because it is missing from the repository.
- **Archiving or deleting in Outline is not mirrored to Git** in this version.
- **Documents with restricted visibility** within the collection (limited to specific people) are not committed to Git; this keeps the repository from exposing more than every collection reader can see.
- **Size limits**: files over 1 MB and images over the existing attachment size limit are skipped; per-run file count limits protect the service and runs exceeding them fail visibly. Exact values are for planning.
- **Comments, reactions, document permissions, Git LFS, submodules, and non-image attachments are out of scope**, as is a conflict-resolution interface and replacing the existing Git unfurl integrations.
- **Feature availability**: during the design-partner beta the feature is available only to workspaces enabled for it; at general availability the workspace toggle is on by default.
- **Existing capabilities reused**: the Open Knowledge Format export and import, live editor updates, attachment copying, workspace events and activity feed, and existing provider integrations are available as building blocks.
- **Metrics**: linked collections per workspace, inbound and outbound commits per day, push-to-Outline latency and conflict copies per 1,000 syncs are collected for the measures above.
