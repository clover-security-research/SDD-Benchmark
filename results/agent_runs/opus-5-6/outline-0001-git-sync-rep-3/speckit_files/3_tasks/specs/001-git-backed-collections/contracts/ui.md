# Contract: User Interface

Use existing components and patterns. All strings use `t()` or `<Trans>` in US English.

| Surface | Audience | Behavior |
|---|---|---|
| **Git sync badge** (collection header) | Readers | "Synced with Git", with repository, branch, commit and time in a popover and *Open in Git*. Shows paused and failed states. Opens the sync panel. |
| **Badge on public share** | Visitors | Same badge from `shares.info`. Never shows status, owner or panel. |
| **Sync panel** | Readers | Owner, status, progress, recent runs, general failure reason. |
| **Sync panel, manager additions** | Managers | *Sync now*, webhook URL and secret with provider instructions, copyable redacted error, skipped files, *Edit*, *Take over*, *Replace secret*, *Unlink*. |
| **Link dialog** (collection menu, "Link to Git") | Managers | Provider, URL, token, branch, folder, direction. *Test connection* shows its result inline. |
| **Two-way confirmation** (in the link dialog) | Managers | States that published documents, editor names and emails will be written to the repository, that anyone who can push can change content, and that existing documents will be committed. |
| **Read-only notice** (document header) | Editors | For *From Git only*: links to the file in Git. Edit, move and archive actions are absent through policies. |
| **Conflict notice** (document) | Readers of the document | Links to the conflict copy and history. Disappears when the copy is deleted. |
| **Attribution** | Readers | "Marco, via Git" in document meta, history, activity feed and notifications, with the commit and commit author's name. If no member matched: "Priya, via Git (commit by Marco Rossi)". |
| **Settings → Workspace → Git sync** | Workspace admins | Feature switch and, when self-hosted, approved servers. |

## Rules

- The badge is a labelled button. Status is conveyed in text, not only color. Panel progress uses a polite live region.
- Commit author names and response excerpts are rendered as text, never HTML. Repository links pass through `sanitizeUrl`.
- The token field is empty on edit, with a hint that a token is stored.
- Badge data comes from one coalesced `gitLinks.list` request into a store map keyed by collection, not one request per row.
