# Git sync interfaces

## Outline RPC

Use POST JSON under /api/, existing validation middleware, error envelopes and presenters. Resolve collectionId slug once and persist its UUID. All manager calls require an active authenticated first-party session, current collection update ability and enabled feature except unlink. Reject revoked credentials and connected app actions before network access. Rate limit tests and hook intake.

| Method | Input | Result in data |
| --- | --- | --- |
| gitSync.test | collectionId, configuration, optional current link ID for stored credential reuse | read, write capability, branch head or bounded diagnostic |
| gitSync.save | collectionId, configuration, expected generation for updates | manager view, initial run ID and one-time provider secret on creation or rotation |
| gitSync.takeOver | collectionId, generation, fresh credential | revalidated manager view and catch-up run ID |
| gitSync.unlink | collectionId, generation | success |
| gitSync.info | collectionId, optional shareId | authorized status view or null |
| gitSync.retry | collectionId, generation, optional confirmed new baseline SHA | run ID after rechecking current head |

Configuration contains provider (github, gitlab, gitea, other), repositoryUrl, branch, folder (docs/), direction (twoWay or fromGit), optional username and token. Extract pasted userinfo once before display, reject inconsistent duplicates, queries, fragments and invalid ref names. Validate again on save. Never echo credentials. Reuse secrets only for unchanged repository identity. Named providers get a new secret on provider change. Return validation, authentication, forbidden, stale generation and upstream errors through server/errors.ts. Manager test failures include category, optional HTTP status and at most 512 sanitized plain-text characters from a bounded read. Use safe fallback for unrecognized bodies.

Use existing team preference update with admin-only server validation. Render Settings → Features and Collection → Settings → Git with scope preview, exposure warning, inline test and recovery controls. Disable inaccessible actions. Include progress in Settings → Import.

Readers with current collection access or a live matching public collection share see “Synced with Git”, clean repository URL, branch, last successful SHA/time, Open in Git, state, owner display name, hook URL, last ten safe run summaries and safe error category. Validate share on each access, prevent shared caching and clear stale views on revocation. Only managers see failing path and sanitized operation/status/excerpt. Never include raw headers, payloads or secrets. Show linked conflict copy on affected page to authorized readers. Use encoded provider links or clean repository URL for Other. Preserve comments according to policy.

## Incoming webhooks

POST /api/gitSync.hook/:hookId accepts bounded raw bytes. Resolve active link before parsing. GitHub uses X-GitHub-Event push and X-Hub-Signature-256 (sha256=hex). Gitea uses X-Gitea-Event push and X-Gitea-Signature (hex). Verify HMAC-SHA256 over exact bytes. GitLab uses X-Gitlab-Event Push Hook and constant-time X-Gitlab-Token comparison. Reject wrong provider, repository identity or authentication. Match ref exactly against refs/heads/<branch>. Treat before, after and delivery ID as hints. Other accepts an unsigned empty POST and ignores supplied targets, credentials and changes.

Return 202 after durable enqueue, 204 for irrelevant events or duplicates, 400 for malformed input, 401 for invalid proof, 404 for unknown/revoked hook, 413 for oversize and 429 for throttling. Never disclose branch data here.

## Repository adapter

Expose probe, resolveHead, ancestry, listTree, diff, readBlob and commit(expectedHead, changes, author, committer). Bind all calls to saved scope. Require atomic conditional branch update including moves and create-only conflict copies. On head mismatch reread and compare paths before retry. Never force push. Return normalized error category and safe status. No general URL-fetch operation.
