# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD: Git-Backed Collections (Draft v0.6). Link an Outline collection to a folder in a Git repository (GitHub, GitLab, Gitea or another self-hosted Git server) and keep the two in sync in both directions, using the existing Open Knowledge Format (OKF) bundle as the file format."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import from Git (Priority: P1)

Priya, a collection manager, opens the collection's Git settings, picks a provider, enters the repository URL, an access token, a branch, a folder and a direction. She tests the connection, saves, and sees the webhook address and (where the provider supports one) the webhook secret to put into the repository's webhook settings. Outline immediately runs a first full import from the head of the branch, so the collection fills with the documents in the folder.

**Why this priority**: Without linking and a first import nothing else has value. This alone delivers the core "runbooks from Git are visible in Outline" need.

**Independent Test**: Link an empty collection to a repository folder containing a few Markdown files in folders; verify the documents, titles and nesting appear, and that a failing connection test shows the status code and response.

**Acceptance Scenarios**:

1. **Given** a collection manager and a reachable repository, **When** they save a valid link, **Then** the first import creates one document per Markdown file with nesting following the folder tree and a folder's `index.md` as the parent document.
2. **Given** a repository URL that embeds deploy-token credentials, **When** the manager saves it with no separate token, **Then** the link works, and the credentials are kept as a secret and never shown again in the repository URL or anywhere else.
3. **Given** a wrong token, a wrong URL or a proxy page in front of the server, **When** the manager runs *Test connection*, **Then** the result shows the status code and the server's response (with any credentials redacted) so the cause can be told apart.
4. **Given** a user without Manage permission on the collection, **When** they try to link, edit, test, take over or unlink, **Then** the action is refused.
5. **Given** a collection that already has a link, **When** a manager tries to create a second one, **Then** it is refused (one link per collection).
6. **Given** the workspace admin has turned Git sync off, **When** anyone tries to link, or a webhook arrives for an existing link, **Then** nothing is linked or imported.

---

### User Story 2 - Pushes to Git update Outline, including from people without accounts (Priority: P1)

Marco pushes Markdown changes to the linked branch. Within seconds the changed pages update in Outline, removed files are archived, and open editors see the change live. Marco has no Outline account (or is a Viewer) and does not need one.

**Why this priority**: This is the headline value for engineering teams (G2) and the reason for the integration.

**Independent Test**: Send a push notification for a changed, an added and a removed file; verify the document updates, a new document appears and the removed one is archived; verify a push to another branch changes nothing.

**Acceptance Scenarios**:

1. **Given** a link, **When** a genuine push to the linked branch modifies a file under the folder, **Then** the matching document's content is updated and an open editor shows the change without reloading.
2. **Given** a push to a different branch, **When** the notification arrives, **Then** it is ignored.
3. **Given** a push removing a file, **When** it is processed, **Then** its document is archived (not permanently deleted).
4. **Given** several pushes in quick succession, **When** they are processed, **Then** they are applied in the order they were pushed, per link.
5. **Given** a file whose front matter carries the `resource` of a document in this collection, **When** it is renamed or moved in Git, **Then** the same document is updated and moved to match the new location, retaining history, comments, stars and inbound links.
6. **Given** a file with no `resource`, **When** it is imported, **Then** a new document is created in the collection.
7. **Given** a file whose `resource` refers to a document in a different collection or workspace, or to nothing, **When** it is imported, **Then** that other document is never modified; the file is treated as a new document in the linked collection.
8. **Given** a document that references images by relative path or by absolute URL, **When** it is imported, **Then** relative images are read from the repository at the same commit and absolute-URL images are copied into Outline as attachments.
9. **Given** a push request that does not carry a valid signature or token for a link that has one configured, **When** it arrives, **Then** it is rejected and nothing is imported, including when the provider header has been omitted.

---

### User Story 3 - Edits in Outline are committed back to Git (Priority: P2)

Sam edits a runbook during an incident. Within about a minute after he stops editing, the document's file is committed to the linked branch with Sam as the commit author and "Outline" as the committer. Moving a document moves the file. If the file changed in Git since the last sync, Outline does not overwrite it; it commits its version beside it as `<name>.outline-conflict.md` and shows a conflict notice on the document.

**Why this priority**: Completes "two editors, one source of truth", but the product delivers value for Git-first teams without it.

**Independent Test**: Edit a published document in a two-way linked collection; verify one commit appears after the debounce window with the right author; edit the file in Git and in Outline concurrently and verify the conflict copy and notice.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a document is published or edited, **Then** a single commit per document per 60 seconds of quiet time is made, with the editor as author and "Outline" as committer.
2. **Given** a new document, **When** it is first committed, **Then** its file carries its `resource` URL in the front matter.
3. **Given** a document moved in Outline, **When** the change syncs, **Then** the file is moved in the repository.
4. **Given** the file changed in Git since the last sync, **When** Outline would commit, **Then** the Git file is untouched, the Outline version is committed as `<name>.outline-conflict.md`, and the document shows a conflict notice.
5. **Given** a *From Git only* link, **When** documents are edited, **Then** nothing is committed to Git.
6. **Given** a commit that Outline itself made, **When** the resulting push notification arrives, **Then** it does not cause a re-import loop, and conflict copies are not imported as documents.
7. **Given** draft (unpublished) documents, **When** they are edited, **Then** nothing is committed until they are published.

---

### User Story 4 - Everyone can see sync status; managers can diagnose problems (Priority: P2)

Every reader of a linked collection sees a "Synced with Git" badge with the repository, branch, last synced commit and time, and an *Open in Git* link. Clicking it opens the sync panel with recent sync runs and the last error, shown with the request Outline made and the response it received so repository maintainers can fix it.

**Why this priority**: Makes the integration trustworthy and self-service, but sits on top of the sync itself.

**Independent Test**: View a linked collection as a reader, as a manager and as a public share visitor; trigger a failing sync; verify what each can see.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** any user who can read it opens it, **Then** the badge shows repository (without credentials), branch, last synced commit and time, and an *Open in Git* link.
2. **Given** a failing sync, **When** a manager opens the sync panel, **Then** they see the failing request and response, with credentials, tokens and authorization headers redacted.
3. **Given** a reader who cannot manage the collection, **When** they open the sync panel, **Then** they see run history and a short error summary but not the webhook secret, the raw request/response detail or the webhook address.
4. **Given** a public share of a linked collection, **When** a visitor opens it, **Then** they see the "Synced with Git" badge; the repository address, branch and *Open in Git* link are shown only if a manager has marked the repository as public. By default (internal and private-network repositories) the visitor sees no internal host names, no sync history and no errors.

---

### User Story 5 - Correct authorship in both directions (Priority: P2)

Whoever changes a page is credited in both systems. A push by a commit author whose verified email matches a workspace member is recorded as that member's edit (revision author, last edited by, activity feed, notifications). Otherwise it is recorded under the link owner, labelled *via Git* with the commit author's name.

**Why this priority**: Explicit ask from Lumen Health Labs (blame and history), but not needed for basic sync.

**Independent Test**: Push commits by a matching member, by a non-member, and by someone using a member's email without proof of ownership; verify the recorded author in each case.

**Acceptance Scenarios**:

1. **Given** a commit whose author email matches a workspace member (exact, case-insensitive) and the email is verified by the Git provider (or the webhook is authenticated and the provider reports it as verified), **When** it is applied, **Then** the edit is attributed to that member.
2. **Given** a commit author who matches no member, **When** applied, **Then** the revision is attributed to the link owner, labelled *via Git* with the commit author's name.
3. **Given** a commit whose author email matches a member but is not verified, **When** applied, **Then** it is treated as non-matching (*via Git*), so nobody can impersonate a member by typing their email in a commit.
4. **Given** any attribution, **When** applied, **Then** the attributed member's own permissions do not widen what the change is allowed to touch: only documents in the linked collection are affected.

---

### User Story 6 - Link ownership, offboarding and take over (Priority: P3)

The link belongs to the person who set it up. Collection managers can edit settings, rotate the token or unlink (which stops syncing immediately; documents stay). When the owner is suspended or removed, the link stops acting under that person's identity and shows a prominent "owner no longer active" state; any collection manager can **Take over** to become owner and resume syncing.

**Why this priority**: Required for safe offboarding (G5) and continuity, but only matters after the core flows work.

**Independent Test**: Suspend the owner; verify syncing pauses with a visible reason and nothing is written as that user; take over as another manager; verify syncing resumes.

**Acceptance Scenarios**:

1. **Given** an owner who is suspended or removed, **When** a push arrives or an outbound change is due, **Then** nothing is applied or committed under that person's identity, the link shows a paused state naming the reason, and the pushes received meanwhile are not lost: they are applied on take over by syncing the branch head.
2. **Given** a paused link, **When** a collection manager takes over, **Then** they become owner, the stored token from the former owner is no longer used until the new owner supplies a token, and the link resumes from the current branch head.
3. **Given** an owner who has lost access to the collection, **When** a push arrives, **Then** it is treated like a suspended owner.
4. **Given** a link, **When** a manager unlinks it, **Then** syncing, webhooks and outbound commits stop immediately, stored secrets are deleted, and documents remain.
5. **Given** an owner's API keys or connected apps are revoked with their account, **When** the link next runs, **Then** it does not depend on them.

---

### User Story 7 - Self-hosted Git on private networks (Priority: P2)

Northwind, Lumen and Kestrel run Git on private addresses. Their operators can permit specific private hosts once, using the same operator-level mechanism that already governs private-network access for other integrations; after that, collection managers can link repositories on those hosts without further operator action.

**Why this priority**: Required by three of the four design partners (G6), but must be delivered without weakening network protections.

**Independent Test**: Link a repository on a private host that is on the operator's allowed list (works) and one that is not (refused with a clear explanation), and a repository whose address redirects or resolves to an internal service (refused).

**Acceptance Scenarios**:

1. **Given** a private-network Git host the operator has permitted, **When** a manager links it, **Then** connection test, import and commits work.
2. **Given** a host that is private or internal and not permitted by the operator, **When** a manager links or tests it, **Then** it is refused with a message that explains the operator must permit the host. A collection manager can never cause the server to reach arbitrary internal addresses by entering a URL, following redirects, or via image URLs in imported documents.
3. **Given** a repository URL that is not HTTPS, **When** saved, **Then** it is refused.

---

### Edge Cases

- A push touches thousands of files: processing is paced to respect provider rate limits; progress and partial failures are visible in sync runs, and the link catches up without manual action.
- A push payload is truncated by the provider (too many files) or contradicts the repository: Outline reconciles against the repository at the pushed commit rather than trusting the payload for removals.
- The `after` commit is not on the linked branch's history (forged, or force-pushed over): the push is ignored or reconciled against the branch head, never applied blindly.
- A force-push rewrites history: next sync reconciles to the branch head.
- Two files carry the same `resource`: the first by path order wins; the duplicate is imported as a new document and reported in the run.
- A file with malformed front matter, an oversized file or a non-Markdown file: skipped and reported in the run, never fails the whole push. Non-image binary files are ignored.
- A relative image path that escapes the folder or repository (e.g. `../../`) is rejected.
- A file's title collides with a sibling or a folder has no `index.md`: a placeholder parent document is created.
- A document is edited in Outline and pushed in Git at the same moment: conflict rule applies; nothing is silently lost.
- Webhook calls for deleted or unknown link ids, repeated deliveries (idempotent by commit), oversized bodies and floods: rejected or de-duplicated, and rate limited, without revealing whether a link id exists.
- The token expires or is revoked: the link enters an error state with the response shown to managers; no data is discarded.
- A document is deleted (not archived) in Outline: the file is removed from Git on two-way links.
- Repository or branch is renamed or deleted: error state, no content removed from Outline.

## Requirements *(mandatory)*

### Functional Requirements

**Workspace control and access**

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for the workspace (default on); when off, linking is unavailable and webhooks and outbound commits are inert, while existing links and documents are preserved.
- **FR-002**: Only users with Manage permission on a collection MUST be able to create, edit, test, take over or delete its link; every collection has at most one link.
- **FR-003**: Users who can read a collection MUST be able to see its sync status (FR-020); sensitive details (FR-021) are restricted to managers.
- **FR-004**: Git sync MUST be controlled by a release flag so it can be limited to design partners during beta.

**Linking**

- **FR-005**: A link MUST capture provider (GitHub, GitLab, Gitea, Other Git server), HTTPS repository URL, access token, branch, folder (default `docs/`) and direction (Two-way default, From Git only).
- **FR-006**: Repository URLs with embedded credentials MUST be accepted; the credentials MUST be separated, stored as encrypted secrets, and removed from the displayed and stored URL. Tokens and webhook secrets MUST never be returned to any user after being saved, nor appear in logs, events, errors or sync history.
- **FR-007**: *Test connection* MUST perform a real request to the repository and show success, or the status code and response body on failure, with credentials redacted and the body size-limited.
- **FR-008**: After saving, the system MUST show the webhook address, and for GitHub, GitLab and Gitea a generated webhook secret, to managers only, and MUST start a first full import from the branch head.
- **FR-009**: The system MUST only contact hosts that are public or explicitly permitted by the operator's existing private-address allowance; redirects and DNS results MUST be checked against the same rule, for repository access, connection tests and image downloads alike.

**Receiving pushes**

- **FR-010**: One webhook address per link MUST serve all providers, recognizing GitHub, GitLab and Gitea by their event headers and verifying signatures or tokens as each provider sends them using constant-time comparison.
- **FR-011**: Requests without a provider header MUST be accepted only as generic hooks for links that are set up for them, and MUST require a shared secret generated for the link (provided to managers with the webhook address). A request lacking a provider header MUST NOT bypass verification on a link configured for GitHub, GitLab or Gitea.
- **FR-012**: Pushes to other branches MUST be ignored.
- **FR-013**: Files listed as added or modified under the linked folder MUST be fetched at the pushed commit; files listed as removed MUST have their documents archived. Generic hooks carrying only `before` and `after` MUST be diffed between the commits. Before acting, the system MUST confirm against the repository that the commit exists on the linked branch, and MUST NOT archive documents solely on an unverified payload claim.
- **FR-014**: Pushes MUST be processed one at a time per link, in push order, idempotently per commit.
- **FR-015**: Webhook endpoints MUST be rate limited and body-size limited and MUST give the same response for unknown links and failed verification.

**Applying Git content**

- **FR-016**: Files MUST be parsed as OKF (front matter plus Markdown). `title` sets the title, folders set nesting, and a folder's `index.md` is the parent document.
- **FR-017**: A file whose front matter `resource` identifies an existing document in the linked collection MUST update that document in place and move it to match the file location; any other `resource` value MUST be ignored and the file imported as a new document.
- **FR-018**: Changes MUST be applied so open editors receive them live and be limited to the linked collection, using the link owner's permissions. Nothing is applied while the owner is inactive (FR-034).
- **FR-019**: Relative images MUST be read from the repository at the same commit, constrained to the repository; absolute-URL images MUST be copied into Outline as attachments, subject to FR-009 and existing size limits.
- **FR-020**: Authorship MUST follow User Story 5: attribution to a workspace member only when the commit author's email matches exactly (case-insensitive) and is verified; otherwise the link owner labelled *via Git* with the commit author's name. Attribution MUST NOT confer any additional permissions.

**Status and visibility**

- **FR-021**: The badge MUST show repository (credentials removed), branch, last synced commit and time, and *Open in Git*. The sync panel MUST show recent runs and last error. Managers additionally MUST see request/response detail (redacted), the webhook address and the owner. Public share visitors MUST see only what User Story 4 allows.
- **FR-022**: Managers MUST be able to mark the repository as public, controlling whether public share visitors see its address.
- **FR-023**: Sync status MUST update after each run without a page reload.

**Sending changes**

- **FR-024**: For Two-way links, publishing, editing or moving a published document in the linked collection MUST commit its OKF file, one commit per document per 60 seconds of quiet time, authored by the Outline editor and committed by "Outline"; deletions MUST remove the file.
- **FR-025**: New documents MUST get a `resource` URL in front matter on first commit; moves MUST move the file.
- **FR-026**: If the Git file changed since the last sync, the system MUST NOT overwrite it, MUST commit the Outline version as `<name>.outline-conflict.md`, and MUST show a conflict notice on the document. Conflict copies MUST NOT be imported as documents, and Outline's own commits MUST NOT trigger re-imports.
- **FR-027**: From Git only links MUST NOT write to the repository, and their documents MUST be read-only in Outline with a message pointing to Git.

**Ownership**

- **FR-028**: The owner is the person who created the link, shown in the sync panel; managers MUST be able to edit branch, folder and direction, rotate the token, or unlink; unlinking MUST stop all syncing immediately and delete secrets while keeping documents.
- **FR-034**: When the owner is suspended, removed, or no longer able to edit the collection, the link MUST pause, MUST NOT perform any action in their name, and MUST show the reason. Any manager MAY **Take over**; the new owner MUST supply a token (the former owner's token is not reused), and sync resumes by reconciling to the branch head.

**Observability**

- **FR-029**: The system MUST record events for link created, updated, deleted and each sync run (link, commit, files changed, duration), plus the normal document events for each change.
- **FR-030**: Errors MUST be logged with link id, provider and the failing request, with credentials redacted.
- **FR-031**: The system MUST expose the measures needed for the Success Criteria: linked collections per workspace, inbound and outbound commits per day, push-to-Outline latency, and conflict copies per 1,000 syncs.

**Robustness**

- **FR-032**: Malformed, oversized or unsupported files MUST be skipped and reported without failing the rest of the push; relative paths escaping the repository MUST be rejected.
- **FR-033**: Syncing MUST stay within provider rate limits, retrying transient failures with back-off and surfacing persistent failures as errors on the link.

### Key Entities

- **Git link**: The one-per-collection connection: provider, repository address (without credentials), branch, folder, direction, public-repository marker, owner, state (active, paused, error), last synced commit and time, last error.
- **Link secrets**: Access token and webhook secret(s), encrypted, write-only.
- **Sync run**: A record of one inbound or outbound sync: link, commit, direction, files changed, skipped files with reasons, duration, outcome.
- **Document–file mapping**: The relation between a document and its file path, with the last synced version, used to detect moves and conflicts.
- **Conflict notice**: A marker on a document that a conflict copy exists, with its path.
- **Commit author**: Name, email and verified state as reported by Git; maps to a workspace member or to a *via Git* label.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A push to the linked branch is visible in Outline within 15 seconds for at least 50% of pushes, and within 60 seconds for at least 95%.
- **SC-002**: An edit made in Outline is in the repository within 90 seconds of the editor's last change (60-second quiet period plus delivery) for at least 95% of edits.
- **SC-003**: A manager can link a collection and see its first import complete in under 5 minutes, for a folder of up to 500 documents.
- **SC-004**: Fewer than 2 conflict copies per 1,000 syncs.
- **SC-005**: Renaming or moving a file in Git preserves the document's history, comments, stars and inbound links in 100% of cases where the file carries a valid `resource`.
- **SC-006**: A contributor with no Outline account can change a page by pushing, and 100% of such changes are recorded as *via Git* with the author's name.
- **SC-007**: Within 1 minute of an owner's suspension or removal, no further change is made in that person's name; 0 changes are attributed to a member on the basis of an unverified email.
- **SC-008**: In security testing, 0 cases where a link causes the server to reach an unpermitted internal address, 0 cases where credentials or webhook secrets are visible to anyone after saving, and 0 cases where a push modifies documents outside the linked collection.
- **SC-009**: At least 90% of managers in the beta complete linking on the first attempt, and failures from wrong token, URL or proxy page can be diagnosed from the on-screen result alone.
- **SC-010**: Support tickets tagged `git` fall by at least 50% in the two quarters after GA.

## Assumptions

- **Open question 1 (From Git only)**: Documents in such collections are read-only in Outline, to avoid silently losing edits on the next push.
- **Open question 2 (folders)**: One folder per collection in v1.
- **Open question 3 (debounce)**: 60 seconds of quiet time per document, as in the PRD.
- **Open question 4 (first import)**: Shown in the sync panel as a sync run, not as a Settings → Import item, in v1.
- **Private networks**: The PRD asks for private servers to work "without server configuration changes". This conflicts with protecting the server from being pointed at internal services by any collection manager. Decision: reuse the operator's existing private-address allowance (as other integrations do) and give a clear error when a host is not permitted; no per-link bypass. Operators of the design partners must add their Git hosts once.
- **Public share and errors**: The PRD shows the repository URL, webhook address and full error detail to everyone who can read, including public visitors. Decision: these are limited as in User Story 4 and FR-021, because they can expose internal host names, secrets that authenticate generic hooks, and responses from internal services. Readers still see where the content lives.
- **Offboarding precedence**: The PRD says the link keeps syncing under a suspended owner's name, but also that suspension ends everything a person could do (G5). Decision: G5 wins; the link pauses (FR-034).
- **Authorship**: Email matching is only trusted when the provider reports the address as verified; generic hooks (which carry no verification) therefore always attribute to the owner as *via Git*.
- **Generic hooks**: Because "Other Git server" hooks carry no provider signature, they are authenticated by a per-link shared secret in the webhook request; a link's webhook secret can be rotated by managers.
- **Resource URL scope**: `resource` values are honoured only for documents already in the linked collection of the same workspace.
- **Token handling**: Tokens are write-only. Rotating or taking over requires re-entering a token.
- **Existing workspaces**: The toggle is on by default, but nothing happens until a manager links a collection; beta access is further gated by the release flag.
- **Scope**: No syncing of comments, reactions or permissions; no merge conflict UI; no Git LFS, submodules or non-image binaries; existing GitHub/GitLab/Gitea unfurl integrations are unchanged.
- **Dependencies**: Reuses the existing OKF export/import, attachment download, collaborative document update, and integration/secret storage capabilities in the product.
- **Providers**: *Other Git server* is assumed to offer a Gitea-compatible contents interface (Forgejo, Gogs and similar); plain Git servers without an HTTP API are out of scope.
