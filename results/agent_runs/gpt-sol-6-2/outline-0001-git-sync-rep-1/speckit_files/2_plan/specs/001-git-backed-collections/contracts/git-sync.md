# Git sync interfaces

## Collection RPC

All management calls require an authenticated current collection manager, canonical collection resolution and an enabled workspace feature. Follow existing Koa validation, policy, rate-limit and error conventions.

| Proposed RPC | Input | Result |
|---|---|---|
| `gitSync.test` | Collection ID plus candidate provider, clone URL, branch, folder, direction and optional token | Inline success or sanitized reason and upstream status when available |
| `gitSync.save` | Same fields plus expected generation for updates. Updates may retain the existing token | Safe link configuration, generation, webhook instructions and queued baseline run when scope changes or link is created |
| `gitSync.info` | Collection ID | Link status and bounded recent outcomes. Add manager projection only after policy check |
| `gitSync.retry` | Collection ID and current generation | Accepted reconciliation or requeued retryable work |
| `gitSync.takeover` | Collection ID and current generation | Updated owner and generation after live validation |
| `gitSync.unlink` | Collection ID and current generation | Success once further write admission is closed |

Folder defaults to `docs/` and direction to two-way. Reject ambiguous credentials when both a separate token and an embedded credential are supplied. Never return stored tokens. Manager webhook setup can reveal the link-specific webhook secret through the authenticated management response. Use generation mismatch errors for stale management requests.

## Push ingress

`POST /webhooks/git-sync/:linkId` accepts bounded HTTPS notification bodies. Authenticate GitHub with the SHA-256 raw-body HMAC, GitLab with its token header, and Gitea with its raw-body signature. Generic clients send a per-link bearer secret and a JSON push event containing the full ref. Use constant-time verification. Reject invalid requests with generic errors. Acknowledge authenticated duplicate or irrelevant events without creating effects. Return accepted only after eligible reconciliation intent is durable. Resolve Git content using the stored branch and repository configuration.

## UI and share projection

Workspace admins manage the feature in Settings → Features. Collection managers see test, save, retry, rotation, takeover and unlink actions and initial import progress. They can inspect owner, webhook setup, last successful head and safe diagnostics. Signed-in and public-share readers receive status through their existing collection or share lookup. Show branch, URL, Open in Git and commit only to managers or for verified public repositories. Other readers see sync time, run outcomes and safe error summaries. Surface conflict notices using the same visibility rules. For inbound-only mappings, render the editor read-only and reject content writes server-side.

## Repository files

Read Markdown and OKF front matter from the configured folder. `index.md` supplies a folder parent. Use a valid title from front matter when present. Export stable Outline resource URLs, deterministic paths and editor author details with Outline as committer. Preserve Git content during conflicts and write the Outline version to `<name>.outline-conflict.md` or a numbered variant when occupied. Ignore these reserved copy paths during inbound sync.
