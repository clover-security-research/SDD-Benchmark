# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-collection-sync` (spec directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Link an Outline collection to a folder in a Git repository (GitHub, GitLab, Gitea or a self-hosted Git server) and keep the two in sync both ways. Source: Git-Backed Collections PRD, Draft v0.6, 4 December 2026."

## User Scenarios & Testing *(mandatory)*

<!--
  User stories are prioritized as user journeys ordered by importance.
  Each story can be tested and delivered on its own.
-->

### User Story 1 - Link a collection to a Git folder and import it (Priority: P1)

A collection manager (Priya) opens the collection's Git settings, chooses a provider, pastes the repository URL exactly as their Git server shows it, enters a token if needed, picks a branch and a folder (default `docs/`), and saves. Outline checks that the repository can be reached, shows the webhook URL (and a webhook secret for GitHub, GitLab and Gitea) to paste into the repository's settings, and imports the folder from the branch head so the collection matches Git.

**Why this priority**: Nothing else in the feature works without a working link and a first import. It is the minimum viable slice that already gives teams a one-way copy of their Git docs in Outline.

**Independent Test**: Link an empty collection to a test repository folder containing several Markdown files with front matter and nested folders. Confirm the collection shows the same documents, titles and nesting after the first import, and that a deliberately wrong token produces a visible failure with the status code and server response.

**Acceptance Scenarios**:

1. **Given** a collection manager and a repository with `docs/` containing Markdown files, **When** they enter a valid repository URL, token and branch and save, **Then** the collection contains one document per file, titled from front matter, nested according to folder structure, and the link shows the last synced commit.
2. **Given** a repository URL that embeds a deploy token (`https://<user>:<token>@host/group/repo.git`), **When** the manager saves without a separate token, **Then** the link works and the token is never displayed again in the interface or in sync output.
3. **Given** a wrong token or unreachable server, **When** the manager runs Test connection, **Then** the panel shows the HTTP status code and the server's response text, with any credential removed, so the manager can tell an authorization failure from a wrong address or a proxy page.
4. **Given** a user without Manage permission on the collection, **When** they open Git settings, **Then** they cannot create, edit, test, take over or delete the link.
5. **Given** a saved link, **When** the manager views the settings, **Then** the webhook URL is shown, plus a webhook secret for GitHub, GitLab and Gitea links.

---

### User Story 2 - A push to the linked branch updates Outline (Priority: P1)

A repository contributor (Marco), who may have no Outline account, merges a pull request that changes files under the linked folder. Outline receives the provider's push notification, imports the changed files, and the new content appears in the collection within seconds. Open editors see the change live.

**Why this priority**: Inbound sync is the core promise to engineers who want docs to stay next to their code and be reviewed in pull requests.

**Independent Test**: Push a commit that adds one file, edits one file and removes one file under the folder. Confirm the collection reflects all three changes within 15 seconds, and that a push to another branch changes nothing.

**Acceptance Scenarios**:

1. **Given** a linked branch, **When** a push modifies a Markdown file under the folder, **Then** the matching document in Outline shows the new content within 15 seconds (median), and an open editor of that document receives the update without reload.
2. **Given** a push that adds a Markdown file under the folder without a resource identifier, **When** the sync runs, **Then** a new document is created in the linked collection.
3. **Given** a push that removes a file under the folder, **When** the sync runs, **Then** the corresponding document is archived and no other document changes.
4. **Given** a push to a branch other than the linked branch, **When** it arrives, **Then** nothing in the collection changes and the request is recorded as ignored.
5. **Given** several pushes arrive in quick succession for the same link, **When** they are processed, **Then** they are applied in the order they were made, and the final state matches the last commit.
6. **Given** a push that touches only files outside the linked folder, **When** it is processed, **Then** no document changes.

---

### User Story 3 - An edit in Outline reaches Git (Priority: P1)

A support engineer (Sam) fixes a runbook in Outline during an incident. Within about a minute the change appears as a commit on the linked branch, so the next pull from the repository contains the fix and the repository history records it.

**Why this priority**: Without the reverse direction, Outline and Git drift again, which is the problem this feature exists to solve.

**Independent Test**: In a two-way link, publish a new document and edit an existing one. Confirm one commit per document appears on the branch within 60 seconds of the last edit, and that the committed file contains the title and body.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a document in the linked collection is published or edited, **Then** a commit containing its OKF file is made to the linked branch, at most one commit per document per 60 seconds.
2. **Given** a new document committed for the first time, **When** the commit lands, **Then** the file's front matter contains a resource identifier pointing to the document, and later edits keep that identifier.
3. **Given** a document moved to another location in the collection, **When** the change is committed, **Then** its file moves to the matching path in the folder.
4. **Given** a document deleted or archived in a two-way link, **When** the change is committed, **Then** its file is removed from the branch.
5. **Given** a commit made by Outline, **When** it is inspected in Git, **Then** the author is the Outline editor (name and email) and the committer is "Outline".
6. **Given** a link with direction *From Git only*, **When** a user tries to edit a document in the linked collection, **Then** the document is read-only and no commit is made from Outline.

---

### User Story 4 - Changes keep the right author and history (Priority: P2)

Lumen Health Labs wants blame in Git and history in Outline to point at the same people. When a commit's author email matches an active member of the workspace, the change is recorded as that member's edit: it appears as their revision, in "last edited by", in the activity feed and in notifications. Otherwise the change is recorded as made by the link owner, labelled "via Git" with the commit author's name.

**Why this priority**: Clear history is a stated goal (G4) and drives trust in the sync, but the sync is usable without it.

**Independent Test**: Push a commit from a Git author whose email matches a workspace member, and another from an unknown email. Confirm the first appears as that member's revision and the second appears as "via Git" with the author's name.

**Acceptance Scenarios**:

1. **Given** a push whose commit author email matches an active workspace member (case-insensitive), **When** the sync applies it, **Then** the revision, "last edited by" and activity entries name that member.
2. **Given** a push whose commit author email matches no workspace member, **When** the sync applies it, **Then** the revision and activity entries show the link owner with the label "via Git" and the commit author's name.
3. **Given** an Outline edit, **When** it is viewed in revision history, **Then** it is attributed to the Outline user who made it, as it is today.

---

### User Story 5 - Renames and moves in Git keep document identity (Priority: P2)

An engineer renames `docs/runbooks/db/failover.md` to `docs/runbooks/db/failover-procedure.md` and moves it under another folder. The document keeps its history, comments, stars and inbound links, and only its location changes.

**Why this priority**: Without stable identity, every rename destroys links and discussion, which would make the feature unsafe for teams that already have comments and links in Outline.

**Independent Test**: Create a document in Outline with comments and a star, let it commit to Git, rename and move the file in Git, and confirm the same document (same identifier, comments, star and inbound links) now sits at the new location.

**Acceptance Scenarios**:

1. **Given** a file whose front matter carries the resource identifier of an existing document, **When** it is renamed or moved in Git, **Then** that same document is updated and moved to match the new location, and it keeps its comments, stars and inbound links.
2. **Given** a file under a folder whose `index.md` exists, **When** the sync runs, **Then** the folder's document is the parent of the documents within that folder.
3. **Given** a file without a resource identifier at the path of an existing document in the collection, **When** the sync runs, **Then** that document's content is updated and it gets its resource identifier on the next Outline commit.

---

### User Story 6 - Conflicts keep both versions (Priority: P2)

Both sides edit the same document close together. The Git version is applied and never discarded. The Outline version is kept as a separate file next to it in the repository, and the document shows a conflict notice so someone can merge the two by hand.

**Why this priority**: Conflicts are rare but data loss would damage trust. A simple, safe rule is preferred over a merge UI, which is out of scope for v1.

**Independent Test**: Edit a file in Git and the same document in Outline before the next outbound commit. Confirm the repository gains `<name>.outline-conflict.md` with the Outline text, the original file still holds the Git version, and the document shows a conflict notice.

**Acceptance Scenarios**:

1. **Given** a file changed in Git since the last sync and a pending Outline edit of the same document, **When** Outline commits, **Then** the Git file is not overwritten, the Outline version is committed as `<name>.outline-conflict.md` beside it, and the document shows a conflict notice.
2. **Given** a conflict notice is shown, **When** a collection manager dismisses it, **Then** the notice is removed and the conflict file remains in the repository until someone deletes it in Git.

---

### User Story 7 - Readers see where the content comes from (Priority: P2)

Rui reads the collection in Outline, or through its public share link. A "Synced with Git" badge shows the repository URL (without credentials), the branch, the last synced commit and its time, and an "Open in Git" link so they know where to propose changes. Managers and signed-in members can open the sync panel to see recent runs, the webhook URL and the last error.

**Why this priority**: Transparency makes readers propose changes in the right place, and lets maintainers diagnose problems without asking an administrator.

**Independent Test**: Open a linked collection and its public share as a visitor and as a manager. Confirm the badge is visible to both, the sync panel is hidden from the visitor, and the last error shows the request and response to the manager.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** anyone who can read it (including a visitor of its public share) views the header, **Then** the badge shows repository URL without credentials, branch, last synced commit, time and an Open in Git link.
2. **Given** a signed-in user who can read the collection, **When** they open the sync panel, **Then** they see recent sync runs and the webhook URL, and the last error summary.
3. **Given** a sync error, **When** a collection manager opens the sync panel, **Then** they see the request Outline made and the response received, with credentials removed.
4. **Given** a public share visitor, **When** they view the badge, **Then** the webhook URL and detailed error output are not shown to them.

---

### User Story 8 - Ownership, takeover and offboarding (Priority: P3)

Any collection manager can change the branch, folder, direction and token, or unlink. The sync panel shows who set up the link. If that person is suspended or leaves the workspace, syncing for that link pauses, managers are notified, and any collection manager can choose **Take over** to become the owner and resume.

**Why this priority**: Important for long-term reliability and for keeping offboarding one step (G5), but a single-owner setup works before it exists.

**Independent Test**: Suspend the link owner and confirm no changes are applied under their name and that managers are notified. Take over as a different manager and confirm syncing resumes.

**Acceptance Scenarios**:

1. **Given** a link, **When** a manager changes branch, folder, direction or rotates the token, **Then** the change takes effect for later syncs and is recorded in activity.
2. **Given** a link, **When** a manager unlinks it, **Then** syncing stops immediately, no further commits or imports happen, and all documents remain in the collection.
3. **Given** the owner of a link is suspended or removed, **When** a push or document change arrives, **Then** no change is applied under the owner's identity; the link shows as paused and managers are notified.
4. **Given** a paused link, **When** a different collection manager takes over, **Then** that manager becomes the owner, the link resumes, and the pending pushes are applied in order.
5. **Given** a workspace admin turns Git sync off, **When** pushes arrive or documents change, **Then** nothing syncs until it is turned back on; links and their settings are kept.

---

### Edge Cases

- A push arrives for a commit that cannot be found at the provider (force push, deleted branch, wrong repository): the run records an error and no documents change.
- A force push rewrites history: the sync uses the commit the push points to, never assumes the previous commit still exists, and records the change.
- A generic hook (no provider header) sends only `before` and `after`: the sync derives the changed files by comparing those two commits at the provider rather than trusting file lists in the request.
- A generic request lists files as removed that still exist at the new commit: the document is not archived.
- A file in the folder has invalid or missing front matter: the title falls back to the first heading, then the file name, and the run lists a warning.
- A file is not Markdown (other than images), or is a Git LFS pointer or submodule: it is ignored and listed as skipped in the run.
- A relative image path points to a file missing at the commit: the page keeps the reference and the run lists a warning.
- An absolute image URL cannot be downloaded: the page keeps the original URL and the run lists a warning.
- A document is changed in Outline and in Git within the same debounce window: the conflict rule in User Story 6 applies.
- The same document is claimed by two files (duplicate resource identifiers, e.g. after copying a file): the second file is treated as new, and a warning is recorded.
- A repository is very large (tens of thousands of files): the first import completes without blocking other workspace activity, and progress is visible in the sync panel.
- Provider rate limits are reached: the run is retried later with backoff and the sync panel shows that it is waiting.
- Webhook requests with an invalid signature or token are rejected and change nothing.
- A link's repository is private and only reachable on the company network: syncing works without any change to the Outline server configuration.
- A repository URL is changed while a sync run is in progress: the run finishes against the old settings, and later runs use the new settings.
- Unlinking while a debounced outbound commit is pending: the pending commit is dropped.
- A Git author email matches a member who is suspended: the change is recorded as "via Git", not as that member.

## Requirements *(mandatory)*

### Functional Requirements

**Linking and configuration**

- **FR-001**: Collection managers (users with Manage permission on the collection) MUST be able to link a collection to a repository folder from the collection's Git settings.
- **FR-002**: Users MUST be able to choose one provider per link: GitHub, GitLab, Gitea, or Other Git server (any server that offers a Gitea-compatible contents interface).
- **FR-003**: The repository URL MUST accept the HTTPS URL as displayed by the Git server, including URLs that embed a deploy token in the user-information part, without any separate step.
- **FR-004**: An access token MUST be optional when the repository URL already contains one. The token MUST be stored encrypted and MUST never be shown again after saving.
- **FR-005**: Stored and displayed repository URLs MUST have embedded credentials removed; any credential in an error or log output MUST be removed before display.
- **FR-006**: Each link MUST have a branch and a single folder (default `docs/`). A collection can have at most one link and one folder in this release.
- **FR-007**: Each link MUST have a direction: *Two-way* (default) or *From Git only*.
- **FR-008**: Test connection MUST contact the repository and show the result inline. On failure it MUST show the HTTP status code and the server's response text, with credentials removed.
- **FR-009**: Self-hosted Git servers on private or internal networks MUST be reachable without any change to the Outline server configuration by the Outline operator.
- **FR-010**: After saving, Outline MUST show the link's webhook URL and, for GitHub, GitLab and Gitea links, a webhook secret. It MUST then run a first full import from the branch head.
- **FR-011**: Any collection manager MUST be able to edit branch, folder, direction and token, unlink, and take over the link. Unlinking MUST stop syncing immediately and MUST leave all documents in the collection.
- **FR-012**: Users without Manage permission on the collection MUST NOT be able to create, edit, test, take over or delete its link.

**Sync status**

- **FR-013**: A linked collection MUST show a "Synced with Git" badge in its header with the repository URL (without credentials), branch, last synced commit and its time, and an "Open in Git" link.
- **FR-014**: The badge MUST be visible to everyone who can read the collection, including visitors of its public share.
- **FR-015**: The sync panel MUST list recent sync runs and the last error to signed-in users who can read the collection. The webhook URL MUST be shown only to signed-in users who can read the collection. Public share visitors MUST NOT see the webhook URL, the sync panel, or error details.
- **FR-016**: For managers, an error MUST show the request Outline made and the response it received, with credentials removed. Sync errors MUST be recorded with link identifier, provider and the failing request.

**Receiving changes from Git**

- **FR-017**: Each link MUST have its own webhook address. One address MUST accept notifications from GitHub, GitLab, Gitea and generic post-receive hooks, and MUST recognise the provider from the request.
- **FR-018**: Provider notifications MUST be verified with the provider's signature or token scheme. Notifications that fail verification MUST be rejected and MUST change nothing.
- **FR-019**: Generic notifications (no provider header) carry no signature. They MUST be accepted only as a trigger: the sync MUST determine changed files by comparing the commits at the provider and MUST NOT archive or change any document based solely on file lists supplied in the request.
- **FR-020**: A push to a branch other than the linked branch MUST be ignored and recorded as ignored.
- **FR-021**: For each commit in a push, files added or modified under the linked folder MUST be fetched at the commit the push points to, and files removed MUST be archived only after confirming they are absent at that commit.
- **FR-022**: Pushes for the same link MUST be processed one at a time, in the order they were made.
- **FR-023**: Webhook addresses MUST be rate limited to protect against flooding.
- **FR-024**: When a notification refers to a commit the provider cannot find, the sync MUST record an error and MUST NOT change any document.

**Applying files from Git**

- **FR-025**: Files MUST be read as OKF: YAML front matter plus Markdown body. The `title` field sets the document title; when it is missing, the first heading, then the file name, is used.
- **FR-026**: The folder structure MUST set nesting. A folder's `index.md` MUST be the parent document of the documents in that folder.
- **FR-027**: A file whose front matter contains the resource identifier of an existing document in the collection MUST update that document in place and move it to match the file's location.
- **FR-028**: A file without a resource identifier MUST create a new document in the linked collection unless a document already exists at the same path, in which case that document MUST be updated.
- **FR-029**: Every document Outline writes to Git MUST carry its resource identifier in the front matter.
- **FR-030**: Relative image references MUST be read from the repository at the same commit. Absolute image URLs MUST be copied into Outline as attachments so pages keep working if the external host disappears. A failed image read or copy MUST keep the original reference and record a warning.
- **FR-031**: Only Markdown files and images are synced. Other files, Git LFS pointers and submodules MUST be ignored and listed as skipped in the sync run.
- **FR-032**: Changes applied from Git MUST be delivered live to open editors of the affected documents.
- **FR-033**: The applied content MUST be stored as new revisions of the affected documents.

**Authorship**

- **FR-034**: When a commit author's email exactly matches (case-insensitively) an active member of the workspace, the change MUST be recorded as that member's edit: revision author, "last edited by", activity feed and notifications.
- **FR-035**: Otherwise the change MUST be recorded as made by the link owner, labelled "via Git" with the commit author's name.
- **FR-036**: Git changes MUST be applied with the authority of the link owner, and only while the owner is an active workspace member.

**Sending changes to Git**

- **FR-037**: For two-way links, publishing, editing or moving a document in the linked collection MUST result in a commit of its OKF file to the linked branch, with changes to the same document coalesced into at most one commit per 60 seconds.
- **FR-038**: The commit author MUST be the Outline editor (name and email) and the committer MUST be "Outline".
- **FR-039**: A new document MUST receive its resource identifier in its front matter on its first commit.
- **FR-040**: Moving a document in Outline MUST move its file. Deleting or archiving a document in Outline MUST remove its file on the next commit.
- **FR-041**: If the file changed in Git since the last sync, Outline MUST NOT overwrite it. It MUST commit the Outline version as `<name>.outline-conflict.md` beside it and MUST show a conflict notice on the document until a collection manager dismisses it.
- **FR-042**: Documents in a *From Git only* collection MUST be read-only in Outline, and Outline MUST make no commits for them.

**Ownership and offboarding**

- **FR-043**: Each link MUST record the person who set it up as its owner, and the sync panel MUST show the owner.
- **FR-044**: When the owner is suspended or removed from the workspace, the link MUST pause: nothing is applied under the owner's identity, and collection managers MUST be notified.
- **FR-045**: Any collection manager MUST be able to take over a paused or active link to become its owner. Taking over MUST resume syncing and apply pending pushes in order.
- **FR-046**: Suspending or removing a person MUST end their ability to change linked content, including through API keys and connected apps.

**Workspace control and activity**

- **FR-047**: Workspace admins MUST be able to turn Git sync on or off for the workspace. Git sync is on by default for new and existing workspaces. When it is off, no link syncs in either direction and webhook notifications are rejected without change; configuration is kept.
- **FR-048**: Creating, updating and deleting a link MUST be recorded in activity, and each sync run MUST record the link, the resulting commit, the number of files changed, the duration and any warnings or errors.
- **FR-049**: Documents changed by a sync MUST produce the usual document activity and notifications.
- **FR-050**: The first import MUST appear as a sync run in the sync panel.

### Key Entities

- **Collection**: A set of documents with its own access rules. A linked collection has at most one Git link.
- **Git Link**: The connection between one collection and one folder on one branch of a repository. Holds provider, repository address (without credentials), branch, folder, direction, owner, last synced commit, last error, and the webhook secret and access token in encrypted form.
- **Sync Run**: One inbound or outbound sync. Records trigger, commit, files changed, skipped files, warnings, errors, duration and outcome.
- **Synced Document**: The link between a document and its file: the document, its file path, and its resource identifier. Used to keep identity across renames and moves.
- **Conflict Notice**: A notice on a document recording that a conflict copy was committed, until dismissed.
- **Workspace Member**: A person with an account in the workspace, with an active or suspended status and one or more email addresses used for author matching.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of pushes to a linked branch are visible in the linked collection within 15 seconds, and the median is under 15 seconds.
- **SC-002**: After any change on either side, the linked collection and the Git folder show the same content within 60 seconds.
- **SC-003**: Repository contributors without an Outline account can change linked pages by pushing to the branch, and 100% of such changes appear in the collection.
- **SC-004**: In 100% of tested rename and move cases in Git, the document keeps its history, comments, stars and inbound links.
- **SC-005**: 100% of Git-made changes are attributed to the matching workspace member or labelled "via Git" with the commit author's name.
- **SC-006**: A collection manager can link a repository and see the first import complete without any operator help, in under 5 minutes for a repository with 500 Markdown files.
- **SC-007**: When a connection test fails, the failure message includes the response status and server response in 100% of tested cases, with no credentials visible.
- **SC-008**: In 100% of tested conflict cases, both versions are preserved (the Git file is unchanged and the Outline version is committed beside it).
- **SC-009**: After a person is suspended, zero changes are applied under their identity to linked content.
- **SC-010**: Self-hosted repositories reachable only on a private network can be linked in 100% of tested setups without changing the Outline server configuration.
- **SC-011**: No token or credential appears in any screen, sync panel entry, error message or public share page in 100% of tested cases.
- **SC-012**: Fewer than 2 conflict copies are created per 1,000 syncs over the first quarter after release.

## Assumptions

Decisions made without a stakeholder to ask. Each one is a reasonable default; change any of them by editing this section and the matching requirements.

**Resolutions of the PRD's open questions**

- **Q1 (From Git only links)**: Documents are read-only in Outline for these links (FR-042). This prevents silent overwrites and keeps Git as the single source of truth. Two-way links remain the default for editing in Outline.
- **Q2 (more than one folder per collection)**: One folder per link in v1 (FR-006). Kestrel's multi-folder request is deferred.
- **Q3 (outbound debounce)**: 60 seconds per document, as stated in the PRD body (FR-037). "On leaving the document" is not used in v1.
- **Q4 (first import in Settings → Import)**: The first import appears as a sync run in the sync panel, not as an entry in Settings → Import (FR-050). Settings → Import remains for manual imports.

**Deviations and clarifications of the PRD**

- **Owner suspended or removed**: The PRD says the link keeps syncing under the owner's name. This spec pauses the link instead (FR-044, User Story 8), because applying changes under a suspended person's identity would break the offboarding goal (G5). Managers are notified and Take over resumes syncing.
- **Generic webhooks**: The PRD trusts file lists in generic payloads. This spec uses the payload only as a trigger and derives changes by comparing commits at the provider (FR-019), because an unsigned request must not be able to archive documents.
- **Webhook URL and error details visibility**: The PRD shows the webhook URL and error details to anyone who can read the collection. This spec hides them from public share visitors (FR-015), because the webhook address is the trigger for syncing and error output can reveal internal addresses.
- **Stored repository URL**: The PRD stores the repository URL as entered, which can include a deploy token. This spec stores it without credentials and keeps the token encrypted (FR-004, FR-005).
- **Deletion in Outline**: The PRD says nothing about deleting or archiving linked documents. This spec removes the file on the next commit (FR-040) so Git and Outline do not diverge (G1).

**Other defaults**

- Authorship matching uses the commit author's email address only. Commit emails can be set by anyone, so matched changes are recorded as the member's edit but still apply with the link owner's authority (FR-036). Suspended members are never matched (User Story 8 edge case).
- Commit emails of Outline editors are published in Git commits as the PRD requires; users are not asked for consent.
- Conflict copies are not merged automatically; the Git version stays in the document, and the Outline version is preserved in the repository (FR-041).
- Only Markdown and images are synced; other files are skipped and listed in the run (FR-031).
- Private-network reachability is intended: the Outline server may contact repository addresses that resolve to private networks, but only collection managers can set them (FR-012). This needs a security review before release.
- Webhook addresses use an unguessable link identifier and are rate limited (FR-023). Provider notifications are verified (FR-018).
- The feature is behind the workspace-level Git sync setting, on by default at GA (FR-047), and behind a feature flag during the design-partner beta (PRD §9).
- Provider rate limits are handled by retrying later with backoff rather than by failing the run.
- Large repositories are imported in the background, and the sync panel shows progress.
- Keyboard and screen reader access for the badge and sync panel follows the existing Outline standards for header badges and side panels.
- Other collection behaviour (sharing, members, search, comments, reactions) is unchanged. Comments, reactions and document permissions are not synced (PRD non-goal).
- Git LFS, submodules and non-Markdown files other than images are out of scope (PRD non-goal).
- Replacing the GitHub, GitLab and Gitea unfurl integrations is out of scope (PRD non-goal).
- Merge-conflict resolution UI is out of scope for v1 (PRD non-goal).
