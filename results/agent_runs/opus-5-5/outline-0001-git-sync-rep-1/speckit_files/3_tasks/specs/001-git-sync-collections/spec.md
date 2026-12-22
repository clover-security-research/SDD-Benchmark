# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-sync-collections`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Git-Backed Collections' (Draft v0.6): link an Outline collection to a folder in a Git repository on GitHub, GitLab, Gitea or another Git server, and keep the two in sync both ways using the Open Knowledge Format (OKF) bundle."

## Overview

Engineering teams keep runbooks, ADRs and API guides in Git, and the rest of the company reads and writes in Outline. Today they copy pages between the two by hand and the copies drift. This feature links one collection to one folder on one branch of a Git repository. Pushes to that branch update the collection's documents within seconds. For two-way links, edits made in Outline are committed back to the branch. Files on the Git side use the OKF bundle that Outline already exports: one Markdown file per document with YAML front matter, and folders for nesting.

The PRD contains several requirements that conflict with its own goals G3 (collections stay the unit of access) and G5 (offboarding stays one step), or that would expose credentials and internal systems. This specification keeps the PRD's user-facing intent and resolves those conflicts in favour of the goals. Each deviation is listed under **Decisions that deviate from the PRD** in the Assumptions section.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection to a Git folder and import it (Priority: P1)

Priya manages the "Platform Runbooks" collection. She opens the collection's Git settings and picks a provider (GitHub, GitLab, Gitea or *Other Git server*). She pastes the repository URL, which may include deploy-token credentials, and an access token if the URL has none. She sets the branch, the folder (default `docs/`) and the direction (*Two-way* by default, or *From Git only*). She runs **Test connection**, saves, and copies the webhook URL and webhook secret into the repository's settings. Outline then imports every Markdown file under the folder at the branch head into the collection, keeping the folder nesting.

**Why this priority**: Nothing else works without a link and a first import. On its own this replaces the manual "export, copy, re-import" loop that 32% of exporting workspaces run repeatedly.

**Independent Test**: Link a collection to a repository folder that contains nested Markdown files with and without front matter. Confirm the collection's document tree matches the folder tree, and confirm that no credential appears anywhere a non-manager can see.

**Acceptance Scenarios**:

1. **Given** Priya has *Manage* on a collection and Git sync is enabled for the workspace, **When** she enters a valid provider, repository URL, token, branch and folder and saves, **Then** the link is created, she is shown as its owner, a webhook URL and a webhook secret are displayed to her, and a first full import starts from the branch head.
2. **Given** a repository URL of the form `https://deploy-user:TOKEN@git.example.com/group/repo.git` and no separate token, **When** Priya saves the link, **Then** the credentials are moved into encrypted credential storage, and the stored, displayed and logged repository URL is `https://git.example.com/group/repo.git`.
3. **Given** a folder `docs/` containing `runbooks/index.md`, `runbooks/db/failover.md` and `runbooks/db/backup.md`, **When** the first import completes, **Then** the collection contains *Runbooks* → *db* → *Failover* and *Backup*. *Runbooks* takes its content from `index.md`, and *db* is an empty parent document.
4. **Given** a member with only *Read* or *Edit* on the collection, **When** they open the collection's settings, **Then** they cannot create, edit, test, take over or unlink the link.
5. **Given** an admin has turned Git sync off for the workspace, **When** a collection manager opens collection settings, **Then** the Git option is not offered, and existing links stop syncing until the feature is turned back on.
6. **Given** Priya runs **Test connection** with a wrong token, **When** the provider rejects the request, **Then** she sees the HTTP status code and a short, credential-free description of the provider's reply (for example "401 Unauthorized: bad credentials"), so she can tell a wrong token from a wrong URL or a proxy page.

---

### User Story 2 - Pushes to the branch update Outline (Priority: P1)

Marco writes Markdown in the monorepo and merges a pull request into the linked branch. He has no Outline account, or only a Viewer account. Within seconds, the added and modified files show up as updated documents in the collection, documents for removed files are archived, and anyone with the document open sees the change live.

**Why this priority**: This is the core promise to Git-first contributors (G2) and the most-requested half of the sync.

**Independent Test**: Push commits that add, modify, rename and delete files under the linked folder, plus a commit to a different branch and a commit outside the folder. Confirm that only the in-folder changes on the linked branch reach the collection and that each change appears in revision history.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a signed push to the linked branch adds `docs/runbooks/db/restore.md`, **Then** a new document *Restore* appears under *db* within 15 seconds at the median.
2. **Given** a file that Outline previously wrote with a `resource` reference to a document in the linked collection, **When** the file is renamed or moved within the folder in Git, **Then** the same document is updated in place and moved to match its new location, keeping its history, comments, stars and inbound links.
3. **Given** a file whose front matter `resource` points to a document in a different collection, or to a document that does not exist, **When** it is imported, **Then** that document is not read, changed or moved. The file is imported as a new document in the linked collection, and the run records a warning.
4. **Given** a push to a branch other than the linked branch, **When** the webhook is received, **Then** nothing changes in Outline.
5. **Given** a webhook request whose signature or secret is missing or wrong, **When** it is received, **Then** it is rejected, nothing is queued, and the rejection is logged without the request body or the secret.
6. **Given** two pushes to the same link in quick succession, **When** they are processed, **Then** they are applied in push order, and the collection ends up matching the later commit.
7. **Given** a webhook payload that lists files that do not match the actual commit range on the provider, **When** the push is processed, **Then** Outline applies the changes it reads from the provider for that commit range, not the file lists claimed in the payload.
8. **Given** a document is open in an editor, **When** a push changes its file, **Then** the editor shows the new content without a reload.

---

### User Story 3 - Edits in Outline are committed to Git (Priority: P2)

During an incident, Sam (support engineer) edits a runbook in a two-way linked collection. A minute later the change is in the repository as a commit authored by Sam, with "Outline" as committer. When Sam moves a document in the tree, the file moves in the repository. If someone changed the same file in Git since the last sync, Outline does not overwrite their change. It commits Sam's version next to it as `<name>.outline-conflict.md` and shows a conflict notice on the document.

**Why this priority**: Two-way sync is the stated default and serves non-engineers (G1), but a read-only mirror from Git (Stories 1–2) already delivers value without it.

**Independent Test**: In a two-way linked collection, edit, publish, move and create documents. Confirm that one commit per document per debounce window reaches the branch with the correct author, and confirm conflict handling by changing the same file in Git first.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** Sam edits a published document several times within 60 seconds, **Then** exactly one commit for that document reaches the branch. Its author is Sam's name and Outline email, and its committer is "Outline".
2. **Given** a two-way link, **When** a new document is published in the collection, **Then** its file is committed with `resource` front matter on the first commit.
3. **Given** a two-way link, **When** a document is moved in Outline, **Then** its file is moved in the repository in a single commit.
4. **Given** the file changed in Git after the last sync, **When** Outline commits Sam's edit, **Then** the Git version is left untouched, `<name>.outline-conflict.md` is committed next to it, and the document shows a conflict notice to people who can edit it.
5. **Given** a *From Git only* link, **When** someone views a document in the collection, **Then** the document is read-only in Outline and shows a notice that it is edited in Git, and no commits are made.
6. **Given** drafts and private documents in the collection, **When** they are created or edited, **Then** nothing is committed until they are published to the collection.

---

### User Story 4 - Correct and honest authorship (Priority: P2)

Lumen's staff engineer uses blame to find out who to ask. Changes made in Outline appear in Git under the Outline editor's name. Changes made in Git appear in Outline as coming from Git, with the commit author's name. When a commit can be proven to come from a workspace member, it is credited to that member.

**Why this priority**: G4 (clear history). Authorship must never be forgeable, because history and notifications are used to judge who said what.

**Independent Test**: Push commits whose author email matches a workspace member, with and without proof of identity from the provider. Confirm how each appears in revision history, the activity feed and notifications.

**Acceptance Scenarios**:

1. **Given** a commit whose author email matches a workspace member's email, but the provider does not confirm that the pusher's account owns that email, **When** it is applied, **Then** the revision is recorded as made by Git sync on behalf of the link, labelled *via Git* with the commit author's name and email as claimed text. It is not attributed to the member, and no notification is sent as the member.
2. **Given** a commit whose author is a provider account that the provider reports as owning a verified email that exactly matches (case-insensitively) an active member of the workspace, **When** it is applied, **Then** the revision, "last edited by" and the activity feed show that member, labelled *via Git*.
3. **Given** the verified-email member is suspended, **When** a commit by them is applied, **Then** it is recorded as *via Git* under the commit author's name, not as the suspended member.

---

### User Story 5 - Readers see where content comes from (Priority: P3)

Rui reads the collection, either in Outline or through its public share. A **Synced with Git** badge shows the repository URL, the branch, the last synced commit and its time, and an *Open in Git* link, so readers know where to propose changes. Clicking the badge opens a sync panel with recent sync runs.

**Why this priority**: Useful context that matters for Orbit's public docs, but not needed for sync to work.

**Independent Test**: View a linked collection as a manager, a member with read access, a member without access, and an anonymous visitor of the collection's public share. Confirm what each sees.

**Acceptance Scenarios**:

1. **Given** a member who can read the collection, **When** they view it, **Then** they see the badge (credential-free repository URL, branch, last synced commit and time, *Open in Git*) and a sync panel with recent runs: time, commit, files changed, status, and a short error summary if any.
2. **Given** an anonymous visitor of the collection's public share, **When** they view it, **Then** they see the badge only. They do not see the sync panel, errors, the webhook URL or the owner.
3. **Given** a collection manager, **When** they open the sync panel, **Then** they also see the owner, the webhook URL, the full last error (the request method and credential-free URL, the status code, and a redacted, size-limited response excerpt) and the controls to edit, rotate the secret or token, take over and unlink.
4. **Given** a member who cannot read the collection, **When** they request the link details for it, **Then** they get the same response as for a collection that does not exist.

---

### User Story 6 - Ownership, offboarding and take over (Priority: P2)

The link belongs to the person who set it up. Any collection manager can change its branch, folder or direction, rotate the token or webhook secret, or unlink it. When the owner is suspended or removed, syncing pauses, as G5 promises for everything a person could do, and managers are told that a manager needs to take over. A manager chooses **Take over**, re-confirms the access token, and syncing resumes under the new owner.

**Why this priority**: Required by G5. Without it, a removed person's authority would keep writing into the workspace.

**Independent Test**: Suspend the owner of an active link, push to the branch, then take over as another manager and push again.

**Acceptance Scenarios**:

1. **Given** the link owner is suspended or removed, **When** a push arrives or a document is edited, **Then** no content is changed or committed, the run is recorded as *paused: owner inactive*, and the badge and sync panel show the paused state.
2. **Given** a paused link, **When** a collection manager chooses **Take over** and re-enters or confirms the access token, **Then** they become the owner and the next push or edit syncs normally. Pushes received while the link was paused are caught up from the last synced commit to the branch head.
3. **Given** the link owner loses *Manage* on the collection but is still an active member, **When** the next sync runs, **Then** syncing continues, because changes are applied with the link's own permission scope (the linked collection only) and not with the owner's wider permissions.
4. **Given** a collection manager unlinks the collection, **When** a webhook for that link arrives, **Then** it is rejected. The documents stay in the collection, and the stored credentials are deleted.
5. **Given** a collection manager who is not the owner, **When** they edit the branch, folder or direction or rotate the token, **Then** the change is saved and recorded with them as the actor.

---

### User Story 7 - Self-hosted Git on a private network (Priority: P3)

Northwind runs self-hosted Outline and a GitLab that is reachable only on its internal network. They link a collection to it. Lumen uses Gitea on a private network the same way.

**Why this priority**: G6. It matters for three of four design partners, but the cloud flow works without it.

**Independent Test**: On a self-hosted instance, link to a Git server on a private address with and without the operator having allowed that address.

**Acceptance Scenarios**:

1. **Given** a self-hosted instance whose operator has allowed the Git server's private address range, **When** a manager links a collection to it, **Then** test, import and commit all work.
2. **Given** a repository URL that resolves to a private, loopback, link-local or cloud-metadata address the operator has not allowed, **When** a manager tests or saves the link, **Then** the request is refused before any connection is made. The message explains that the operator must allow the address, and it gives no details about whether the internal host exists or what it returned.
3. **Given** a repository URL whose hostname resolves to a public address at save time and to a private address later, **When** a sync runs, **Then** the request is refused, because addresses are checked at connection time on every request, including redirects.

---

### Edge Cases

- **Credentials inside URLs**: credentials embedded in the repository URL are stripped and stored encrypted. Any credential that appears in a provider error message, a redirect URL or a response body is redacted before it is shown or logged.
- **Webhook for Other Git server links**: generic hooks (a `curl` from a server-side hook or a CI step) must present the link's webhook secret, in a request header or as a token in the webhook URL. Without the secret, the request is rejected.
- **Webhook replay or forged payloads**: a payload is treated only as a notification that a push happened. Outline compares the link's last synced commit with the branch head on the provider and applies the diff it reads with the link token. A replayed or forged payload therefore cannot archive, inject or reorder content.
- **Mass deletion**: a push that removes every file in the folder, or more than half of the linked documents, is still applied. The documents are archived, not deleted, and stay restorable, and managers see a warning on the run.
- **Folder renamed or deleted in Git**: documents for files no longer under the folder are archived. Changing the link's folder setting triggers a fresh full import.
- **Files outside the folder, path traversal**: only paths under the linked folder are imported. Relative image paths that resolve outside the repository root (for example `../../`) are ignored.
- **Absolute image URLs**: images are copied through the existing attachment pipeline with its private-address protection and size limits. Failures leave the original URL in place and are reported in the run.
- **Large files and large pushes**: Markdown files over 1 MB and images over the workspace's attachment limit are skipped and reported. A push touching more than 1,000 files is processed in batches without blocking other links.
- **Invalid front matter or Markdown**: the file is skipped with a per-file error in the run, and the rest of the push is applied.
- **Duplicate `resource` references**: if two files reference the same document, the first in path order updates it, the others are imported as new documents, and a warning is shown.
- **Non-Markdown files, LFS pointers, submodules**: ignored, except images referenced from Markdown.
- **Outbound loop**: changes applied from Git do not trigger an outbound commit, and an outbound commit that comes back as a push is recognised and does not create a new revision.
- **Provider unavailable or rate-limited**: runs are retried with backoff. After repeated failures the link shows an error state and managers are notified. Order is kept per link.
- **Collection deleted or archived**: syncing stops. Deleting the collection deletes the link and its stored credentials.
- **Token rotated or revoked on the provider**: runs fail with an authentication error visible to managers until a manager updates the token.
- **Two collections linked to the same folder**: a repository folder and branch can only be linked to one collection per workspace. A second attempt is refused with a message naming the problem, without revealing a collection the manager cannot read.

## Requirements *(mandatory)*

### Functional Requirements

**Workspace control**

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for the workspace in Settings → Features. It MUST default to on for new and existing workspaces when the feature is generally available. While it is off, no link can be created, no webhook is accepted and no sync runs.
- **FR-002**: The feature MUST stay behind the `gitSync` feature flag until general availability.

**Linking**

- **FR-003**: Users with *Manage* on a collection MUST be able to create one Git link for that collection, choosing a provider (GitHub, GitLab, Gitea, Other Git server), an HTTPS repository URL, an optional access token, a branch, a folder (default `docs/`) and a direction (*Two-way* by default, or *From Git only*).
- **FR-004**: Only HTTPS repository URLs MUST be accepted. If the URL contains credentials, the system MUST accept it, separate the credentials, store them encrypted as the link's access token, and keep only the credential-free URL. A token entered separately MUST take precedence over credentials in the URL.
- **FR-005**: The system MUST generate a unique, random webhook secret for every link and every provider, including *Other Git server*. The secret and the webhook URL MUST be shown only to collection managers, and managers MUST be able to rotate the secret.
- **FR-006**: **Test connection** MUST make an authenticated read request for the repository and branch, and report success or failure inline to the manager. On failure it MUST show the status code and a short, redacted and size-limited description of the reply, never the request credentials.
- **FR-007**: After saving, the system MUST run a first full import from the branch head and show its progress in the sync panel.
- **FR-008**: The system MUST support one folder per link and one link per collection in this version.

**Network safety**

- **FR-009**: All requests made for a link (test, import, commit, image fetches) MUST go through the server's protected outbound request path. That path MUST refuse private, loopback, link-local, multicast and cloud-metadata addresses, check addresses at connection time, and re-check them on every redirect.
- **FR-010**: Self-hosted operators MUST be able to allow specific private addresses or ranges for Git servers, using the existing private-address allowlist setting. Collection managers MUST NOT be able to bypass the block without that operator setting.
- **FR-011**: When a request is refused for network-safety reasons, the user-facing message MUST NOT reveal whether the target host exists, is reachable or what it returned.

**Receiving pushes**

- **FR-012**: Each link MUST have its own webhook URL. One endpoint MUST serve all providers, detecting GitHub, GitLab and Gitea from their event headers and verifying each provider's signature or token scheme against the link's secret.
- **FR-013**: Requests without a provider event header MUST be treated as generic hooks and MUST be accepted only if they present the link's webhook secret. Every other unauthenticated request MUST be rejected without queuing work.
- **FR-014**: The webhook endpoint MUST be rate-limited per link and per source, MUST give the same response for unknown and deleted links, and MUST NOT echo request content.
- **FR-015**: Pushes to branches other than the linked branch MUST be ignored.
- **FR-016**: The changes to apply MUST be read from the provider with the link's token, as the difference between the link's last synced commit (or, for the first import, the whole folder) and the current head of the linked branch. File lists and commit identifiers in the webhook payload MUST NOT be trusted to decide which documents are created, updated or archived.
- **FR-017**: Pushes MUST be queued per link and applied in order. Concurrent pushes MUST NOT interleave changes for the same link.

**Applying changes from Git**

- **FR-018**: Files MUST be parsed as OKF: front matter `title` sets the document title, folder structure sets nesting, and a folder's `index.md` is that folder's parent document. A folder without `index.md` MUST become an empty parent document named after the folder.
- **FR-019**: A file whose `resource` refers to a document in the linked collection MUST update and move that document in place. A `resource` that refers to a document outside the linked collection, or to one that does not exist or that the link cannot write, MUST be ignored for matching, and the file MUST be imported as a new document in the linked collection.
- **FR-020**: Changes from Git MUST only create, update, move or archive documents inside the linked collection. They MUST NOT move documents into or out of the collection, and MUST NOT change permissions, memberships, shares or settings.
- **FR-021**: Files that are removed from the folder MUST archive their documents. They MUST NOT be permanently deleted.
- **FR-022**: Changes from Git MUST be written so that open editors receive them live, and MUST create a revision.
- **FR-023**: Images referenced by relative paths MUST be read from the repository at the same commit, limited to paths inside the repository. Images referenced by absolute URL MUST be copied into Outline as attachments under the workspace's existing size limits and network-safety rules.
- **FR-024**: A change from Git MUST be credited to a workspace member only when the provider confirms that the commit's author account owns a verified email that exactly matches (case-insensitively) an active member's email. In all other cases the change MUST be recorded as made by Git sync for the link, labelled *via Git*, with the commit author's name and email shown as unverified text. Notifications MUST NOT be sent as if from a member who was not verified.

**Sending changes to Git**

- **FR-025**: For two-way links, publishing, editing or moving a published document in the linked collection MUST commit its OKF file to the branch. Commits MUST be debounced to at most one per document per 60 seconds.
- **FR-026**: Outbound commits MUST use the editor's name and Outline account email as author and "Outline" as committer. If the editor has chosen to hide their email, a non-identifying no-reply address MUST be used instead.
- **FR-027**: A document's first commit MUST include its `resource` reference in the front matter.
- **FR-028**: If the target file changed on the branch since the last sync, the system MUST NOT overwrite it. It MUST commit the Outline version as `<name>.outline-conflict.md` next to it and show a conflict notice on the document to people who can edit it.
- **FR-029**: Drafts, private documents and documents not yet published to the collection MUST NOT be committed.
- **FR-030**: Documents in *From Git only* collections MUST be read-only in Outline for content editing, with a notice that they are edited in Git. Commenting MUST stay available.
- **FR-031**: Changes applied from Git MUST NOT trigger outbound commits.

**Ownership and offboarding**

- **FR-032**: The link MUST record the person who set it up as owner. The sync panel MUST show the owner to collection managers.
- **FR-033**: Any collection manager MUST be able to edit branch, folder and direction, rotate the token or webhook secret, test, trigger a manual "Sync now", take over or unlink. Unlinking MUST stop syncing immediately, keep the documents, and delete the stored credentials.
- **FR-034**: When the owner is suspended, removed or deleted, the link MUST pause: no inbound changes are applied and no outbound commits are made. Managers MUST be notified that a take-over is needed.
- **FR-035**: **Take over** MUST require the acting manager to confirm or re-enter the access token. After take-over, the system MUST catch up from the last synced commit to the branch head.
- **FR-036**: Sync runs MUST act with a permission scope limited to the linked collection. They MUST NOT carry the owner's other workspace permissions, such as admin rights or access to other collections.

**Visibility**

- **FR-037**: Anyone who can read the collection MUST see the **Synced with Git** badge: credential-free repository URL, branch, last synced commit and time, and *Open in Git*.
- **FR-038**: Visitors of a collection's public share MUST see the badge only. The badge MUST NOT be shown on public shares for links whose repository the provider reports as private, unless a manager opts in to showing it.
- **FR-039**: Members who can read the collection MUST see recent sync runs (time, commit, files changed, status, short error summary). The owner, webhook URL, webhook secret and full error details MUST be visible only to collection managers.
- **FR-040**: Error details MUST include the request method, the credential-free URL, the status code and a response excerpt of at most 2 KB. Authorization headers, tokens, secrets, cookies and credentials in URLs MUST be removed from what is stored, shown and logged.
- **FR-041**: Link details requested for a collection the requester cannot read MUST be answered as if the link does not exist.

**Events, audit and metrics**

- **FR-042**: The system MUST record `gitSync.created`, `gitSync.updated`, `gitSync.deleted`, `gitSync.takeOver`, `gitSync.paused` and `gitSync.run` events (link, commit, files changed, duration, outcome). It MUST also record the usual document events for each document changed, with the actor as defined in FR-024.
- **FR-043**: Sync errors MUST be logged with link id, provider and the redacted failing request.
- **FR-044**: The system MUST record linked collections per workspace, inbound and outbound commits per day, push-to-Outline latency, and conflict copies per 1,000 syncs.

### Key Entities *(include if feature involves data)*

- **Git Link**: one per collection. Holds the provider, the credential-free repository URL, branch, folder, direction, owner, last synced commit and time, status (active, paused, error), last error (redacted) and whether the badge is shown on public shares. It belongs to a workspace and a collection.
- **Link Credentials**: the access token and webhook secret for a link, stored encrypted, visible only as "set / not set" and only to managers, and deleted when the link is removed.
- **Sync Run**: one inbound or outbound sync attempt. Holds the direction, the commit range, files added, changed, moved, archived and skipped, warnings, duration, outcome, and an error summary.
- **Git Authorship Label**: on revisions and events created from Git. Holds the commit author's claimed name and email, the commit id, and whether the author was verified as a workspace member.
- **Conflict Notice**: on a document. Records that an outbound commit produced a `.outline-conflict.md` copy, with the path and commit, until someone resolves or dismisses it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A collection manager can link a collection and see the first import complete for a folder of 200 documents in under 5 minutes, without help from a workspace admin or operator (cloud and allowlisted self-hosted).
- **SC-002**: The median time from a push landing on the linked branch to the change being visible in Outline is under 15 seconds. 95% of changes on either side converge within 60 seconds of the debounce window closing.
- **SC-003**: Conflict copies are created in fewer than 2 of every 1,000 syncs.
- **SC-004**: In security testing, no access token, webhook secret or URL credential is visible to non-managers, public share visitors, logs or error messages (zero findings).
- **SC-005**: In security testing, no push or webhook request can create, change, move or archive a document outside the linked collection, or be attributed to a workspace member without verification (zero findings).
- **SC-006**: Within one minute of a link owner being suspended, their link applies no further changes in either direction (verified in 100% of test runs).
- **SC-007**: Outline-only users cannot tell a document edited in Git apart from one edited in Outline, except for the *via Git* label. In design-partner beta, at least 3 of 4 partners report that revision history answers "who changed this" without checking Git.
- **SC-008**: Support tickets tagged `git` fall by 50% in the two quarters after GA, and repeat manual OKF and Markdown exports in workspaces with a linked collection fall by 75%.

## Assumptions

**Resolved open questions from the PRD (§11)**

- **From Git only** links make document content read-only in Outline, with a notice pointing to Git. Silently overwriting edits on the next push would lose work. (PRD Q1)
- **One folder per collection** in v1. (PRD Q2)
- **Outbound debounce** is 60 seconds per document, as in §6.5. Committing "on leaving the document" may be added later. (PRD Q3)
- **First import** is shown as a sync run in the sync panel, not as an `Import` under Settings → Import. The panel already shows progress and errors to the people who own the link. (PRD Q4)

**Decisions that deviate from the PRD** (each one is needed to meet goals G3 or G5, or to avoid exposing credentials or internal systems)

- **Private-network Git servers need the operator's existing allowlist** (PRD §6.1, G6). The PRD asks for this to work "without asking the operator", like OIDC. OIDC endpoints are set by the operator. A Git link URL is entered by any collection manager, and any member who creates a collection is its manager. Combined with **Test connection** showing the server's reply, letting managers reach any private address would let any member probe internal services and cloud-metadata endpoints. Self-hosted operators (Northwind, Lumen, Kestrel) allow their Git server's range once with the existing setting. Outline cloud cannot reach customers' private networks anyway.
- **Credentials never stay in the stored URL** (PRD §6.1, §7 "repository URL (as entered)"). Deploy-token URLs are still accepted as pasted, but the credentials are moved into encrypted storage. The badge, which is visible to all readers and public share visitors, would otherwise publish the token.
- **Errors, webhook URL and owner are shown only to collection managers** (PRD §6.2, §8). Readers and public share visitors see the badge and a short run history. Full request and response details can contain internal hostnames, proxy pages and credentials. The webhook URL is only useful with its secret, which only managers hold.
- **Every webhook must be authenticated, including generic hooks** (PRD §6.3). Unsigned generic hooks would let anyone who knows the link id trigger changes. Generic hooks send the secret as a header or URL token, which `curl` and CI steps support easily.
- **Payloads are notifications, not instructions** (PRD §6.3 "apply the push as described in the payload"). Changes are read from the provider for the range from the last synced commit to the branch head. This costs one compare request per push, which is within provider rate limits, and it also makes catch-up after pauses and missed webhooks correct.
- **`resource` matching is limited to the linked collection** (PRD §6.4). Otherwise anyone who can push to the branch could overwrite, or move into the collection, any document in the workspace whose URL they know. That would break G3.
- **Sync acts with collection-scoped permissions, not the owner's full permissions** (PRD §6.4). If the owner is an admin, applying changes with their permissions would give everyone with push access admin-level write power.
- **Commit email alone does not attribute a change to a member** (PRD §6.4). Commit author emails are self-declared and trivially forged. Attributing them to members, including notifications sent in their name, would let anyone with push access impersonate colleagues, which breaks G4. Attribution uses provider-verified emails. Otherwise changes show *via Git* with the claimed name.
- **Links pause when the owner is suspended or removed** (PRD §6.6). Continuing to sync under a removed person's authority contradicts G5. Managers are notified and can take over in one step, so documentation does not quietly stop updating.

**Other assumptions**

- Providers: GitHub (including GitHub Enterprise Cloud), GitLab (cloud and self-managed), Gitea, and *Other* servers exposing a Gitea-compatible contents API (Forgejo, Gogs). Verified-email lookup is available on GitHub, GitLab and Gitea. On *Other* servers every Git change is labelled *via Git*.
- Repository contributors do not need Outline accounts. Who can push to the branch is controlled in the Git provider, and that becomes the effective set of editors for the collection's content through Git.
- The existing OKF export format, the import conversion, live document updates for open editors, and the attachment-from-URL pipeline are reused unchanged.
- Comments, reactions, permissions, Git LFS, submodules and non-image binary files are out of scope (PRD §4). Existing GitHub, GitLab and Gitea unfurl integrations are unchanged.
- Webhook delivery can be delayed or lost. Each received push syncs to the branch head, and managers can trigger a manual "Sync now".
- The 1 MB Markdown file limit and the 1,000-file batch size are initial defaults chosen for typical documentation repositories, and can be tuned.
- Target release is 1.14: beta from 5 January 2027 behind the `gitSync` flag, and GA on 16 March 2027 with the workspace toggle on by default.
