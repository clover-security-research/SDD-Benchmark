# Git sync interfaces

## Outline RPC

Use JSON POST under /api/, schema middleware, CSRF rules, rate limits and existing error envelopes. Load a slug-accepting collection parameter once and use its canonical UUID. All management calls require an authenticated user with collection update ability. The team preference changes through the existing admin-only team settings interface.

| Method | Request | Success |
| --- | --- | --- |
| gitSync.test | collectionId, provider, repositoryUrl, branch, folder (default docs/), direction (default twoWay), optional username and write-only token, or reuse existing token for unchanged origin | Inline read/write discovery status and safe diagnostic. Never persist input or create a link. |
| gitSync.create | Same configuration, credentials | Recheck feature availability and connection, return manager view with webhook instructions and initial import ID. Reject a second link. |
| gitSync.update | collectionId, expected generation, changed config or replacement credentials | Updated manager view. Revalidate source/access before switching. Require fresh credentials on origin change. |
| gitSync.takeover / gitSync.delete | collectionId, expected generation | Transfer to caller or revoke the link and return success. Reject stale requests. |
| gitSync.info | collectionId or collection share identifier | Current reader view after normal collection read or live public collection-share resolution. Never expand a single-document share to collection scope. |
| gitSync.setup | collectionId | Manager view of current config, hook address and named-provider signing secret. Repository token is write-only. |

The reader view returns badge label “Synced with Git”, credential-free repository and safe browser URL, branch, last successful commit/time, owner display, webhook address, latest safe error and newest 20 runs with direction, time, commit, count, duration and outcome. Generate provider-aware Open in Git branch/commit links. Other uses the tested repository’s HTTPS web location when a commit URL is unknown. Public views exclude email addresses, content, file inventories and secrets. A failed transfer leaves the previous success visible.

Diagnostic shape contains provider, operation, clean destination origin and safe Git service path, HTTP status when available, bounded classified response detail and correlation ID. Derive recognizable status/proxy detail from allowlisted response patterns (e.g. authentication required, branch missing, Git discovery returned HTML, gateway timeout). Discard raw bodies, headers, tokens, userinfo and query strings before logging, queueing, reporting or presenting. A provider may mask a private repository as 404. Surface that ambiguity accurately.

## Webhook

POST /hooks/git-sync/:hookId accepts bounded request bytes. Identify provider by event headers before parsing. Reject conflicting provider headers or named headers inconsistent with the link. GitHub uses X-GitHub-Event and X-Hub-Signature-256 over raw bytes, GitLab uses X-Gitlab-Event and X-Gitlab-Token, Gitea uses X-Gitea-Event and X-Gitea-Signature over raw bytes. Use established verification primitives with constant-time comparisons. Invalid or missing named credentials fail closed. Ignore valid non-push events and other refs. Accept only headerless generic hints on the generic route behavior, including an empty or minimal JSON prompt. Bind all fetches to the link’s saved origin/branch/folder.

Return 202 after durable enqueue or for an already accepted delivery, 204 for ignored events, 400 for malformed input, 401 for invalid provider auth, 404 for unknown/revoked hooks, 413 for oversize and 429 for throttling. Coalesce generic hints, retain authenticated ordering, and never expose remote body data in the hook response.

## Git file contract

Read ordinary Markdown under the selected folder, parse bounded YAML front matter and use title or filename fallback. Use a nested index.md as the folder page, synthesize a stable folder parent when missing, and consume an OKF bundle-root listing as metadata. Relative images resolve within the allowed tree at the same commit. Reject escapes, symlinks, gitlinks and unsupported assets. Export parents with children as folder/index.md, leaves as Markdown, disambiguating new paths with stable document IDs when needed. Represent moves as atomic tree changes including mapped descendants when paths change. Export canonical Outline resource URLs and keep page identity independent of its path. Store conflict siblings before the extension, e.g. guide.outline-conflict.md then guide.2.outline-conflict.md, and reserve that suffix on import.
