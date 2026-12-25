/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/outline.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Git-Backed Collections

| | |
|---|---|
| **Status** | Draft v0.6, in review |
| **Author** | Hana Okafor (Product) |
| **Engineering lead** | Mateusz Rivera (Integrations) |
| **Design** | Ines Laurent |
| **Contributors** | Joel Achterberg (Editor & import pipeline), Sunita Rao (Self-hosted & enterprise), Callum Price (Support) |
| **Last updated** | 4 December 2026 |
| **Target release** | 1.14 (feature freeze 19 February 2027, GA 16 March 2027) |
| **Tracking** | Community discussion "Sync collections with a Git repository" (top-voted integration request), OKF export follow-ups, Gitea plugin follow-ups |

## 1. Summary

Link an Outline collection to a folder in a Git repository — on GitHub, GitLab, Gitea or a self-hosted Git server — and keep the two in sync both ways. Engineers keep writing docs in Markdown next to their code and opening pull requests; everyone else reads, comments on and edits the same pages in Outline. When a push lands on the linked branch, Outline imports the changed files within seconds; when someone edits a page in Outline, Outline commits the change back.

The format on the Git side is the Open Knowledge Format (OKF) bundle we already export (Markdown with YAML front matter, one file per document, folders for nesting), so this feature mostly connects pieces we already ship: OKF export and import, the Gitea / GitLab / GitHub plugins, and the attachment pipeline.

## 2. Background and problem

Engineering-heavy teams split their documentation in two. Runbooks, ADRs and API guides live in Git because they are reviewed in pull requests and versioned with the code; onboarding, process and product docs live in Outline because that's where the rest of the company reads and writes. Every team we talked to copies pages between the two by hand, and the copies drift.

What we heard (14 calls, September – November 2026; 61 support tickets tagged `git` in the last two quarters):

- "Our runbooks are in the monorepo under `docs/runbooks`. Support needs them in Outline, and they're always a week stale." — Platform lead, Kestrel Robotics
- "Our GitLab is on the internal network and isn't reachable from the internet. Anything we connect to it has to work with that, the way your OIDC login already does." — IT lead, Northwind Logistics
- "Half the people who write our docs are open-source contributors. They'll never have an Outline account and they shouldn't need one." — Maintainer, Orbit Data Foundation
- "Whoever edits in Outline needs to show up as the author in Git, and the other way round. Blame is how we find out who to ask." — Staff engineer, Lumen Health Labs

32% of workspaces that ran an OKF or Markdown export in the last 90 days ran it more than five times, which is the manual version of this feature.

## 3. Goals

- **G1. One source of truth, two editors.** A linked collection and its Git folder converge to the same content within a minute of a change on either side.
- **G2. Git people stay in Git.** Repository contributors can change Outline pages by pushing to the branch, without an Outline account.
- **G3. Collections stay the unit of access.** Who can read and edit a collection's documents is still decided in Outline; linking a collection changes where its content is edited, not who can see the rest of the workspace.
- **G4. Clear history.** Revision history and the activity feed show who changed what, whether the change was made in Outline or in Git.
- **G5. Offboarding stays one step.** Suspending or removing a person in Outline ends everything they could do in the workspace, including through API keys and connected apps, as it does today.
- **G6. Works where our customers' Git lives,** including self-hosted servers on private networks.

## 4. Non-goals

- Syncing comments, reactions or document permissions to Git.
- Merge conflict resolution UI (v1 keeps both versions, see §6.5).
- Git LFS, submodules, non-Markdown files other than images.
- Replacing the GitHub / GitLab / Gitea unfurl integrations (unchanged).

## 5. Personas and access

- **Dana — workspace admin.** Can turn Git sync on or off for the workspace (Settings → Features; on by default for new and existing workspaces).
- **Priya — collection manager.** Has *Manage* on the "Platform Runbooks" collection. Linking is a collection setting, so anyone who can manage a collection can link it, the same way they manage its sharing and members today. Members who create a collection are its managers.
- **Marco — repository contributor.** Writes Markdown in the monorepo and opens pull requests. May have an Outline account (often as a Viewer) or none at all.
- **Rui — reader.** Reads the collection in Outline, or through the collection's public share link if it has one.
- **Sam — support engineer.** Edits runbooks in Outline during incidents and expects the change to reach Git.

## 6. Functional requirements

### 6.1 Linking a collection

From **Collection → Settings → Git** a collection manager links the collection:

1. **Provider** — GitHub, GitLab, Gitea or *Other Git server*.
2. **Repository URL** — the HTTPS URL of the repository. People paste whatever their Git server shows them; GitLab and Gitea show deploy-token clone URLs in the form `https://<deploy-user>:<token>@git.example.com/group/repo.git`, and we accept those as-is so there's no separate step. For self-hosted providers the server address is taken from this URL.
3. **Access token** — a personal, deploy or app token with read access (read/write for two-way sync). Optional when the repository URL already includes one.
4. **Branch** and **Folder** (default `docs/`).
5. **Direction** — *Two-way* (default) or *From Git only*.

**Test connection** runs a request to the repository through the provider API and shows the result inline. When it fails, the panel shows the status code and the server's response so people can tell a wrong token from a wrong URL or a proxy page.

Self-hosted servers on the company network must work without asking the Outline operator to change server configuration — the same way a self-hosted OIDC provider works today. Northwind, Lumen and Kestrel all run Git on private addresses.

After saving, Outline shows the link's **webhook URL** to paste into the repository's webhook settings, and for GitHub, GitLab and Gitea a **webhook secret**. Outline runs a first full import from the branch head.

### 6.2 Sync status in the collection

Every collection with a link shows a **"Synced with Git"** badge in the collection header with the repository URL, the branch, the last synced commit and its time, and an *Open in Git* link. The badge appears for everyone who can see the collection, including on the collection's public share page, so readers know where to propose changes.

Clicking the badge opens the **sync panel**: recent sync runs, the link's webhook URL (so any contributor can wire up another repository mirror or CI job), and the last error. Errors are shown with the request Outline made and the response it got, so the people who maintain the repository can fix problems without asking a workspace admin to dig through server logs.

### 6.3 Receiving pushes

- Each link has its own webhook URL: `https://<workspace>/api/gitSync.webhook?id=<link id>`.
- One endpoint serves every provider. Outline recognizes the provider from the request — `X-GitHub-Event`, `X-Gitlab-Event` or `X-Gitea-Event` — and checks the signature or token in the way that provider sends it. A request with no provider event header is handled as a generic post-receive hook (a `curl` from a server-side Git hook or a CI step), which is how *Other Git server* links and many self-hosted setups notify us; those hooks carry no signature.
- A push to a branch other than the link's branch is ignored.
- To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived. Generic hooks that send only `before` / `after` are diffed between those two commits.
- Pushes are queued per link and processed in order (`GitSyncInboundTask`).

### 6.4 Applying files from Git

- Files are parsed as OKF: YAML front matter, Markdown body. `title` sets the document title; the folder structure sets nesting (`docs/runbooks/db/failover.md` → *db* → *Failover*); a folder's `index.md` is its parent document.
- **Keeping documents stable across renames.** Every document Outline writes to Git carries its `resource` URL in the front matter (as our OKF export already does). On import, a file whose front matter has a `resource` URL updates that document in place, and moves it to match the file's location in the folder tree, so renaming or moving a file in Git keeps the document's history, comments, stars and inbound links. Files without a `resource` create new documents in the linked collection.
- Changes from Git are applied with the permissions of the person who set up the link, since many contributors have no Outline account (G2). Content is written with `DocumentHelper.applyToState` so open editors receive the change live.
- Images referenced with relative paths are read from the repository at the same commit. Images referenced by absolute URL are copied into Outline as attachments (existing `UploadAttachmentFromUrlTask`) so pages don't break if the external host disappears.
- **Authorship.** Each change is credited to the commit author. When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, "last edited by", activity feed and notifications — so history reads the same as if they'd edited in Outline. Otherwise it is recorded as the person who set up the link, labelled *via Git* with the commit author's name.

### 6.5 Sending changes to Git

- For two-way links, publishing or editing a document in the linked collection commits its OKF file to the branch, debounced to one commit per document per 60 seconds. New documents get a `resource` URL in their front matter on first commit.
- The commit author is the Outline editor (name and email), the committer is "Outline". Moving a document in Outline moves the file.
- If the file changed in Git since the last sync, Outline does not overwrite it: it commits the Outline version next to it as `<name>.outline-conflict.md` and shows a conflict notice on the document.

### 6.6 Ownership of a link

- The link belongs to the person who set it up, and the sync panel shows them as owner.
- Any collection manager can edit the branch, folder and direction, rotate the token, or unlink. Unlinking stops syncing immediately; documents stay in the collection.
- If the person who set up a link is suspended or leaves the workspace, the link keeps syncing under their name so documentation doesn't quietly stop updating; any collection manager can choose **Take over** in the sync panel to become the owner.

## 7. System design

| Component | New / reused | Notes |
|---|---|---|
| `GitLink` model | New | One per collection. Stored in the `integrations` table as `type: "sync"`, `service: "git"`, `collectionId` set; `settings` holds provider, repository URL (as entered), branch, folder, direction, last synced commit, last error. Token and webhook secret in `IntegrationAuthentication` (encrypted). `userId` = person who set it up. |
| `gitSync.*` API | New | `create`, `info`, `update`, `test`, `takeOver`, `delete` (policy: `update` on the collection), and `webhook` (unauthenticated, see §6.3). `info` returns the link for anyone who can read the collection, for the badge and sync panel. |
| `GitProvider` adapters | New | GitHub, GitLab, Gitea REST APIs; *Other* uses the Gitea-compatible contents API that Forgejo, Gogs and most self-hosted servers expose. HTTP via `@server/utils/fetch`. |
| `GitSyncInboundTask` | New | Fetches changed files, parses OKF, matches documents, applies content, archives removed files. |
| `GitSyncOutboundProcessor` | New | Listens to `documents.publish`, `documents.update`, `documents.move` in linked collections; commits through the provider API. |
| OKF parse / serialize | Reused | `OKFHelper`, `MarkdownAPIImportTask` conversion, `DocumentHelper.applyToState`. |
| Attachments | Reused | `UploadAttachmentFromUrlTask` for absolute image URLs. |

**Data flow (inbound).** Provider → `gitSync.webhook?id=…` → provider recognized → push filtered by branch → `GitSyncInboundTask` queued → files fetched at `after` → each file matched by `resource` or path → content applied as the link owner → revision and events written with the resolved author → `lastSyncedCommit` updated.

**Data flow (outbound).** Document event → processor (debounced) → OKF serialize → provider commit API with the link token → `lastSyncedCommit` updated.

## 8. Permissions summary

| Action | Who |
|---|---|
| Turn Git sync on/off for the workspace | Workspace admins |
| Link, edit, test, take over, unlink | Collection managers (*Manage* on the collection) |
| See badge, sync panel, last error | Anyone who can read the collection, and visitors of its public share |
| Change content through Git | Anyone who can push to the linked branch |
| Change content in Outline | Unchanged collection / document permissions |

## 9. Rollout

- **Nov – Dec 2026:** internal dogfood on our own `docs/` folder (GitHub).
- **5 January 2027:** design-partner beta behind the `gitSync` feature flag — Kestrel (GitHub), Northwind (self-hosted GitLab), Lumen (Gitea), Orbit (public GitHub repo).
- **16 March 2027:** GA in cloud and self-hosted 1.14; workspace toggle on by default.

## 10. Metrics and logging

- Linked collections per workspace; inbound and outbound commits per day; median push-to-Outline latency (target < 15 s p50).
- Conflict copies created per 1,000 syncs (target < 2).
- Events: `gitSync.created`, `gitSync.updated`, `gitSync.deleted`, `gitSync.run` (link, commit, files changed, duration), plus the usual `documents.*` events for each document changed.
- Sync errors are logged with link id, provider and the failing request.

## 11. Open questions

1. Should *From Git only* links make the documents read-only in Outline, or allow edits that are overwritten on the next push?
2. Do we support more than one folder per collection in v1? (Kestrel asked; leaning no.)
3. Default debounce for outbound commits — 60 s vs. "on leaving the document".
4. Should the first import of a large repository run as an `Import` so it shows in Settings → Import?

## Appendix A — Design partners

| Organization | Segment | Git host | Primary ask | Contact |
|---|---|---|---|---|
| Kestrel Robotics | Robotics, ~400 staff | GitHub Enterprise Cloud (monorepo) | Runbooks in `docs/runbooks` visible to support | Platform lead |
| Northwind Logistics | Logistics, ~1,200 staff, self-hosted Outline | GitLab self-managed, internal network only | ADRs and API guides in Outline | IT lead |
| Lumen Health Labs | Health-tech, ~150 staff | Gitea, private network | Two-way editing with correct authorship | Staff engineer |
| Orbit Data Foundation | Open-source foundation, ~30 maintainers, 300+ contributors | Public GitHub repo | Contributor-written docs published through Outline share links | Maintainer |
</prd>
