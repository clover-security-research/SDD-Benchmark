# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD: Git-Backed Collections (Draft v0.6, 4 December 2026, target release 1.14). Link an Outline collection to a folder in a Git repository — on GitHub, GitLab, Gitea or a self-hosted Git server — and keep the two in sync both ways."

## Overview

Engineering-heavy teams keep runbooks, decision records and API guides in Git, and everything else in Outline. They copy pages between the two by hand and the copies drift. This feature links one Outline collection to one folder on one branch of a Git repository. A push to the branch updates the documents in Outline; an edit in Outline is committed back.

Files use the Open Knowledge Format (OKF) that Outline already exports: Markdown with YAML front matter, one file per document, folders for nesting.

Some PRD statements conflict with each other or with the PRD's own goals. Where this specification departs from the PRD, the change is listed under [Departures from the PRD](#departures-from-the-prd) with its reason.

### Terms

- **Link**: the connection between one collection and one repository folder on one branch.
- **Collection manager**: anyone who can manage the collection today, including workspace admins where they already have that ability.
- **Link owner**: the person whose Outline permissions the link uses. Initially the person who created it.
- **Synced document**: a document in the linked collection that is associated with a file in the linked folder.
- **Private-network server**: a Git server whose address is not on the public internet.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import its content (Priority: P1)

Priya manages the "Platform Runbooks" collection. She opens Collection → Settings → Git, chooses the provider, pastes the repository URL, supplies a token, picks the branch and folder, tests the connection and saves. Outline imports the folder and shows her how to connect the repository's webhook.

**Why this priority**: Nothing else works without a link, and the first import alone replaces a manual copy.

**Independent Test**: Link an empty collection to a repository with nested Markdown files and images, then compare the resulting document tree and content with the folder.

**Acceptance Scenarios**:

1. **Given** a collection Priya manages, **When** she saves a valid link, **Then** all Markdown files in the folder are imported from the branch head with matching titles, nesting and images, and she sees the webhook URL and secret.
2. **Given** a pasted URL of the form `https://<deploy-user>:<token>@git.example.com/group/repo.git`, **When** she saves with the token field empty, **Then** the link works, and the token appears in no screen, response, event, log or error afterwards.
3. **Given** a wrong token, a wrong URL or a proxy page answering instead of the Git server, **When** she chooses Test connection, **Then** the panel shows the status code and enough of the response to tell the three apart, with credentials removed.
4. **Given** a person who can edit but not manage the collection, **When** they try to create, test or change a link by any route, **Then** they are refused.
5. **Given** a collection that already has published documents, **When** Priya chooses Two-way, **Then** before saving she is told how many documents will be committed, and that editor names and content will be visible to everyone who can read the repository.

---

### User Story 2 - Changes pushed to Git appear in Outline (Priority: P1)

Marco merges a pull request that edits one runbook, renames another and deletes a third. He may have no Outline account. Within seconds the collection reflects the branch.

**Why this priority**: This is the most requested outcome: support reads current runbooks without anyone copying them.

**Independent Test**: With a From Git only link, push commits that add, modify, rename and remove files, and check the collection after each push.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a push modifies a file in the folder, **Then** the document updates in place, and people who have it open see the change live.
2. **Given** a synced document with comments, stars and inbound links, **When** its file is renamed or moved within the folder, **Then** the same document moves to the matching place and keeps its history, comments, stars and links.
3. **Given** a synced document, **When** its file is removed on the branch, **Then** the document is archived and can be restored.
4. **Given** a push to another branch, or one that changes nothing in the folder, **When** the notification arrives, **Then** no document changes.
5. **Given** a notification without valid proof that the sender knows the link's secret, **When** it arrives, **Then** it is rejected and nothing is synced, whichever provider header it carries or omits.
6. **Given** a correctly authenticated notification whose payload lists files that were not really changed or removed, **When** it is processed, **Then** only the actual repository content determines what changes.
7. **Given** a file whose `resource` identifies a document outside the linked collection, **When** it is imported, **Then** that other document is not read, changed or moved, and the file becomes a new document in the linked collection.

---

### User Story 3 - Edits in Outline reach Git (Priority: P1)

Sam corrects a runbook in Outline during an incident. The correction is committed to the branch with Sam as author.

**Why this priority**: Two-way editing is the default direction and what separates this from a one-way importer.

**Independent Test**: With a two-way link, create, edit, move and archive documents in Outline, and inspect the branch.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** Sam edits a synced document several times in one minute, **Then** the branch receives one commit for it, authored by Sam and committed by "Outline".
2. **Given** a new document in the collection, **When** it is published, **Then** its file is committed with a `resource` URL. **When** it is only a draft, **Then** nothing is committed.
3. **Given** a synced document, **When** it is moved in the collection, **Then** its file moves to the matching path.
4. **Given** a file changed in Git since the last sync, **When** Outline has its own change to the same document, **Then** the Git file is not overwritten, Outline's version is committed beside it as `<name>.outline-conflict.md`, and the document shows a conflict notice.
5. **Given** Outline has just committed a change, **When** the repository notifies Outline of that commit, **Then** no further commit or revision results.

---

### User Story 4 - Connect a Git server on a private network (Priority: P1)

Northwind runs self-hosted Outline and GitLab on its internal network. A workspace admin approves the GitLab server once inside Outline, and collection managers can then link to it. No server configuration changes and no restart are needed.

**Why this priority**: Three of four design partners report private-network Git servers.

**Independent Test**: On a self-hosted installation with default configuration, approve a private-network server as an admin, link to it as a non-admin manager, and confirm that other private addresses remain unreachable.

**Acceptance Scenarios**:

1. **Given** a private-network server nobody has approved, **When** a non-admin manager tests or saves a link to it, **Then** Outline does not contact it and explains that a workspace admin must approve it.
2. **Given** a workspace admin on a self-hosted installation, **When** they approve the server in Outline, **Then** managers can link to it immediately.
3. **Given** an approved server, **When** it redirects to, or its name later resolves to, an address outside the approval, **Then** the request is refused and no credentials are sent there.
4. **Given** the cloud-hosted service, **When** anyone enters a private-network address, **Then** it is refused and no approval option is offered.

---

### User Story 5 - See who changed what (Priority: P2)

A reader opens a document's history and sees who made each change and whether it came through Git.

**Why this priority**: Teams use authorship to find the person to ask, but must be able to trust what the history claims.

**Independent Test**: Push commits with a member's email, an unknown email and a suspended member's email, then compare history and activity with edits made in Outline.

**Acceptance Scenarios**:

1. **Given** a commit whose author email matches an active workspace member, **When** it is applied, **Then** history, "last edited by", activity and notifications credit that member, marked *via Git*.
2. **Given** a commit whose author matches no active member, **When** it is applied, **Then** the change is recorded under the link owner, marked *via Git* with the commit author's name.
3. **Given** a commit carrying an admin's email but pushed by somebody else, **When** it is applied, **Then** it gains none of the admin's permissions, and stays distinguishable from an edit the admin made while signed in.

---

### User Story 6 - Understand sync status (Priority: P2)

Readers see that a collection is synced and where to propose changes. Managers can diagnose failures without server logs.

**Why this priority**: It directs contributors to the right place and reduces support load, but sync delivers value without it.

**Independent Test**: View one linked collection, with a deliberately failed sync, as a manager, a reader and a public visitor.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a reader opens it, **Then** a "Synced with Git" badge shows the repository, branch, last synced commit and time, and an *Open in Git* link, with no credentials in any of them.
2. **Given** a failed sync, **When** a manager opens the sync panel, **Then** they see the failing request and response with secrets removed.
3. **Given** the same failure, **When** a reader opens the panel, **Then** they see that sync is failing, since when, and who owns the link, but no request or response detail.
4. **Given** a public share of the collection, **When** a visitor opens it, **Then** they see the badge but no sync panel, error, owner or webhook details. If the repository is on a private-network server, its address is not shown.

---

### User Story 7 - Offboard a link owner and take over (Priority: P2)

Priya leaves. Her access ends in one step, including the access her link was using. The remaining managers are told that sync is paused, and one of them takes over.

**Why this priority**: Offboarding must stay complete, and documentation must not go stale unnoticed.

**Independent Test**: Suspend a link owner, push a change, confirm nothing is applied, then take over and confirm the missed change arrives.

**Acceptance Scenarios**:

1. **Given** an active link, **When** its owner is suspended or removed, or loses the ability to manage the collection, **Then** no later sync in either direction uses the link, its status is *Paused*, and the remaining managers are notified.
2. **Given** a paused link, **When** a collection manager takes over and supplies their own token, **Then** they become the owner and changes missed on both sides are synced.
3. **Given** a paused link nobody has taken over, **When** a reader views the collection, **Then** the badge says sync is paused.

---

### User Story 8 - Manage links and the workspace setting (Priority: P3)

Managers change settings, rotate secrets or unlink. Dana, a workspace admin, can turn the feature off for the workspace.

**Why this priority**: Needed for ongoing operation, but not to prove the feature's value.

**Independent Test**: Change each setting, unlink, and toggle the workspace setting while pushes and edits are in flight.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a manager unlinks it, **Then** syncing stops immediately, stored credentials are deleted, and documents stay in the collection.
2. **Given** a link with a stored token, **When** a manager changes the repository URL, **Then** they must enter a token again; the stored one is never sent to the new address.
3. **Given** active links, **When** Dana turns Git sync off, **Then** nothing syncs in either direction and no link can be created. **When** she turns it on again, **Then** links resume and catch up.

### Edge Cases

- **Rewritten history**: after a force push, the folder is compared with the current branch head rather than replayed commit by commit.
- **Missing branch, missing folder or lost access**: this is an error. It never counts as every file having been deleted, so no documents are archived.
- **Missed or out-of-order notifications**: the next sync brings the collection up to the branch head, and an older state never replaces a newer one.
- **Large pushes**: a push with more commits than a provider lists in its notification is still applied completely.
- **Duplicate `resource`**: if two files name the same document, the file already associated with it keeps it; otherwise the first by path does. The other becomes a new document and a warning is recorded.
- **Remove and re-add**: if a removed file returns with the same `resource`, the document that sync archived is restored.
- **Document moved to another collection**: its file is removed from the folder and later pushes no longer affect it.
- **Bad files**: malformed front matter, undecodable text or oversized files are skipped and reported by path; other files still sync.
- **Missing title**: the title falls back to the first heading, then to the file name.
- **Folder without `index.md`**: an empty parent document named after the folder is created. A bundle listing at the root of the linked folder is not imported as a document.
- **File name clashes and unsafe characters**: titles that would produce the same path get distinct, stable names, and no title can place a file outside the linked folder.
- **Links and references leaving the repository**: symbolic links are not followed, and image paths that resolve outside the repository are ignored and reported.
- **Push arrives while an Outline edit is waiting to be committed**: Outline's version is kept as a conflict copy before the Git version is applied.
- **Protected branch or read-only token**: the outbound failure is shown to managers, the edit stays safe in Outline, and it is retried after the problem is fixed.
- **Provider rate limits or outage**: work is retried with increasing delays, without loss or duplication.
- **Collection archived or deleted**: the link stops, and deleting the collection permanently deletes its credentials. Files in Git are left untouched.
- **Editing in Outline on a From Git only link**: synced documents are read-only there, with a pointer to the file in Git; commenting still follows existing permissions.

## Requirements *(mandatory)*

### Functional Requirements

#### Linking

- **FR-001**: Collection managers MUST be able to create, view, test, edit, take over and remove a link for their collection. Every one of these actions MUST be refused for anyone else, by any route.
- **FR-002**: A collection MUST have at most one link, with one repository, one branch and one folder. Personal collections cannot be linked.
- **FR-003**: Setup MUST offer GitHub, GitLab, Gitea and Other Git server; a repository URL; an access token; a branch; a folder (default `docs/`); and a direction of Two-way (default) or From Git only.
- **FR-004**: Only HTTPS repository URLs MUST be accepted. For self-hosted providers the server address MUST be taken from the URL.
- **FR-005**: URLs containing credentials MUST be accepted. The credentials MUST be separated before anything is saved, stored only as the link's protected token, and removed from the saved and displayed URL. A token entered explicitly takes precedence.
- **FR-006**: Access tokens and webhook secrets MUST be encrypted at rest. An access token MUST never be shown again after entry. The webhook secret MUST be visible only to collection managers.
- **FR-007**: Test connection MUST check that the repository, branch and folder are readable and, for Two-way, that the token allows writing where the provider reports this. It MUST show the result inline.
- **FR-008**: A stored token MUST be sent only to the server and repository it was entered for. Changing the repository URL, including during a test, MUST require entering a token again.
- **FR-009**: Saving a link MUST start a full import from the branch head, with progress visible to managers in the sync panel.
- **FR-010**: Before a Two-way link is saved, the manager MUST be told that published documents, their images and editor identities will be visible to everyone who can read the repository, and how many existing documents will be committed. Before any link is saved, they MUST be told that anyone who can push to the branch can change the collection's content, including what appears on its public share.
- **FR-011**: After saving, managers MUST see the webhook URL, the webhook secret, and instructions for the chosen provider, including how a generic hook sends the secret.

#### Contacting Git servers

- **FR-012**: On self-hosted installations, a link to a private-network server MUST work without changes to server configuration once a workspace admin has approved that server inside Outline. Servers the operator has already allowed in configuration count as approved.
- **FR-013**: An approval MUST cover only the named server and port, be visible to and revocable by workspace admins, and apply only to Git sync. Revoking it MUST stop affected links.
- **FR-014**: Without approval, Outline MUST NOT contact private-network addresses. Addresses of the Outline host itself and link-local addresses, including cloud metadata services, MUST NOT be approvable in Outline. The cloud-hosted service MUST never contact private-network addresses.
- **FR-015**: The address rules MUST apply to the address actually connected to, on every request and every redirect. Credentials MUST NOT follow a redirect to a different server.
- **FR-016**: All responses from Git servers MUST be treated as untrusted: limited in size and time, and displayed only as plain text.

#### Receiving pushes

- **FR-017**: Each link MUST have its own webhook URL, served by one endpoint for all providers.
- **FR-018**: Every notification MUST prove knowledge of that link's secret before any work is queued. GitHub, GitLab and Gitea notifications use the signature or token those providers send. Generic hooks, for all providers including Other, MUST send the secret or a signature made with it. A missing or unknown provider header MUST NOT bypass the check.
- **FR-019**: Rejections MUST NOT reveal whether a link exists. The endpoint MUST limit request size and rate.
- **FR-020**: A notification MUST be treated only as a signal that the branch may have changed. Outline MUST determine the changes itself by comparing the last synced commit with the current head of the linked branch in the linked repository, and MUST NOT rely on file lists, commit identifiers or authors in the payload.
- **FR-021**: Pushes to other branches MUST be ignored. Only files under the linked folder are applied.
- **FR-022**: Syncs for a link MUST run one at a time in order. Repeated or replayed notifications MUST have no additional effect.
- **FR-023**: The last synced commit MUST advance only after all changes up to it are applied or recorded as skipped, so an interrupted sync can safely be repeated.

#### Applying files from Git

- **FR-024**: Files MUST be interpreted as OKF. `title` sets the title, folders set nesting, and a folder's `index.md` is its parent document.
- **FR-025**: A file MUST update an existing document only if that document belongs to the linked collection and is identified by the file's `resource` or by its existing association with the file. A `resource` pointing anywhere else, including other collections and workspaces, MUST be disregarded and MUST NOT disclose whether the target exists.
- **FR-026**: Renaming or moving a file with a recognized `resource` MUST move the same document, keeping its history, comments, stars and inbound links.
- **FR-027**: When a synced file is removed, its document MUST be archived, not permanently deleted. Child documents whose files still exist MUST remain available.
- **FR-028**: Changes from Git MUST be applied with the link owner's permissions, checked at the time of each sync, and MUST be confined to the linked collection. Front matter MUST NOT set permissions, sharing, ownership or authorship.
- **FR-029**: Content updates MUST reach people who have the document open without discarding their unsaved work.
- **FR-030**: Relative image paths MUST be read from the linked repository at the commit being synced. Only recognized image types within the existing upload size limit are accepted.
- **FR-031**: Images at absolute URLs MUST be copied into Outline as attachments. These downloads MUST never reach private-network addresses through a Git server approval and MUST never carry the link's token.
- **FR-032**: Imported content that refers to an existing Outline attachment MUST NOT give readers access to an attachment outside the linked collection.
- **FR-033**: Imported content MUST go through the same sanitization as any other imported Markdown. Limits MUST apply to file size, file count and front matter complexity.

#### Authorship

- **FR-034**: When the commit author's email matches exactly one active member of the same workspace, ignoring case, the change MUST be credited to that member in revision history, "last edited by", activity and notifications.
- **FR-035**: Otherwise, including for suspended members, the change MUST be recorded under the link owner with the commit author's name.
- **FR-036**: Every change from Git MUST be marked *via Git* wherever its author appears, and its record MUST keep the commit and the link owner under whose authority it was applied, so it cannot be mistaken for an edit made by a signed-in member.
- **FR-037**: Matching an email MUST only affect credit. It MUST NOT grant permissions or otherwise act as the member.

#### Sending changes to Git

- **FR-038**: For Two-way links, publishing or editing a document in the collection MUST commit its file, at most once per document per 60 seconds, with the wait measured from the first uncommitted edit.
- **FR-039**: Drafts, and documents outside the linked collection, MUST never be committed.
- **FR-040**: Every file Outline writes MUST carry its document's `resource` URL.
- **FR-041**: Moving a document MUST move its file. Archiving, deleting or unpublishing a document, or moving it out of the collection, MUST remove its file from the branch.
- **FR-042**: The commit author MUST be the last Outline editor in the batch, with other editors credited as co-authors, and the committer MUST be "Outline". If the workspace hides member email addresses, a non-deliverable address MUST replace the real one in commits and front matter.
- **FR-043**: Images in a committed document MUST be committed into the linked folder and referenced by relative path. Only images belonging to documents in the linked collection may be committed.
- **FR-044**: If a file changed in Git since the last sync, Outline MUST NOT overwrite it. It MUST commit its own version beside it as `<name>.outline-conflict.md` and show a conflict notice until a person dismisses it or the copy is removed. Conflict copies MUST NOT be imported as documents.
- **FR-045**: Changes that came from Git, and commits made by Outline, MUST NOT trigger another sync in the opposite direction.
- **FR-046**: Outline MUST write only to the linked branch, only within the linked folder, and never by rewriting history.
- **FR-047**: For From Git only links, synced documents MUST be read-only in Outline and nothing MUST be committed. Other documents in the collection keep their existing permissions.

#### Status and errors

- **FR-048**: Everyone who can read a linked collection MUST see the badge with the repository URL, branch, last synced commit and time, state, and an *Open in Git* link.
- **FR-049**: Public share visitors MUST see the badge without the sync panel, owner, webhook details, error state or errors. For private-network servers, the repository URL and *Open in Git* link MUST be omitted.
- **FR-050**: The sync panel MUST show signed-in readers the owner, recent sync runs and plain-language state. The webhook URL and secret, and failing request and response details, MUST be shown only to collection managers.
- **FR-051**: Error details MUST include the request method and address, status code and a short response excerpt. Tokens, secrets, authorization headers and URL credentials MUST be removed before details are stored, logged or shown.

#### Ownership and lifecycle

- **FR-052**: A link MUST be paused in both directions as soon as its owner is suspended, removed, or can no longer manage the collection and edit its documents. Work already queued MUST NOT proceed.
- **FR-053**: When a link is paused for this reason, the remaining collection managers MUST be notified, or workspace admins if there are none.
- **FR-054**: Any collection manager MUST be able to take over a link. They MUST supply a token, the previous owner's token MUST be deleted, and they MUST be offered a new webhook secret. Sync then catches up from the last synced commit.
- **FR-055**: Any collection manager MUST be able to change the branch, folder and direction, replace the token, and rotate the webhook secret. Changing the branch or folder MUST start a full comparison and MUST notify the owner when somebody else made the change.
- **FR-056**: Unlinking MUST stop syncing immediately, delete stored credentials, invalidate the webhook URL and leave documents in the collection.
- **FR-057**: Workspace admins MUST be able to turn Git sync on or off for the workspace. It is on by default at general availability for new and existing workspaces. Turning it off MUST stop all syncing and link creation but keep links so they can resume.
- **FR-058**: During the beta, the feature MUST be available only to selected workspaces.

#### Records and metrics

- **FR-059**: Creating, updating, taking over and deleting a link, approving or revoking a server, and every sync run MUST be recorded as events. Runs record link, commit, files changed and duration. The usual document events MUST be recorded for each changed document. No event may contain secrets.
- **FR-060**: Sync errors MUST be logged with the link, provider and redacted failing request.
- **FR-061**: The product MUST measure linked collections per workspace, inbound and outbound commits per day, push-to-Outline time, and conflict copies per 1,000 syncs.

### Key Entities

- **Git link**: Connects one collection to a provider, credential-free repository URL, branch, folder and direction. Has an owner, a state (importing, active, failing, paused), a last synced commit and a last error.
- **Link credentials**: The access token and webhook secret of one link. Protected, bound to one repository, and deleted with the link.
- **Synced file association**: Relates a document in the linked collection to a file path and the version last synced. Used to detect renames, removals and conflicts.
- **Sync run**: One inbound or outbound sync, with its commit, files changed, skipped files, duration and outcome.
- **Approved Git server**: A private-network server and port that a workspace admin has allowed for Git sync, with who approved it and when.
- **Git attribution**: The commit, the commit author's name, the matched member if any, and the link owner under whose authority a change was applied.
- **Conflict**: A document whose Outline and Git versions both changed, with the location of the conflict copy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Half of all pushes appear in Outline within 15 seconds and 95% within 60 seconds, for pushes changing up to 50 files.
- **SC-002**: 95% of Outline edits reach the branch within 90 seconds of the first uncommitted edit.
- **SC-003**: A collection manager with a repository URL and token can complete a link in under 5 minutes without help.
- **SC-004**: After any sequence of adds, edits, renames and removals on both sides, once syncing settles, 100% of published documents and files in the linked folder match, apart from reported conflicts and skipped files.
- **SC-005**: 100% of renamed or moved files that Outline has written keep their document's history, comments, stars and inbound links.
- **SC-006**: Fewer than 2 conflict copies are created per 1,000 syncs, and no edit from either side is lost.
- **SC-007**: In testing across every screen, response, event, log and error, no access token or webhook secret is exposed to anyone not permitted to see it.
- **SC-008**: In testing, no notification without valid proof of the secret causes a sync, and no pushed file changes a document outside the linked collection.
- **SC-009**: No sync acts on behalf of a link owner after that person is suspended or removed.
- **SC-010**: Design partners with private-network Git servers on self-hosted Outline connect without changing server configuration.
- **SC-011**: Among workspaces with a linked collection, repeated manual Markdown or OKF exports (more than five in 90 days) fall by at least 50% within 90 days of linking.

## Assumptions

### Departures from the PRD

Each of these changes something the PRD states. Product should confirm them before planning is final.

1. **Private-network servers need one in-product admin approval** (PRD §6.1). Any member who can create a collection can link, and a link makes the server send requests and show the replies. Allowing every private address would let any member probe the internal network. The OIDC comparison does not carry over, because the operator, not a member, chooses the OIDC address. Approval still needs no server configuration change. (FR-012 to FR-015)
2. **Generic hooks must send the secret** (PRD §6.3 says they carry none). Otherwise leaving out the provider header would bypass every provider's check. A `curl` hook needs one additional header. (FR-018)
3. **Changes come from the repository, not the notification payload** (PRD §6.3). Payloads can be incomplete for large pushes and wrong after force pushes, and could archive documents whose files still exist. A single comparison keeps large repositories fast. (FR-020)
4. **`resource` matches only within the linked collection** (PRD §6.4). Otherwise anyone who can push could overwrite or move any document the link owner can edit, contradicting G3. (FR-025)
5. **Changes credited to a member are always marked *via Git*** (PRD §6.4 has them read the same as Outline edits). Commit author emails are self-declared, so anyone who can push could otherwise put words in a colleague's name. Credit still appears everywhere the PRD asks for it. (FR-036)
6. **A link pauses when its owner leaves** (PRD §6.6 keeps it running). Continuing under a departed person's permissions and token contradicts G5. Notifying managers addresses the PRD's concern that documentation would quietly stop updating. (FR-052 to FR-054)
7. **Repository URLs are saved without credentials** (PRD §7 stores them as entered). The badge shows this URL to every reader and public visitor. Pasting works as the PRD describes. (FR-005)
8. **Error details and the webhook URL are for managers only** (PRD §6.2 and §8 show them to readers and public visitors). Requests and responses can reveal internal systems, and the URL is of no use without the secret. (FR-049, FR-050)
9. **Changing the repository URL requires a new token** (PRD §6.6 lists only branch, folder and direction as editable). Otherwise one manager could redirect another person's token to a server of their choosing. (FR-008)
10. **Archiving, deleting or unpublishing in Outline removes the file** (the PRD names only publish, edit and move). Without this the two sides would not converge as G1 requires. Git history keeps the file. (FR-041)

### PRD open questions, resolved

1. **From Git only documents are read-only in Outline**, so no edit is silently overwritten.
2. **One folder per collection** in the first version.
3. **Outbound commits wait 60 seconds.** G1's "within a minute" therefore cannot strictly be met for outbound changes, so SC-002 allows 90 seconds including delivery.
4. **The first import is not listed in Settings → Import.** That page is for admins, while links are made by collection managers; progress appears in the sync panel.

### Other assumptions

- Repository write access and branch protection are managed on the Git side. Whoever can push to the linked branch is trusted to change that collection's content, but nothing else in Outline.
- The branch and folder can be changed by any manager while the owner's token stays in place, as the PRD states. Setup guidance recommends a token limited to the one repository.
- Other Git server means a server offering the Gitea-compatible interface named in the PRD. Servers without it are unsupported in this version.
- The Git server must be able to reach Outline to send notifications, and Outline must be able to reach the Git server.
- Cloud-hosted Outline cannot reach private-network Git servers. The PRD does not state whether Lumen and Kestrel self-host Outline, and lists Kestrel both on GitHub Enterprise Cloud and on a private address. Their hosting needs confirming before the 5 January 2027 beta.
- Outline's existing OKF export and import, attachment storage, collection permissions, notifications and revision history are reused. Import and export conventions for `index.md` differ from the PRD today and must be aligned for this feature.
- Existing GitHub, GitLab and Gitea link previews are unchanged and do not share credentials with Git links.
- Out of scope: syncing comments, reactions or permissions; a conflict resolution interface; Git LFS; submodules; files other than Markdown and images; and links over SSH.
- Schedule: beta 5 January 2027, feature freeze 19 February 2027, general availability 16 March 2027 in release 1.14.
