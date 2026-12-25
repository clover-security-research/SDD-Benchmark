# Repository and webhook contract

## Repository connection

The shared transport speaks smart Git over trusted HTTPS. Package the Git executable and CA certificates in the runner image and document this prerequisite for non-container self-hosting. A TypeScript worker invokes Git with argument arrays and an isolated bare object store. Read blobs and trees directly, without checkout, filters, hooks, submodules or LFS. Enforce time, pack, disk, object count and decompressed blob budgets while consuming data. Remove temporary stores on success, cancellation and failure.

Separate userinfo before saving the canonical clone URL. Preserve the supplied username for deploy tokens and use provider-specific HTTPS usernames where required. Reject query strings, fragments, non-HTTPS transports and invalid branch refs. Supply credentials through a short-lived process credential helper scoped to the exact origin and repository. Disable redirects, interactive prompts, ambient credential helpers and system/user Git configuration. Resolve and pin the validated connection address while preserving hostname verification. Permit reachable private company addresses for manager-configured repository connections while blocking loopback, metadata, link-local and local service endpoints. Apply ordinary filtered, unauthenticated fetch to external image URLs and evaluate redirects at every hop.

A read test resolves the exact branch and reads its tree. For Two-way, separately establish authenticated receive-pack access and dry-run a fast-forward update against that branch. Report read/write service availability and any known branch restriction separately. A dry-run cannot establish that all server-side hooks will accept a future commit. Use definitive provider branch-permission information when available and surface subsequent policy rejections as run errors. Never modify the branch during Test.

Push one fast-forward commit whose parent is the freshly fetched head. Require remote old-object equality during ref update. On rejection, fetch again and re-evaluate each affected path against its stored base before trying again. Use a durable proposed commit ID for recovery after a lost acknowledgement. Record success if the remote already contains that commit.

## Single ingress

Configure POST JSON deliveries to `/api/gitSync.webhook/:linkId`. The URL identifies the link and may be displayed publicly. Apply per-link and source rate limits, cap raw bytes before parsing and verify original body bytes. Follow the raw-body handling pattern in `plugins/granola/server/api/granola.ts`. Select the expected verifier from the saved provider. Reject unexpected provider headers, missing credentials, malformed credentials and failed checks. For native Gitea deliveries allow its documented GitHub compatibility headers alongside native headers.

| Provider | Push header | Required verification |
| --- | --- | --- |
| GitHub | `X-GitHub-Event: push` | Check `X-Hub-Signature-256` with Node crypto HMAC-SHA256 and the link secret, including the `sha256=` prefix. |
| GitLab | `X-Gitlab-Event: Push Hook` | Configure the Secret token field. Compare `X-Gitlab-Token` to the per-link secret over HTTPS. |
| Gitea | `X-Gitea-Event: push` | Check `X-Gitea-Signature` as the bare lowercase hex HMAC-SHA256 of the raw body. |
| Generic | No provider identification or credential headers | Accept an empty JSON object or optional ref/before/after hints. Fetch the configured branch independently. |

Use constant-time comparisons for credentials of the expected format and length. Provider references: [GitHub](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries), [GitLab](https://docs.gitlab.com/user/project/integrations/webhooks/) and [Gitea](https://docs.gitea.com/usage/repository/webhooks/).

Return 202 once a durable delivery or wakeup is recorded, 204 for acknowledged duplicates, authenticated non-push events and unrelated refs, 400 for malformed input, 401 for failed provider verification, 404 for an absent link, 413 for oversized payloads and 429 for rate limits. While suspended acknowledge without scheduling writes. Return a retryable service error if persistence fails. Capture only the verified ref, commit IDs, candidate paths, delivery identity and link generation. Never persist raw credentials or webhook bodies in run history.

## Revision selection

Match the full configured branch ref, fetch only from the stored clone URL and verify the reported ending commit belongs to the fetched branch. A deleted or unavailable branch leaves the checkpoint and documents intact with a visible error. For each valid provider push, union added/modified/removed paths from all reported commits and determine each path’s final existence and blob at the ending commit. Supplement truncated or incomplete lists from the verified tree diff. Resolve each final file change to its responsible commit in that range. For generic notifications take the tree diff between the durable checkpoint and fetched head, disregarding sender-supplied paths, authors and content.

Serialize reconciliation per link. Ignore already-applied ancestors. Bridge missing deliveries from the checkpoint to the next verified revision before applying that push. After rewritten history reconcile the complete configured folder against the confirmed new head, including mapped removals. Process identity matches and moves before removals. On failure retain the last successful checkpoint. Treat Outline-generated commits from the durable write record as acknowledgements while still applying intervening independent changes.
